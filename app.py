import streamlit as st
from langchain_community.document_loaders import PyPDFLoader
from langchain_groq import ChatGroq
from langchain_core.prompts import PromptTemplate
from langchain_core.output_parsers import StrOutputParser
import os
import tempfile
from dotenv import load_dotenv

load_dotenv()

GROQ_API_KEY = os.getenv("GROQ_API_KEY")

# ---- Page Setup ----
st.set_page_config(
    page_title="📄 PDF RAG Chatbot",
    page_icon="🤖",
    layout="centered"
)

st.title("🤖 PDF RAG Chatbot")
st.markdown("Upload PDFs and ask questions from them.")
st.divider()

# ---- Sidebar ----
with st.sidebar:
    st.header("📂 Upload PDFs")

    # File uploader — accepts multiple PDFs
    uploaded_files = st.file_uploader(
        "Upload one or more PDF files",
        type=["pdf"],
        accept_multiple_files=True
    )

    st.divider()
    st.markdown("**Model:** LLaMA3-8b via Groq")
    st.markdown("**Method:** RAG (PDF as knowledge base)")
    st.divider()

    if st.button("🗑️ Clear Chat History", use_container_width=True):
        st.session_state.messages = []
        st.rerun()

    st.divider()
    st.markdown("**How it works:**")
    st.markdown("1. Upload PDFs from sidebar")
    st.markdown("2. Content is used as context")
    st.markdown("3. Groq LLaMA3 answers based on context only")


# ---- Load PDFs from uploaded files ----
@st.cache_resource
def get_llm():
    return ChatGroq(
        model="llama-3.3-70b-versatile",
        temperature=0.15,
        max_tokens=2048,
        groq_api_key=GROQ_API_KEY,
    )


def load_uploaded_pdfs(uploaded_files):
    """
    Saves uploaded files to a temp directory and loads them using PyPDFLoader.
    Returns combined context string from all PDFs.
    """
    all_text = []

    for uploaded_file in uploaded_files:
        # Save to temp file — PyPDFLoader needs a file path, not bytes
        with tempfile.NamedTemporaryFile(delete=False, suffix=".pdf") as tmp:
            tmp.write(uploaded_file.read())
            tmp_path = tmp.name

        try:
            loader = PyPDFLoader(tmp_path)
            pages = loader.load()
            text = "\n\n".join([page.page_content for page in pages])
            all_text.append(f"--- Document: {uploaded_file.name} ---\n{text}")
        except Exception as e:
            st.warning(f"Could not load {uploaded_file.name}: {str(e)}")
        finally:
            os.unlink(tmp_path)  # Clean up temp file

    return "\n\n".join(all_text) if all_text else None


# ---- Prompt Template ----
PROMPT_TEMPLATE = PromptTemplate.from_template("""
You are a helpful assistant. Answer the user's question based ONLY on the context provided below.
If the answer is not found in the context, say "I don't have enough information in the provided documents to answer this."
Do NOT use any outside knowledge. Keep your answer concise and accurate.

Context:
{context}

Chat History:
{chat_history}

User Question: {question}

Answer:
""")


def generate_response(question: str, context: str, chat_history: str) -> str:
    """
    RAG chain: PromptTemplate | Groq LLM | StrOutputParser
    """
    llm = get_llm()
    chain = PROMPT_TEMPLATE | llm | StrOutputParser()
    return chain.invoke({
        "context": context,
        "chat_history": chat_history,
        "question": question,
    })


# ---- Main App Logic ----
if not uploaded_files:
    st.info("👈 Upload one or more PDF files from the sidebar to get started.")
    st.stop()

# Load PDFs
with st.spinner("Loading PDFs..."):
    context = load_uploaded_pdfs(uploaded_files)

if not context:
    st.error("❌ Could not extract text from uploaded PDFs.")
    st.stop()

st.success(f"✅ {len(uploaded_files)} PDF(s) loaded! Ask me anything.")

# ---- Chat History ----
if "messages" not in st.session_state:
    st.session_state.messages = []

# Display existing messages
for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

# ---- Chat Input ----
if question := st.chat_input("Ask a question about your documents..."):

    st.session_state.messages.append({"role": "user", "content": question})
    with st.chat_message("user"):
        st.markdown(question)

    # Build chat history string
    chat_history = "\n".join([
        f"{m['role'].capitalize()}: {m['content']}"
        for m in st.session_state.messages[:-1]
    ])

    with st.chat_message("assistant"):
        with st.spinner("Thinking..."):
            try:
                response = generate_response(question, context, chat_history)
                st.markdown(response)
                st.session_state.messages.append({
                    "role": "assistant",
                    "content": response
                })
            except Exception as e:
                st.error(f"Error: {str(e)}")

# ---- Footer ----
st.divider()
st.markdown(
    "<center><small>Built with LangChain + Groq LLaMA3 + Streamlit | RAG Architecture</small></center>",
    unsafe_allow_html=True
)