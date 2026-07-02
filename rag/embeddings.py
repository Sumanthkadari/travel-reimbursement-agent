# """
# Embedding model initialization using SentenceTransformers (free, local, no API key needed).
# """
# #from langchain_community.embeddings import SentenceTransformerEmbeddings
# from langchain_community.embeddings import HuggingFaceEmbeddings
# import os

# _embedding_model = None


# def get_embeddings():
#     """Return a singleton embedding model instance."""
#     global _embedding_model
#     if _embedding_model is None:
#         model_name = os.getenv("EMBEDDING_MODEL", "all-MiniLM-L6-v2")
#         _embedding_model = SentenceTransformerEmbeddings(model_name=model_name)
#     return _embedding_model


"""
Embedding model initialization using HuggingFace (free, local).
"""

import os
from langchain_community.embeddings import HuggingFaceEmbeddings

_embedding_model = None


def get_embeddings():
    global _embedding_model

    if _embedding_model is None:
        model_name = os.getenv(
            "EMBEDDING_MODEL",
            "sentence-transformers/all-MiniLM-L6-v2",
        )

        _embedding_model = HuggingFaceEmbeddings(
            model_name=model_name
        )

    return _embedding_model