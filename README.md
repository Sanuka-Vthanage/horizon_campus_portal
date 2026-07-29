# Horizon Campus Academic Advisor Agent

An agentic AI system for Horizon Campus (Sri Lanka) that answers student queries about academic policies, course prerequisites, degree planning, and campus life. Built with LangGraph, MongoDB Atlas, and deployed on Streamlit Community Cloud.

---

## Project Description

This application helps Horizon Campus students with:

- **FAQ queries** — answers about attendance policy, fee structures, examination rules, societies, library services, etc.
- **Degree planning** — recommends course schedules based on completed courses, prerequisite chains, and credit limits
- **Rule validation** — checks plans against attendance requirements, fee status, disciplinary records, and academic policies

The system uses a **Routing** pattern to classify intent, a **Multi-Agent** loop (Advisor drafts plans, Evaluator validates them), and a **Reflective Loop** for automatic revision of rejected plans.

---

## Architecture

```
                         ┌──────────────────────────┐
                         │    Student Query Input   │
                         └─────────────┬────────────┘
                                       │
                                       ▼
                         ┌──────────────────────────┐
                         │   Router (Groq Llama 3   │
                         │   8B — cheap & fast)     │
                         └─────────────┬────────────┘
                                       │
                              ┌────────┴────────┐
                              │                 │
                              ▼                 ▼
                    ┌─────────────────┐  ┌─────────────────┐
                    │  FAQ Path       │  │  Planning Path  │
                    │ (DeepSeek R1)   │  │                 │
                    │ Direct answer   │  │  Advisor Agent  │
                    │ from RAG        │  │ (DeepSeek R1)   │
                    └─────────────────┘  └────────┬────────┘
                                                  │ (draft plan)
                                                  ▼
                                         ┌─────────────────┐
                                         │ Evaluator Agent │
                                         │ (Groq Llama 3   │
                                         │  70B — fast)    │
                                         └────────┬────────┘
                                              ┌───┴───┐
                                              │       │
                                              ▼       ▼
                                        APPROVED  REJECTED
                                              │       │
                                              │       └──→ Advisor (loop)
                                              ▼
                                      Final Response
```

---

## Agent Communication Flow

```
Student → Router           : query + completed_courses
Router  → FAQ_Answer       : intent="faq", context
Router  → Advisor          : intent="planning", context
Advisor → Evaluator        : draft_plan
Evaluator → Advisor (loop) : feedback (if rejected)
Evaluator → Student        : final_response (if approved)
```

---

## Design Patterns Used

| Pattern | Location | Description |
|---|---|---|
| **Routing** | `app/router.py` | Classifies query as FAQ or Degree Planning using a cheap model |
| **Multi-Agent Collaboration** | `app/agents.py` | Advisor Agent and Evaluator Agent exchange structured messages |
| **Reflective Loop** | `app/agents.py:73-76` | Rejected plans loop back to Advisor with evaluator feedback |
| **RAG (Retrieval-Augmented Generation)** | `app/rag.py` | Vector search over handbook chunks and academic rules via MongoDB Atlas |

---

## Model Selection Strategy

| Sub-task | Model | Provider | Latency | Cost | Context | Why Chosen |
|---|---|---|---|---|---|---|
| Intent Router | Llama 3.1 8B Instant | Groq | ~300ms | Free tier | 128K | Near-free, sub-second, sufficient for binary classification |
| FAQ Answer | DeepSeek R1 Distill Llama 70B | OpenRouter | ~2-3s | ~$0.23/M tokens | 32K | Strong reasoning for nuanced policy answers |
| Advisor Draft | DeepSeek R1 Distill Llama 70B | OpenRouter | ~3-5s | ~$0.23/M tokens | 32K | Complex multi-constraint planning needs deeper reasoning |
| Rule Evaluator | Llama 3.3 70B Versatile | Groq | ~1-2s | Free tier | 128K | Fast structured validation; Groq's speed avoids bottleneck |

---

## RAG Pipeline

### Corpus
- **30 handbook chunks** — generated from Horizon Campus policies (attendance, exams, fees, societies, etc.)
- **16 academic rules** — structured policy documents with categories (Attendance, Registration, Credits, etc.)

