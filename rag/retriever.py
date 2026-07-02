"""
Policy retriever: queries ChromaDB for relevant policy sections given a claim context.
"""
from langchain_community.vectorstores import Chroma
from rag.vector_store import build_vector_store

_store: Chroma | None = None


def get_retriever():
    """Return a singleton retriever."""
    global _store
    if _store is None:
        _store = build_vector_store()
    return _store.as_retriever(search_kwargs={"k": 6})


def retrieve_policy_context(query: str) -> str:
    """
    Retrieve relevant policy sections for a given query string.
    Returns concatenated text of top-k matches.
    """
    retriever = get_retriever()
    docs = retriever.invoke(query)
    sections = [f"[Source: {d.metadata.get('source', 'policy')}]\n{d.page_content}" for d in docs]
    return "\n\n---\n\n".join(sections)
