import json
import os
from dotenv import load_dotenv
from pymongo import MongoClient
from pymongo.errors import ConnectionFailure
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_mongodb import MongoDBAtlasVectorSearch

load_dotenv()

DB_URI = os.getenv("MONGODB_ATLAS_URI", "")
DB_NAME = os.getenv("MONGODB_DB_NAME", "horizon_campus")

DATA_FILE = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data", "mock_dataset.json")

EMBEDDING_MODEL = "all-MiniLM-L6-v2"

REGULAR_COLLECTIONS = ["faculties", "programs", "courses", "students", "attendance", "fees", "societies", "disciplinary_records"]

VECTOR_COLLECTIONS = {
    "handbook_chunks": {
        "index_name": "handbook_vector_index",
        "text_key": "text",
        "embedding_key": "embedding",
        "text_field": "text",
        "metadata_fields": ["source"]
    },
    "rules": {
        "index_name": "rules_vector_index",
        "text_key": "content",
        "embedding_key": "embedding",
        "text_field": "content",
        "metadata_fields": ["rule_id", "category", "title"]
    }
}


def load_data():
    with open(DATA_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


def seed_regular_collections(db, data):
    for coll_name in REGULAR_COLLECTIONS:
        if coll_name in data:
            collection = db[coll_name]
            existing = collection.count_documents({})
            if existing > 0:
                print(f"  {coll_name}: {existing} documents exist, skipping")
            else:
                result = collection.insert_many(data[coll_name])
                print(f"  {coll_name}: inserted {len(result.inserted_ids)} documents")


def seed_vector_collections(db, data, embeddings):
    for coll_name, config in VECTOR_COLLECTIONS.items():
        if coll_name not in data:
            continue
        collection = db[coll_name]
        existing = collection.count_documents({})
        if existing > 0:
            print(f"  {coll_name}: {existing} documents exist, skipping")
            continue

        items = data[coll_name]
        texts = []
        metadatas = []

        for item in items:
            text = item[config["text_field"]]
            metadata = {k: item[k] for k in config["metadata_fields"] if k in item}
            texts.append(text)
            metadatas.append(metadata)

        vector_store = MongoDBAtlasVectorSearch(
            collection=collection,
            embedding=embeddings,
            index_name=config["index_name"],
            text_key=config["text_key"],
            embedding_key=config["embedding_key"],
        )

        vector_store.add_texts(texts=texts, metadatas=metadatas)
        print(f"  {coll_name}: added {len(texts)} documents with embeddings")


def main():
    if not DB_URI:
        print("ERROR: MONGODB_ATLAS_URI environment variable not set.")
        print("Create a .env file or set the environment variable.")
        return

    print("Connecting to MongoDB Atlas...")
    try:
        client = MongoClient(DB_URI)
        client.admin.command("ping")
        print("  Connected successfully")
    except ConnectionFailure as e:
        print(f"  Connection failed: {e}")
        return

    db = client[DB_NAME]

    print("Loading mock data...")
    data = load_data()
    print(f"  Loaded {len(data)} collections")

    print("\nSeeding regular collections...")
    seed_regular_collections(db, data)

    print("\nInitializing embeddings model...")
    print(f"  Loading {EMBEDDING_MODEL}...")
    embeddings = HuggingFaceEmbeddings(model_name=EMBEDDING_MODEL)

    print("\nSeeding vector collections...")
    seed_vector_collections(db, data, embeddings)

    print("\nDone! Data seeding complete.")
    print(f"\nIMPORTANT: Create Atlas Search indexes in MongoDB Atlas UI:")
    for coll_name, config in VECTOR_COLLECTIONS.items():
        print(f"  - Collection '{coll_name}': create index '{config['index_name']}'")
        print(f"    with path '{config['embedding_key']}', dimensions 384, similarity cosine")


if __name__ == "__main__":
    main()