### Chunking Strategy
- **Chunk size:** ~200-300 words per chunk
- **Overlap:** None (handbook chunks are self-contained sections)
- **Text splitter:** Manual section-based splitting for semantic coherence

### Embedding Model
- **Model:** `all-MiniLM-L6-v2` (384-dim embeddings)
- **Reason:** Balances retrieval quality with low latency; runs locally without API costs
- **Vector store:** MongoDB Atlas Vector Search (cosine similarity)

### Retrieval Evaluation

| # | Query | Retrieved Contexts | Relevant? |
|---|---|---|---|
| 1 | "What is the minimum attendance required?" | ATT-001 rule, handbook chunk on attendance | Yes |
| 2 | "Can I register for CS2010 without completing CS1010?" | PRE-001 rule, CS2010 course entry | Yes |
| 3 | "How much is the repeat exam fee?" | RPT-001 rule, Fees collection | Yes |
| 4 | "What societies can I join?" | SOC-001 rule, societies data | Yes |
| 5 | "Am I eligible to graduate?" | GRD-002 rule, handbook on graduation requirements | Yes |

---

## Setup Instructions

### Prerequisites
- Python 3.10+
- MongoDB Atlas cluster (free M0 tier)
- Groq API key ([console.groq.com](https://console.groq.com))
- OpenRouter API key ([openrouter.ai/keys](https://openrouter.ai/keys))

### Local Setup

```bash
# Clone the repository
git clone https://github.com/your-username/horizon-campus-advisor.git
cd horizon-campus-advisor

# Create virtual environment
python -m venv .venv
.venv\Scripts\activate  # Windows
# source .venv/bin/activate  # macOS/Linux

# Install dependencies
pip install -r requirements.txt

# Set up environment variables
cp .env.example .env
# Edit .env with your API keys and MongoDB URI

# Seed the database
python -m app.seed_data

# Run the app
streamlit run ui.py
```

### MongoDB Atlas Setup
1. Create a free M0 cluster at [cloud.mongodb.com](https://cloud.mongodb.com)
2. Get your connection string (Drivers → Python)
3. Add it to `.env` as `MONGODB_ATLAS_URI`
4. After seeding, create two Atlas Search indexes via UI:
   - Collection: `handbook_chunks`, Index: `handbook_vector_index`
   - Collection: `rules`, Index: `rules_vector_index`
   - Both with: `{"mappings": {"dynamic": true, "fields": {"embedding": {"type": "knnVector", "dimensions": 384, "similarity": "cosine"}}}}`

### Streamlit Cloud Deployment
1. Push code to GitHub
2. Connect repo at [share.streamlit.io](https://share.streamlit.io)
3. Set secrets in dashboard:
   ```
   GROQ_API_KEY = "gsk_..."
   OPENROUTER_API_KEY = "sk-or-..."
   MONGODB_ATLAS_URI = "mongodb+srv://..."
   MONGODB_DB_NAME = "horizon_campus"
   ```
4. Deploy (no special config needed — `ui.py` is auto-detected)

---

## Live Demo

https://horizoncampusapp-wjhcuiazrpk6d2xvdpzmuk.streamlit.app/

---

## Known Limitations

- The reflective loop has a maximum of one revision cycle (avoids infinite loops on unsolvable requests)
- No authentication — student identity is inferred from user-provided course lists
- Works best with English queries; Sinhala/Tamil support is not implemented
- MongoDB Atlas Search indexes must be created manually in the Atlas UI
- Embedding model runs locally; very large deployments may want a hosted embedding API
- Session state is not persisted across Streamlit Cloud restarts

---

## GitHub Practices

- **Feature branches:** `feature/rag-pipeline`, `feature/agent-orchestration`, `feature/streamlit-ui`, `feature/model-router`
- **Pull requests:** Descriptive titles linking to issues
- **Commits:** Semantic messages (`feat:`, `fix:`, `docs:`, `refactor:`, `test:`)
- **Issues board:** Tracks milestones (Setup, Core Agents, UI, Deployment)

---

## License

Academic project — IT41043 Intelligent Systems (Agentic AI), Horizon Campus, Sri Lanka.
