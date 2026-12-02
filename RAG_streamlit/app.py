import os
import shutil
import pandas as pd
import streamlit as st

from langchain_core.documents import Document

from langchain_text_splitters import RecursiveCharacterTextSplitter

from langchain_community.document_loaders import (
    PyPDFLoader,
    TextLoader,
    Docx2txtLoader,
    UnstructuredMarkdownLoader
)

from langchain_community.vectorstores import FAISS

from langchain_community.embeddings import HuggingFaceEmbeddings

from langchain_groq import ChatGroq


# =====================================================
# PAGE CONFIG
# =====================================================

st.set_page_config(
    page_title="RAG AI ChatBot",
    page_icon="🤖",
    layout="wide"
)

st.title("🤖 RAG AI ChatBot")

st.caption("Upload once • Chat like ChatGPT")


# =====================================================
# GROQ API
# =====================================================

GROQ_API_KEY = "YOUR_GROQ_API_KEY"


# =====================================================
# UPLOAD FOLDER
# =====================================================

UPLOAD_DIR = "uploads"

if not os.path.exists(UPLOAD_DIR):
    os.makedirs(UPLOAD_DIR)


# =====================================================
# CHAT HISTORY
# =====================================================

if "messages" not in st.session_state:
    st.session_state.messages = []

if "vector_db" not in st.session_state:
    st.session_state.vector_db = None


# =====================================================
# LOAD DOCUMENTS
# =====================================================

def load_documents(folder_path):

    documents = []

    for file in os.listdir(folder_path):

        file_path = os.path.join(folder_path, file)

        try:

            # PDF
            if file.endswith(".pdf"):

                loader = PyPDFLoader(file_path)

                docs = loader.load()

                documents.extend(docs)

            # TXT
            elif file.endswith(".txt"):

                loader = TextLoader(
                    file_path,
                    encoding="utf-8"
                )

                docs = loader.load()

                documents.extend(docs)

            # DOCX
            elif file.endswith(".docx"):

                loader = Docx2txtLoader(file_path)

                docs = loader.load()

                documents.extend(docs)

            # MD
            elif file.endswith(".md"):

                loader = UnstructuredMarkdownLoader(file_path)

                docs = loader.load()

                documents.extend(docs)

            # XLSX
            elif file.endswith(".xlsx"):

                excel_data = pd.read_excel(
                    file_path,
                    sheet_name=None
                )

                for sheet_name, data in excel_data.items():

                    rows_text = ""

                    for _, row in data.iterrows():

                        row_text = " | ".join(
                            [
                                f"{col}: {row[col]}"
                                for col in data.columns
                            ]
                        )

                        rows_text += row_text + "\n"

                    documents.append(
                        Document(
                            page_content=rows_text,
                            metadata={
                                "source": file,
                                "sheet": sheet_name
                            }
                        )
                    )

        except Exception as e:

            st.error(f"Error loading {file}: {e}")

    return documents


# =====================================================
# CREATE VECTOR DATABASE
# =====================================================

def create_vectorstore(documents):

    text_splitter = RecursiveCharacterTextSplitter(
        chunk_size=1000,
        chunk_overlap=200
    )

    split_docs = text_splitter.split_documents(documents)

    embedding_model = HuggingFaceEmbeddings(
        model_name="sentence-transformers/all-MiniLM-L6-v2"
    )

    vectorstore = FAISS.from_documents(
        split_docs,
        embedding_model
    )

    return vectorstore


# =====================================================
# ASK QUESTION
# =====================================================

def ask_question(question, vector_db):

    retriever = vector_db.as_retriever(
        search_type="similarity",
        search_kwargs={"k": 4}
    )

    docs = retriever.invoke(question)

    context = "\n\n".join(
        [doc.page_content for doc in docs]
    )

    llm = ChatGroq(
        groq_api_key="",
        model_name="llama-3.3-70b-versatile"
    )

    prompt = f"""
You are a helpful AI assistant.

Answer ONLY from uploaded documents.

If answer not found,
say:
"I could not find answer in uploaded documents."

Context:
{context}

Question:
{question}

Answer:
"""

    response = llm.invoke(prompt)

    return response.content


# =====================================================
# SIDEBAR
# =====================================================

with st.sidebar:

    st.header("📂 Upload Documents")

    uploaded_files = st.file_uploader(
        "Upload Files",
        type=["pdf", "docx", "txt", "xlsx", "md"],
        accept_multiple_files=True
    )

    if st.button("🗑 Clear Old Documents"):

        if os.path.exists(UPLOAD_DIR):
            shutil.rmtree(UPLOAD_DIR)

        os.makedirs(UPLOAD_DIR)

        st.session_state.vector_db = None

        st.success("Old Documents Deleted")

    # Process only once
    if uploaded_files and st.session_state.vector_db is None:

        for file in uploaded_files:

            save_path = os.path.join(
                UPLOAD_DIR,
                file.name
            )

            with open(save_path, "wb") as f:

                f.write(file.getbuffer())

        with st.spinner("Processing Documents..."):

            docs = load_documents(UPLOAD_DIR)

            vector_db = create_vectorstore(docs)

            st.session_state.vector_db = vector_db

        st.success("Documents Ready ✅")


# =====================================================
# CHAT UI
# =====================================================

for message in st.session_state.messages:

    with st.chat_message(message["role"]):

        st.markdown(message["content"])


# =====================================================
# USER INPUT
# =====================================================

if st.session_state.vector_db is not None:

    user_question = st.chat_input(
        "Ask anything from uploaded documents..."
    )

    if user_question:

        # USER MESSAGE
        st.session_state.messages.append(
            {
                "role": "user",
                "content": user_question
            }
        )

        with st.chat_message("user"):

            st.markdown(user_question)

        # AI RESPONSE
        with st.chat_message("assistant"):

            with st.spinner("Thinking..."):

                answer = ask_question(
                    user_question,
                    st.session_state.vector_db
                )

                st.markdown(answer)

        st.session_state.messages.append(
            {
                "role": "assistant",
                "content": answer
            }
        )

else:

    st.info("👈 Upload documents from sidebar to start chatting")