import os
from dotenv import load_dotenv
from langchain_groq import ChatGroq
from langchain_openai import ChatOpenAI

load_dotenv()

GROQ_API_KEY = os.getenv("GROQ_API_KEY")
OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY")
MONGODB_ATLAS_URI = os.getenv("MONGODB_ATLAS_URI")
MONGODB_DB_NAME = os.getenv("MONGODB_DB_NAME", "horizon_campus")


def get_groq_llm(model="llama-3.3-70b-versatile"):
    return ChatGroq(
        model=model,
        temperature=0.2,
        groq_api_key=GROQ_API_KEY,
        timeout=30,
        max_retries=1
    )


def get_fast_groq_llm(model="llama-3.1-8b-instant"):
    return ChatGroq(
        model=model,
        temperature=0.1,
        groq_api_key=GROQ_API_KEY,
        timeout=15,
        max_retries=1
    )


def get_openrouter_llm(model="deepseek/deepseek-r1-distill-llama-70b"):
    return ChatOpenAI(
        model=model,
        temperature=0.2,
        api_key=OPENROUTER_API_KEY,
        base_url="https://openrouter.ai/api/v1",
        timeout=30,
        max_retries=1
    )
