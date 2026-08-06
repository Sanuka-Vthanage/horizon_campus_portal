# Horizon Campus Academic Advisor

## Project Structure

├── data/
│   └── mock_dataset.json         # Seed data for MongoDB Atlas
├── app/
│   ├── __init__.py
│   ├── config.py                 # Env vars, Groq/OpenRouter model getters
│   ├── db.py                     # MongoDB Atlas client + collection helpers
│   ├── rag.py                    # Embeddings + Atlas Vector Search queries
│   ├── router.py                 # Intent classifier node
│   ├── agents.py                 # LangGraph state graph + node definitions
│   └── seed_data.py              # Script to seed MongoDB from mock_dataset.json
├── ui.py                         # Streamlit UI (single entry point)
├── requirements.txt
├── .env.example
├── .gitignore
├── AGENTS.md
└── README.md

## Environment Variables
```
GROQ_API_KEY          # From console.groq.com
OPENROUTER_API_KEY    # From openrouter.ai/keys
MONGODB_ATLAS_URI     # From Atlas cluster → Connect → Drivers
MONGODB_DB_NAME       # Default: horizon_campus
```

