from dotenv import load_dotenv
load_dotenv()

from langchain_huggingface import HuggingFaceEmbeddings
from langchain_mongodb import MongoDBAtlasVectorSearch
from app.db import get_collection

EMBEDDING_MODEL = "all-MiniLM-L6-v2"
embeddings = HuggingFaceEmbeddings(model_name=EMBEDDING_MODEL)

rules_coll = get_collection("rules")
chunks_coll = get_collection("handbook_chunks")

# --- Update rules ---
new_rules = list(rules_coll.find({"embedding": {"$exists": False}}))
if new_rules:
    print(f"Adding embeddings for {len(new_rules)} new rules...")
    vs = MongoDBAtlasVectorSearch(
        collection=rules_coll,
        embedding=embeddings,
        index_name="rules_vector_index",
        text_key="content",
        embedding_key="embedding",
    )
    texts = [r["content"] for r in new_rules]
    metadatas = [{"rule_id": r["rule_id"], "category": r["category"], "title": r["title"]} for r in new_rules]
    vs.add_texts(texts=texts, metadatas=metadatas)
    print("  Done.")
else:
    print("All rules already have embeddings.")

# --- Update handbook chunks ---
new_chunks = list(chunks_coll.find({"embedding": {"$exists": False}}))
if new_chunks:
    print(f"Adding embeddings for {len(new_chunks)} new handbook chunks...")
    vs = MongoDBAtlasVectorSearch(
        collection=chunks_coll,
        embedding=embeddings,
        index_name="handbook_vector_index",
        text_key="text",
        embedding_key="embedding",
    )
    texts = [c["text"] for c in new_chunks]
    metadatas = [{"source": c["source"]} for c in new_chunks]
    vs.add_texts(texts=texts, metadatas=metadatas)
    print("  Done.")
else:
    print("All handbook chunks already have embeddings.")

print("\nUpdate complete!")
