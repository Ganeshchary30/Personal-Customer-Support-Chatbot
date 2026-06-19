# 🤖 Persona-Aware Customer Support Agent

> An AI-powered customer support assistant that automatically detects customer personas, retrieves context from a knowledge base using RAG, generates persona-adaptive responses, and escalates conversations to human agents when necessary.

[![Python](https://img.shields.io/badge/Python-3.11+-blue?logo=python)](https://python.org)
[![Streamlit](https://img.shields.io/badge/Streamlit-1.35+-red?logo=streamlit)](https://streamlit.io)
[![Gemini](https://img.shields.io/badge/Gemini-2.5%20Flash-orange?logo=google)](https://ai.google.dev)
[![LangChain](https://img.shields.io/badge/LangChain-0.2+-green)](https://langchain.com)
[![ChromaDB](https://img.shields.io/badge/ChromaDB-0.5+-purple)](https://www.trychroma.com)
[![License](https://img.shields.io/badge/License-MIT-lightgrey)](LICENSE)

---

## 📐 Architecture Diagram

```
┌──────────────────────────────────────────────────────────────────────────────┐
│                     PERSONA-AWARE CUSTOMER SUPPORT AGENT                     │
└──────────────────────────────────────────────────────────────────────────────┘

  ┌─────────────┐
  │  User Query │
  └──────┬──────┘
         │
         ▼
  ┌──────────────────────────────────────────────────────────────────────────┐
  │                         STREAMLIT UI (app.py)                            │
  │  Chat Interface · Persona Badge · Source Pills · Confidence Gauge        │
  │  Escalation Status · Handoff JSON Display · Conversation History Panel   │
  └──┬───────────────────────┬──────────────────────┬───────────────────────┘
     │                       │                      │
     ▼                       ▼                      ▼
  ┌──────────────┐    ┌──────────────────┐   ┌─────────────────┐
  │   PERSONA    │    │    RAG PIPELINE   │   │   ESCALATION    │
  │  CLASSIFIER  │    │                  │   │    ENGINE       │
  │              │    │ Document Loader  │   │                 │
  │  ► Gemini    │    │  (PDF/DOCX/      │   │ ► Low Confidence│
  │    LLM Call  │    │   TXT/MD)        │   │ ► No Docs Found │
  │              │    │        │         │   │ ► Billing/Legal │
  │  ► TextBlob  │    │  Chunker (500c)  │   │ ► Dissatisfied  │
  │    Sentiment │    │        │         │   │ ► Explicit Ask  │
  │              │    │  Sentence        │   └────────┬────────┘
  │  ► Heuristic │    │  Transformers    │            │
  │    Fallback  │    │  Embeddings      │            ▼
  └──────┬───────┘    │        │         │   ┌─────────────────┐
         │            │  ChromaDB        │   │  HANDOFF        │
         │            │  VectorStore     │   │  GENERATOR      │
         │            │        │         │   │                 │
         │            │  Retriever       │   │  ► Gemini       │
         │            │  (Top-K + Score) │   │    Structured   │
         │            └────────┬─────────┘   │    JSON Summary │
         │                     │             └────────┬────────┘
         │                     │                      │
         └──────────┬──────────┘                      │
                    │                                 │
                    ▼                                 │
  ┌──────────────────────────────────────┐           │
  │        RESPONSE GENERATOR            │           │
  │                                      │           │
  │  Per-Persona Prompt Templates:       │           │
  │  ● Technical Expert  → Detailed      │           │
  │  ● Frustrated User   → Empathetic    │           │
  │  ● Business Exec     → Concise       │           │
  │                                      │           │
  │  ► Gemini 2.5 Flash                  │           │
  │  ► Context-grounded (no hallucinate) │           │
  └──────────────┬───────────────────────┘           │
                 │                                   │
                 ▼                                   ▼
  ┌───────────────────────────────────────────────────────┐
  │                    STREAMLIT UI                        │
  │  Response · Persona · Sources · Score · Escalation     │
  │  Handoff JSON · Download Button · History Panel        │
  └───────────────────────────────────────────────────────┘
```

---

## 🌟 Features

| Feature | Description |
|---------|-------------|
| 🎭 **Persona Detection** | Classifies users as Technical Expert, Frustrated User, or Business Executive using Gemini |
| 📚 **RAG Pipeline** | Loads PDF, DOCX, TXT, MD docs → chunks → embeds → indexes in ChromaDB |
| 🧠 **Adaptive Responses** | Three distinct Gemini prompt templates, one per persona |
| 🚨 **Escalation Engine** | Multi-signal escalation: confidence, sentiment, billing, legal, keywords |
| 📋 **Human Handoff** | Generates structured JSON summary for human agents |
| 💬 **Multi-turn Memory** | Full conversation history passed to classifier and generator |
| 😊 **Sentiment Analysis** | TextBlob polarity tracking across turns |
| 📊 **Confidence Visualization** | Plotly gauge charts for retrieval confidence |
| ⬇️ **Export** | Download handoff JSON directly from the UI |

---

## 📁 Project Structure

```
persona-support-agent/
│
├── app.py                          # Streamlit entry point
├── requirements.txt                # Python dependencies
├── .env.example                    # Environment variables template
├── generate_docs.py                # Script to generate sample knowledge base docs
├── README.md                       # This file
│
├── docs/                           # Knowledge base documents
│   ├── login_troubleshooting.md
│   ├── api_authentication_guide.md
│   ├── account_lockout_policy.txt
│   ├── subscription_management.md
│   ├── user_management_guide.md
│   ├── dashboard_troubleshooting.md
│   ├── billing_faq.docx            # Generated by generate_docs.py
│   ├── refund_policy.docx          # Generated by generate_docs.py
│   ├── password_reset_guide.txt    # Generated by generate_docs.py
│   └── security_policy.txt        # Generated by generate_docs.py
│
├── persona/
│   ├── __init__.py
│   └── classifier.py               # PersonaClassifier + TextBlob sentiment
│
├── rag/
│   ├── __init__.py
│   ├── document_loader.py          # PDF/DOCX/TXT/MD loader
│   ├── chunker.py                  # RecursiveCharacterTextSplitter wrapper
│   ├── embeddings.py               # SentenceTransformer wrapper
│   ├── vectorstore.py              # ChromaDB persistent store
│   └── retriever.py                # High-level retrieval + confidence
│
├── response/
│   ├── __init__.py
│   └── generator.py                # Persona-adaptive Gemini generator
│
├── escalation/
│   ├── __init__.py
│   ├── escalation.py               # Multi-signal escalation engine
│   └── handoff.py                  # Structured JSON handoff generator
│
├── data/
│   └── chroma_db/                  # ChromaDB persistent storage (auto-created)
│
└── logs/
    └── app.log                     # Application logs (auto-created)
```

---

## 🚀 Installation

### Prerequisites
- Python 3.11 or higher
- A Google Gemini API key ([Get one here](https://ai.google.dev/))

### Step 1: Clone the Repository
```bash
git clone https://github.com/yourname/persona-support-agent.git
cd persona-support-agent
```

### Step 2: Create a Virtual Environment
```bash
python -m venv venv

# Windows
venv\Scripts\activate

# macOS/Linux
source venv/bin/activate
```

### Step 3: Install Dependencies
```bash
pip install -r requirements.txt
```

> **Note:** The first run will download the `all-MiniLM-L6-v2` sentence transformer model (~90 MB).

### Step 4: Configure Environment Variables
```bash
cp .env.example .env
```
Edit `.env` and add your Google Gemini API key:
```env
GOOGLE_API_KEY=your_actual_gemini_api_key_here
```

### Step 5: Generate Sample Knowledge Base Documents
```bash
python generate_docs.py
```
This creates DOCX and additional TXT files in the `docs/` directory.

### Step 6: Run the Application
```bash
streamlit run app.py
```
The app will automatically open at `http://localhost:8501`.

---

## ⚙️ Configuration

All settings are configurable via `.env`:

| Variable | Default | Description |
|----------|---------|-------------|
| `GOOGLE_API_KEY` | — | **Required.** Your Gemini API key |
| `GEMINI_MODEL` | `gemini-2.5-flash` | Gemini model to use |
| `GEMINI_TEMPERATURE` | `0.3` | Response creativity (0=deterministic) |
| `GEMINI_MAX_OUTPUT_TOKENS` | `2048` | Max response length |
| `DOCS_DIRECTORY` | `docs` | Knowledge base documents folder |
| `CHROMA_DB_PATH` | `data/chroma_db` | ChromaDB persistence path |
| `CHUNK_SIZE` | `500` | Document chunk size (characters) |
| `CHUNK_OVERLAP` | `50` | Overlap between chunks |
| `TOP_K_RESULTS` | `3` | Number of retrieved chunks per query |
| `CONFIDENCE_THRESHOLD` | `0.4` | Below this → escalate |
| `MAX_UNSATISFIED_TURNS` | `3` | Negative turns before escalation |
| `EMBEDDING_MODEL` | `all-MiniLM-L6-v2` | Sentence transformer model |

---

## 🎭 Persona Detection

| Persona | Signals | Response Style |
|---------|---------|---------------|
| **⚙️ Technical Expert** | API, logs, config, stack trace, endpoint, OAuth | Detailed, root-cause, step-by-step, technical terminology |
| **😤 Frustrated User** | Emotional language, urgency, caps, "again", "still broken" | Empathetic, simple, reassuring, action-oriented |
| **💼 Business Executive** | Timeline, SLA, ROI, impact, revenue, stakeholder | Concise, outcome-focused, minimal jargon, resolution ETA |

---

## 🚨 Escalation Triggers

Escalation is triggered when **any** of the following conditions are met:

1. **Low Confidence** — retrieval similarity score below threshold (default: 0.4)
2. **No Documents** — knowledge base returns no relevant chunks
3. **User Dissatisfied** — 3+ consecutive negative-sentiment turns
4. **Billing Issue** — keywords: bill, invoice, refund, payment, charge, etc.
5. **Legal Issue** — keywords: lawsuit, GDPR, compliance, contract, breach, etc.
6. **Account-Sensitive** — keywords: delete account, data deletion, account suspended, etc.
7. **Explicit Request** — keywords: human agent, speak to someone, manager, escalate, etc.

---

## 📋 Handoff Summary Format

When escalated, the system generates:
```json
{
  "persona": "Frustrated User",
  "issue": "Customer has been locked out of their account...",
  "documents_used": ["account_lockout_policy.txt", "login_troubleshooting.md"],
  "conversation_history": [
    {"role": "user", "content": "I can't log in!"},
    {"role": "assistant", "content": "I understand your frustration..."}
  ],
  "attempted_steps": [
    "Advised waiting 15 minutes for automatic unlock",
    "Suggested password reset via email"
  ],
  "recommendation": "Escalate to Tier-2 support. Verify user identity and manually unlock account.",
  "escalation_reason": "User repeatedly dissatisfied",
  "sentiment": "Negative"
}
```

---

## 💬 Example Queries

### Technical Expert Queries
- *"How do I configure OAuth 2.0 refresh token rotation in your API?"*
- *"My API is returning 429 Too Many Requests — what's the rate limit algorithm?"*
- *"What SAML assertions are required for SSO configuration with Azure AD?"*

### Frustrated User Queries
- *"I've been locked out of my account AGAIN and nothing is working! This is ridiculous!"*
- *"I still can't log in after waiting 15 minutes. This is completely broken!"*
- *"My dashboard hasn't loaded for 2 hours and I have a presentation NOW!!!"*

### Business Executive Queries
- *"What is the SLA for critical security incidents?"*
- *"How does our subscription plan affect API call limits and business operations?"*
- *"What compliance certifications do you hold?"*

---

## 🖼️ Screenshots

> **Note:** Run the app locally to see the live interface.

The application features:
- **Chat-style interface** with gradient user/assistant bubbles
- **Persona badges** (colored by persona type)
- **Confidence gauge** (Plotly indicator chart)
- **Source pills** showing retrieved document names
- **Escalation status** (green/red badge)
- **Collapsible handoff JSON** with download button
- **Dark gradient UI** with glassmorphism effects

---

## 🔧 Development

### Running Tests
```bash
python -m pytest tests/ -v
```

### Adding New Documents
1. Place documents in the `docs/` folder (PDF, DOCX, TXT, or MD format).
2. Click **"Reload Knowledge Base"** in the sidebar to re-index.

### Extending Personas
To add a new persona:
1. Add to `Persona` enum in `persona/classifier.py`.
2. Add a prompt template to `TEMPLATES` in `response/generator.py`.
3. Update the classifier prompt with new persona description.

---

## 📦 Dependencies

| Package | Purpose |
|---------|---------|
| `streamlit` | Web UI framework |
| `google-generativeai` | Gemini API client |
| `langchain` | Document processing, text splitting |
| `chromadb` | Vector store (persistent) |
| `sentence-transformers` | Text embeddings (all-MiniLM-L6-v2) |
| `pypdf` | PDF loading |
| `python-docx` | DOCX loading |
| `textblob` | Sentiment analysis |
| `plotly` | Confidence gauge visualization |
| `loguru` | Structured logging |
| `python-dotenv` | Environment variable management |

---

## 🛡️ Security Notes

- API keys are loaded from `.env` — never commit `.env` to version control.
- Add `.env` to `.gitignore`.
- ChromaDB data is stored locally at `data/chroma_db/`.

---

## 📄 License

MIT License — see [LICENSE](LICENSE) for details.

---

## 🤝 Contributing

1. Fork the repository.
2. Create a feature branch: `git checkout -b feature/your-feature`.
3. Commit changes: `git commit -m "Add your feature"`.
4. Push: `git push origin feature/your-feature`.
5. Open a Pull Request.

---

*Built with ❤️ using Google Gemini 2.5 Flash, LangChain, ChromaDB, and Streamlit.*
