# app.py

import streamlit as st
import os
import tempfile
from dotenv import load_dotenv
from groq import Groq

# LangChain
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain_community.vectorstores import FAISS
from langchain_huggingface import HuggingFaceEmbeddings

# File Readers
from pypdf import PdfReader
import docx
import pandas as pd
from pptx import Presentation

# ==========================================
# LOAD ENV
# ==========================================
load_dotenv()

GROQ_API_KEY = os.getenv("GROQ_API_KEY")

# ==========================================
# PAGE CONFIG
# ==========================================
st.set_page_config(
    page_title="AI RAG Chatbot",
    page_icon="🤖",
    layout="wide"
)

# ==========================================
# CHECK API KEY
# ==========================================
if not GROQ_API_KEY:
    st.error("❌ GROQ_API_KEY not found in .env")
    st.stop()

# ==========================================
# GROQ CLIENT
# ==========================================
client = Groq(api_key=GROQ_API_KEY)

# ==========================================
# EMBEDDINGS
# ==========================================
embeddings = HuggingFaceEmbeddings(
    model_name="sentence-transformers/all-MiniLM-L6-v2"
)

# ==========================================
# SESSION STATE
# ==========================================
if "vector_store" not in st.session_state:
    st.session_state.vector_store = None

if "chat_history" not in st.session_state:
    st.session_state.chat_history = []

# ==========================================
# CUSTOM CSS
# ==========================================
st.markdown("""
<style>

.stApp {
    background-color: #0f172a;
    color: white;
}

.chat-user {
    background: #2563eb;
    padding: 15px;
    border-radius: 10px;
    margin-bottom: 10px;
}

.chat-bot {
    background: #1e293b;
    padding: 15px;
    border-radius: 10px;
    margin-bottom: 10px;
}

</style>
""", unsafe_allow_html=True)

# ==========================================
# READ FILES
# ==========================================
def read_file(file_path):

    text = ""

    ext = os.path.splitext(file_path)[1].lower()

    # TXT
    if ext == ".txt":
        with open(file_path, "r", encoding="utf-8") as f:
            text = f.read()

    # PDF
    elif ext == ".pdf":

        pdf = PdfReader(file_path)

        for page in pdf.pages:
            extracted = page.extract_text()

            if extracted:
                text += extracted + "\n"

    # DOCX
    elif ext == ".docx":

        doc = docx.Document(file_path)

        for para in doc.paragraphs:
            text += para.text + "\n"

    # CSV
    elif ext == ".csv":

        df = pd.read_csv(file_path)

        text = df.to_string()

    # XLSX
    elif ext in [".xlsx", ".xls"]:

        df = pd.read_excel(file_path)

        text = df.to_string()

    # PPTX
    elif ext == ".pptx":

        prs = Presentation(file_path)

        for slide in prs.slides:
            for shape in slide.shapes:
                if hasattr(shape, "text"):
                    text += shape.text + "\n"

    return text

# ==========================================
# CREATE VECTOR STORE
# ==========================================
def create_vector_store(uploaded_files):

    all_text = ""

    for uploaded_file in uploaded_files:

        suffix = os.path.splitext(uploaded_file.name)[1]

        with tempfile.NamedTemporaryFile(
            delete=False,
            suffix=suffix
        ) as tmp:

            tmp.write(uploaded_file.getvalue())

            temp_path = tmp.name

        text = read_file(temp_path)

        all_text += text + "\n"

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=1200,
        chunk_overlap=250
    )

    docs = splitter.create_documents([all_text])

    vector_store = FAISS.from_documents(
        docs,
        embeddings
    )

    return vector_store

# ==========================================
# ASK QUESTION
# ==========================================
def ask_question(question):

    docs = st.session_state.vector_store.similarity_search(
        question,
        k=4
    )

    context = "\n\n".join(
        [doc.page_content for doc in docs]
    )

    prompt = f"""
Answer ONLY using the provided context.

Context:
{context}

Question:
{question}

If the answer is not available in the context,
say:
"I could not find that information in the uploaded files."
"""

    response = client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        messages=[
            {
                "role": "system",
                "content": "You are a smart RAG AI assistant."
            },
            {
                "role": "user",
                "content": prompt
            }
        ],
        temperature=0.3
    )

    answer = response.choices[0].message.content

    return answer

# ==========================================
# HEADER
# ==========================================
st.title("🤖 AI RAG Chatbot")
st.write("Upload files and chat with your data using AI.")

# ==========================================
# FILE UPLOAD
# ==========================================
uploaded_files = st.file_uploader(
    "📤 Upload Files",
    type=[
        "pdf",
        "txt",
        "docx",
        "csv",
        "xlsx",
        "xls",
        "pptx"
    ],
    accept_multiple_files=True
)

# ==========================================
# PROCESS FILES
# ==========================================
if uploaded_files:

    st.info(f"📁 {len(uploaded_files)} file(s) selected.")

    if st.button("🚀 Process Files"):

        with st.spinner("Creating vector database..."):

            st.session_state.vector_store = create_vector_store(
                uploaded_files
            )

        st.success("✅ Files processed successfully!")

# ==========================================
# CHAT SECTION
# ==========================================
if st.session_state.vector_store:

    question = st.chat_input(
        "Ask anything from your uploaded files..."
    )

    if question:

        # Save user message
        st.session_state.chat_history.append({
            "role": "user",
            "content": question
        })

        # Get answer
        answer = ask_question(question)

        # Save AI answer
        st.session_state.chat_history.append({
            "role": "assistant",
            "content": answer
        })

# ==========================================
# DISPLAY CHAT
# ==========================================
for chat in st.session_state.chat_history:

    if chat["role"] == "user":

        st.markdown(
            f"""
            <div class="chat-user">
            <b>🧑 You:</b><br><br>
            {chat["content"]}
            </div>
            """,
            unsafe_allow_html=True
        )

    else:

        st.markdown(
            f"""
            <div class="chat-bot">
            <b>🤖 AI:</b><br><br>
            {chat["content"]}
            </div>
            """,
            unsafe_allow_html=True
        )