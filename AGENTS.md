# Horizon Campus Academic Advisor — AI Coding Guide

## Project Type
Streamlit + LangGraph agentic AI app, deployed on Streamlit Community Cloud.
Domain: university course advising and policy Q&A for Horizon Campus (Sri Lanka).

## Architecture Patterns Used
- **Routing** — `app/router.py` classifies FAQ vs Degree Planning intent using Groq Llama 3 8B
- **Multi-Agent Collaboration** — Advisor drafts course plans, Evaluator validates them
- **Reflective Loop** — Rejected plans loop back to Advisor with evaluator feedback for revision
- **RAG** — MongoDB Atlas Vector Search over handbook chunks + academic rules

## Code Conventions
- Python 3.10+, type hints required on all function signatures and TypedDict states
- Imports: stdlib → third-party → local (`app.*`)
- No inline comments unless explaining *why*, not *what*
- Use f-strings, not `.format()` or `%`
- Streamlit: single `ui.py` entry point
- LangGraph nodes in `app/agents.py`, each a standalone function returning a dict

## Project Structure
```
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
```

## Models
| Sub-task | Model | Provider | File |
|---|---|---|---|
| Intent Router | Llama 3.1 8B Instant | Groq | `app/router.py` |
| FAQ Answer | DeepSeek R1 Distill Llama 70B | OpenRouter | `app/agents.py` |
| Advisor Draft | DeepSeek R1 Distill Llama 70B | OpenRouter | `app/agents.py` |
| Rule Evaluator | Llama 3.3 70B Versatile | Groq | `app/agents.py` |

## Key Dependencies
- `langgraph` — agent workflow (StateGraph, conditional edges)
- `langchain-mongodb` — Atlas Vector Search integration
- `pymongo` — MongoDB driver
- `langchain-groq` — Groq LLM provider
- `langchain-openai` — OpenRouter LLM provider (OpenAI-compatible API)
- `langchain-huggingface` — HuggingFaceEmbeddings for all-MiniLM-L6-v2
- `sentence-transformers` — local embedding model runtime
- `streamlit` — UI framework

## Environment Variables
```
GROQ_API_KEY          # From console.groq.com
OPENROUTER_API_KEY    # From openrouter.ai/keys
MONGODB_ATLAS_URI     # From Atlas cluster → Connect → Drivers
MONGODB_DB_NAME       # Default: horizon_campus
```
Loaded via `python-dotenv` in `app/config.py` or as Streamlit secrets on Cloud.

## MongoDB Atlas Schema

### Regular Collections
| Collection | Key Fields |
|---|---|
| `faculties` | _id, name, dean, code |
| `programs` | _id, code, name, faculty_id, total_credits, duration_years |
| `courses` | _id, code, name, program_id, credits, semester, prerequisites[], description |
| `students` | _id, reg_no, name, email, program_id, enrollment_year, gpa, completed_courses[] |
| `attendance` | _id, student_id, course_code, total_classes, attended_classes |
| `fees` | _id, student_id, fee_type, amount, status, due_date |
| `societies` | _id, name, category, members[{student_id, role}] |
| `disciplinary_records` | _id, student_id, violation, action, status, date |

### Vector Collections (require Atlas Search indexes)
| Collection | Vector Index Name | Text Field | Embedding Field |
|---|---|---|---|
| `handbook_chunks` | `handbook_vector_index` | `text` | `embedding` |
| `rules` | `rules_vector_index` | `content` | `embedding` |

## Atlas Search Index Definitions
Create these in MongoDB Atlas UI → Atlas Search → Create Index → JSON Editor.

**For `handbook_chunks`:**
```json
{
  "mappings": {
    "dynamic": true,
    "fields": {
      "embedding": {
        "type": "knnVector",
        "dimensions": 384,
        "similarity": "cosine"
      }
    }
  }
}
```

**For `rules`:**
```json
{
  "mappings": {
    "dynamic": true,
    "fields": {
      "embedding": {
        "type": "knnVector",
        "dimensions": 384,
        "similarity": "cosine"
      }
    }
  }
}
```

## LangGraph Workflow
```
START → retrieve (RAG context from Atlas)
         ↓
       router (classify intent)
         ↓
      ┌────┴────┐
      │ FAQ     │  Planning
      │ ↓       │     ↓
      │ faq_    │  advisor (draft plan)
      │ answer  │     ↓
      └─────────┘  evaluator (validate)
                      ├── approved → END (output response)
                      └── rejected → advisor (loop with feedback)
```

## Streamlit Rules
- Use `st.chat_message` for conversation UI
- Use `st.status` with expanded=True during agent calls to show progress
- Sidebar for completed courses input and conversation controls
- Errors display inline via `st.error`
- Session state holds `messages` list and compiled `graph`

## Seeding Data
```bash
python -m app.seed_data
```
This reads `data/mock_dataset.json`, inserts regular collections directly, and uses `MongoDBAtlasVectorSearch.add_texts()` for vector collections. Atlas Search indexes must exist before querying.
