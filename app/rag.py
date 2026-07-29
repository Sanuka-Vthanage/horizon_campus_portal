from langchain_huggingface import HuggingFaceEmbeddings
from langchain_mongodb import MongoDBAtlasVectorSearch
from .config import MONGODB_ATLAS_URI, MONGODB_DB_NAME
from .db import get_collection

EMBEDDING_MODEL = "all-MiniLM-L6-v2"

_embeddings = None
_handbook_vector_store = None
_rules_vector_store = None


def get_embeddings():
    global _embeddings
    if _embeddings is None:
        _embeddings = HuggingFaceEmbeddings(model_name=EMBEDDING_MODEL)
    return _embeddings


def get_handbook_vector_store():
    global _handbook_vector_store
    if _handbook_vector_store is None:
        collection = get_collection("handbook_chunks")
        _handbook_vector_store = MongoDBAtlasVectorSearch(
            collection=collection,
            embedding=get_embeddings(),
            index_name="handbook_vector_index",
            text_key="text",
            embedding_key="embedding",
        )
    return _handbook_vector_store


def get_rules_vector_store():
    global _rules_vector_store
    if _rules_vector_store is None:
        collection = get_collection("rules")
        _rules_vector_store = MongoDBAtlasVectorSearch(
            collection=collection,
            embedding=get_embeddings(),
            index_name="rules_vector_index",
            text_key="content",
            embedding_key="embedding",
        )
    return _rules_vector_store


def query_similar(query, k=4):
    try:
        handbook_results = get_handbook_vector_store().similarity_search(query, k=k)
        rules_results = get_rules_vector_store().similarity_search(query, k=k)
    except Exception as e:
        raise ConnectionError(f"Vector search failed: {e}. Ensure Atlas Search indexes are active.")
    combined = handbook_results + rules_results
    seen = set()
    unique = []
    for doc in combined:
        if doc.page_content not in seen:
            seen.add(doc.page_content)
            unique.append(doc)
    return "\n\n".join([doc.page_content for doc in unique[:k]])


def get_embedding_dimension():
    return 384
