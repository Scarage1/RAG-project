import os
from dotenv import load_dotenv
from langchain_community.document_loaders import PyPDFLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_chroma import Chroma
from langchain_google_genai import GoogleGenerativeAIEmbeddings

load_dotenv()

def ingest_pdf(pdf_path: str, persist_directory: str = "./chroma_db"):
    print(f"Loading document: {pdf_path}")
    loader = PyPDFLoader(pdf_path)
    docs = loader.load()

    print(f"Loaded {len(docs)} pages.")
    
    text_splitter = RecursiveCharacterTextSplitter(
        chunk_size=500,
        chunk_overlap=50
    )
    splits = text_splitter.split_documents(docs)
    print(f"Split into {len(splits)} chunks.")

    embeddings = GoogleGenerativeAIEmbeddings(model="models/embedding-001")
    
    print("Saving to ChromaDB...")
    vectorstore = Chroma.from_documents(
        documents=splits,
        embedding=embeddings,
        persist_directory=persist_directory
    )
    print("Ingestion complete.")

if __name__ == "__main__":
    pdf_file = "data/knowledge_base.pdf"
    if not os.path.exists(pdf_file):
        print(f"Error: {pdf_file} not found. Run create_pdf.py first.")
    else:
        ingest_pdf(pdf_file)
