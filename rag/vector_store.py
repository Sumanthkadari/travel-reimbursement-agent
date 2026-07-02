"""
ChromaDB vector store: build once, persist to disk, reuse on subsequent runs.
"""
import os
#from langchain.vectorstores import Chroma
from langchain_community.vectorstores import Chroma
#from langchain.schema import Document
from langchain_core.documents import Document
from rag.embeddings import get_embeddings
from rag.loader import load_all_documents
from rag.splitter import split_documents

COLLECTION_NAME = "travel_policy"


def build_vector_store() -> Chroma:
    """
    Build or load the ChromaDB vector store.
    If persisted data exists, loads it; otherwise ingests documents fresh.
    """
    persist_dir = os.getenv("CHROMA_PERSIST_DIR", "./chroma_db")
    embeddings = get_embeddings()

    # Check if already built
    if os.path.exists(persist_dir) and os.listdir(persist_dir):
        print(f"[VectorStore] Loading existing ChromaDB from {persist_dir}")
        return Chroma(
            collection_name=COLLECTION_NAME,
            embedding_function=embeddings,
            persist_directory=persist_dir,
        )

    print("[VectorStore] Building ChromaDB from policy documents...")
    docs = load_all_documents()
    chunks = split_documents(docs)
    print(f"[VectorStore] Indexing {len(chunks)} chunks...")

    store = Chroma.from_documents(
        documents=chunks,
        embedding=embeddings,
        collection_name=COLLECTION_NAME,
        persist_directory=persist_dir,
    )
    #store.persist()
    print("[VectorStore] ChromaDB built and persisted.")
    return store
