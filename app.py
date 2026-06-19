"""
app.py
──────
Persona-Aware Customer Support Agent
Main Streamlit application entry point.

Run: streamlit run app.py
"""

from __future__ import annotations

import json
import logging
import os
import sys
from pathlib import Path
from typing import Optional

# ── Safe stdout/stderr wrapping to prevent Windows flush errors ──────────────
if sys.platform == "win32":
    class SafeStream:
        def __init__(self, original):
            self._original = original

        def write(self, data):
            try:
                self._original.write(data)
            except OSError:
                pass

        def flush(self):
            try:
                self._original.flush()
            except OSError:
                pass

        def __getattr__(self, name):
            return getattr(self._original, name)

    sys.stderr = SafeStream(sys.stderr)
    sys.stdout = SafeStream(sys.stdout)

# Disable progress bars / tqdm to prevent windows console errors under Streamlit
os.environ["TQDM_DISABLE"] = "1"
os.environ["TRANSFORMERS_NO_TQDM"] = "1"
os.environ["HF_HUB_DISABLE_SYSPROGRESS"] = "1"

# ── Environment ──────────────────────────────────────────────────────────────
from dotenv import load_dotenv
load_dotenv()

import streamlit as st
import plotly.graph_objects as go
import google.genai as genai
from loguru import logger

# ── Project modules ──────────────────────────────────────────────────────────
from persona.classifier  import PersonaClassifier, Persona
from rag.document_loader import DocumentLoader
from rag.chunker         import DocumentChunker
from rag.vectorstore     import VectorStore
from rag.retriever       import Retriever
from response.generator  import ResponseGenerator
from escalation.escalation import EscalationEngine
from escalation.handoff    import HandoffGenerator

# ─────────────────────────────────────────────────────────────────────────────
# Logging Configuration
# ─────────────────────────────────────────────────────────────────────────────
log_dir = Path("logs")
log_dir.mkdir(exist_ok=True)

logger.remove()
logger.add(sys.stderr, level=os.getenv("LOG_LEVEL", "INFO"))
logger.add(
    str(log_dir / "app.log"),
    rotation="10 MB",
    retention="7 days",
    level="DEBUG",
)

# ─────────────────────────────────────────────────────────────────────────────
# Page Config
# ─────────────────────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="Persona-Aware Customer Support Agent",
    page_icon="🤖",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ─────────────────────────────────────────────────────────────────────────────
# Custom CSS
# ─────────────────────────────────────────────────────────────────────────────
st.markdown("""
<style>
/* ── Font & Base ── */
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap');

html, body, [class*="css"] {
    font-family: 'Inter', sans-serif;
}

/* ── Main Background ── */
.stApp {
    background: linear-gradient(135deg, #0f0c29 0%, #302b63 50%, #24243e 100%);
    color: #e8eaf6;
}

/* ── Sidebar ── */
[data-testid="stSidebar"] {
    background: rgba(15, 12, 41, 0.95);
    border-right: 1px solid rgba(255,255,255,0.1);
}

/* ── Card Containers ── */
.metric-card {
    background: rgba(255,255,255,0.07);
    border: 1px solid rgba(255,255,255,0.12);
    border-radius: 16px;
    padding: 20px;
    margin: 8px 0;
    backdrop-filter: blur(10px);
    transition: transform 0.2s;
}
.metric-card:hover { transform: translateY(-2px); }

/* ── Chat Messages ── */
.chat-message {
    display: flex;
    flex-direction: column;
    margin: 12px 0;
    animation: fadeIn 0.3s ease;
}
@keyframes fadeIn { from { opacity: 0; transform: translateY(10px); } to { opacity: 1; } }

.user-bubble {
    background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
    color: white;
    border-radius: 20px 20px 4px 20px;
    padding: 14px 18px;
    max-width: 80%;
    align-self: flex-end;
    box-shadow: 0 4px 20px rgba(102, 126, 234, 0.4);
    font-size: 0.95rem;
}

.assistant-bubble {
    background: rgba(255,255,255,0.09);
    border: 1px solid rgba(255,255,255,0.15);
    border-radius: 20px 20px 20px 4px;
    padding: 14px 18px;
    max-width: 85%;
    align-self: flex-start;
    backdrop-filter: blur(8px);
    font-size: 0.95rem;
    line-height: 1.7;
}

/* ── Persona Badges ── */
.persona-badge {
    display: inline-block;
    padding: 4px 14px;
    border-radius: 20px;
    font-size: 0.78rem;
    font-weight: 600;
    letter-spacing: 0.05em;
    text-transform: uppercase;
}
.badge-technical  { background: linear-gradient(135deg, #00b4d8, #0077b6); color: white; }
.badge-frustrated { background: linear-gradient(135deg, #f72585, #b5179e); color: white; }
.badge-executive  { background: linear-gradient(135deg, #f59e0b, #d97706); color: white; }
.badge-unknown    { background: rgba(255,255,255,0.2); color: #ccc; }

/* ── Escalation Status ── */
.escalation-yes {
    background: linear-gradient(135deg, #ef4444, #dc2626);
    color: white;
    padding: 8px 16px;
    border-radius: 10px;
    font-weight: 600;
    text-align: center;
}
.escalation-no {
    background: linear-gradient(135deg, #10b981, #059669);
    color: white;
    padding: 8px 16px;
    border-radius: 10px;
    font-weight: 600;
    text-align: center;
}

/* ── Source Pills ── */
.source-pill {
    display: inline-block;
    background: rgba(102, 126, 234, 0.2);
    border: 1px solid rgba(102, 126, 234, 0.4);
    color: #a5b4fc;
    padding: 3px 10px;
    border-radius: 20px;
    font-size: 0.75rem;
    margin: 2px;
}

/* ── Handoff JSON ── */
.handoff-container {
    background: rgba(0,0,0,0.3);
    border: 1px solid rgba(239, 68, 68, 0.3);
    border-radius: 12px;
    padding: 16px;
    font-family: 'Courier New', monospace;
    font-size: 0.82rem;
    color: #fca5a5;
}

/* ── Input box ── */
.stTextInput > div > div > input,
.stTextArea > div > div > textarea {
    background: rgba(255,255,255,0.08) !important;
    border: 1px solid rgba(255,255,255,0.2) !important;
    border-radius: 12px !important;
    color: white !important;
    font-family: 'Inter', sans-serif !important;
}

/* ── Buttons ── */
.stButton > button {
    background: linear-gradient(135deg, #667eea, #764ba2) !important;
    color: white !important;
    border: none !important;
    border-radius: 10px !important;
    font-weight: 600 !important;
    transition: all 0.2s !important;
}
.stButton > button:hover {
    transform: translateY(-1px) !important;
    box-shadow: 0 6px 20px rgba(102, 126, 234, 0.5) !important;
}

/* ── Expander ── */
.streamlit-expanderHeader {
    background: rgba(255,255,255,0.05) !important;
    border-radius: 8px !important;
    color: #c7d2fe !important;
}

/* ── Metrics ── */
[data-testid="stMetric"] {
    background: rgba(255,255,255,0.06);
    border-radius: 12px;
    padding: 12px;
    border: 1px solid rgba(255,255,255,0.1);
}

/* ── Scrollbar ── */
::-webkit-scrollbar { width: 6px; }
::-webkit-scrollbar-track { background: rgba(0,0,0,0.2); }
::-webkit-scrollbar-thumb { background: rgba(102,126,234,0.5); border-radius: 3px; }

/* ── Section divider ── */
hr { border-color: rgba(255,255,255,0.1) !important; }

/* ── Info / Success / Error boxes ── */
.stAlert {
    border-radius: 10px !important;
    background: rgba(255,255,255,0.05) !important;
    border: 1px solid rgba(255,255,255,0.15) !important;
}
</style>
""", unsafe_allow_html=True)


# ─────────────────────────────────────────────────────────────────────────────
# Session State Initialisation
# ─────────────────────────────────────────────────────────────────────────────

def _init_state() -> None:
    defaults: dict = {
        "conversation_history": [],   # [{role, content}]
        "kb_loaded": False,
        "negative_turn_count": 0,
        "turn_count": 0,
        "last_persona": None,
        "last_escalation": None,
        "last_retrieval": None,
        "last_handoff": None,
        "components": None,           # Lazy-loaded pipeline components
    }
    for key, val in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = val

_init_state()


# ─────────────────────────────────────────────────────────────────────────────
# Pipeline Bootstrap (cached per session)
# ─────────────────────────────────────────────────────────────────────────────

@st.cache_resource(show_spinner="⚙️ Initialising AI pipeline…")
def load_pipeline() -> dict:
    """Build and cache all pipeline components."""
    api_key = os.getenv("GOOGLE_API_KEY", "")
    if not api_key:
        st.error("❌ GOOGLE_API_KEY not found in environment. Add it to your .env file.")
        st.stop()

    client = genai.Client(api_key=api_key)
    model_name = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")

    vector_store = VectorStore(
        persist_directory=os.getenv("CHROMA_DB_PATH", "data/chroma_db"),
    )

    retriever = Retriever(
        vector_store=vector_store,
        top_k=int(os.getenv("TOP_K_RESULTS", 3)),
        confidence_threshold=float(os.getenv("CONFIDENCE_THRESHOLD", 0.4)),
    )

    return {
        "client":             client,
        "model_name":         model_name,
        "vector_store":       vector_store,
        "retriever":          retriever,
        "classifier":         PersonaClassifier(client, model_name),
        "generator":          ResponseGenerator(client, model_name),
        "escalation_engine":  EscalationEngine(),
        "handoff_generator":  HandoffGenerator(client, model_name),
        "loader":             DocumentLoader(os.getenv("DOCS_DIRECTORY", "docs")),
        "chunker":            DocumentChunker(),
    }


# ─────────────────────────────────────────────────────────────────────────────
# Knowledge Base Loading
# ─────────────────────────────────────────────────────────────────────────────

def load_knowledge_base(pipeline: dict) -> int:
    """Load, chunk, embed, and index all documents. Returns chunk count."""
    with st.spinner("📚 Loading and indexing knowledge base…"):
        docs   = pipeline["loader"].load_all()
        chunks = pipeline["chunker"].chunk(docs)
        if chunks:
            pipeline["vector_store"].add_documents(chunks)
    return len(chunks)


# ─────────────────────────────────────────────────────────────────────────────
# Helper: Persona Badge HTML
# ─────────────────────────────────────────────────────────────────────────────

def persona_badge(persona: Persona) -> str:
    cls_map = {
        Persona.TECHNICAL_EXPERT:   "badge-technical",
        Persona.FRUSTRATED_USER:    "badge-frustrated",
        Persona.BUSINESS_EXECUTIVE: "badge-executive",
        Persona.UNKNOWN:            "badge-unknown",
    }
    icon_map = {
        Persona.TECHNICAL_EXPERT:   "⚙️",
        Persona.FRUSTRATED_USER:    "😤",
        Persona.BUSINESS_EXECUTIVE: "💼",
        Persona.UNKNOWN:            "❓",
    }
    cls  = cls_map.get(persona, "badge-unknown")
    icon = icon_map.get(persona, "❓")
    return f'<span class="persona-badge {cls}">{icon} {persona.value}</span>'


# ─────────────────────────────────────────────────────────────────────────────
# Helper: Confidence Gauge
# ─────────────────────────────────────────────────────────────────────────────

def confidence_gauge(score: float, title: str = "Confidence") -> go.Figure:
    color = "#10b981" if score >= 0.6 else "#f59e0b" if score >= 0.4 else "#ef4444"
    fig = go.Figure(go.Indicator(
        mode="gauge+number",
        value=round(score * 100, 1),
        title={"text": title, "font": {"color": "#c7d2fe", "size": 13}},
        number={"suffix": "%", "font": {"color": color, "size": 20}},
        gauge={
            "axis": {"range": [0, 100], "tickcolor": "#6b7280"},
            "bar":  {"color": color},
            "bgcolor": "rgba(255,255,255,0.05)",
            "bordercolor": "rgba(255,255,255,0.1)",
            "steps": [
                {"range": [0, 40],  "color": "rgba(239,68,68,0.15)"},
                {"range": [40, 60], "color": "rgba(245,158,11,0.15)"},
                {"range": [60, 100],"color": "rgba(16,185,129,0.15)"},
            ],
            "threshold": {
                "line": {"color": "#c7d2fe", "width": 2},
                "thickness": 0.75,
                "value": 40,
            },
        },
    ))
    fig.update_layout(
        height=180,
        margin=dict(l=20, r=20, t=30, b=10),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font={"color": "#e8eaf6"},
    )
    return fig


# ─────────────────────────────────────────────────────────────────────────────
# Sidebar
# ─────────────────────────────────────────────────────────────────────────────

def render_sidebar(pipeline: dict) -> None:
    with st.sidebar:
        st.markdown("## 🤖 Support Agent")
        st.markdown("*Persona-Aware · RAG · Escalation*")
        st.divider()

        # ── Knowledge Base ────────────────────────────────────────────────
        st.markdown("### 📚 Knowledge Base")
        kb_count = pipeline["vector_store"].count()
        st.metric("Indexed Chunks", kb_count)

        if st.button("🔄 Reload Knowledge Base", use_container_width=True):
            pipeline["vector_store"].clear()
            count = load_knowledge_base(pipeline)
            st.session_state.kb_loaded = True
            st.success(f"✅ Indexed {count} chunks")
            st.rerun()

        if not st.session_state.kb_loaded and kb_count == 0:
            st.warning("Knowledge base is empty. Click **Reload Knowledge Base**.")

        st.divider()

        # ── Settings ─────────────────────────────────────────────────────
        st.markdown("### ⚙️ Settings")
        new_threshold = st.slider(
            "Escalation Threshold",
            min_value=0.0, max_value=1.0,
            value=float(os.getenv("CONFIDENCE_THRESHOLD", 0.4)),
            step=0.05,
            help="Retrieval confidence below this → escalate",
        )
        pipeline["retriever"].confidence_threshold = new_threshold
        pipeline["escalation_engine"].confidence_threshold = new_threshold

        new_top_k = st.slider(
            "Retrieved Chunks (Top-K)",
            min_value=1, max_value=10,
            value=pipeline["retriever"].top_k,
        )
        pipeline["retriever"].top_k = new_top_k

        st.divider()

        # ── Session Stats ─────────────────────────────────────────────────
        st.markdown("### 📊 Session Stats")
        col1, col2 = st.columns(2)
        col1.metric("Turns", st.session_state.turn_count)
        col2.metric("Escalations",
                    sum(1 for m in st.session_state.conversation_history
                        if m.get("role") == "escalation"))

        if st.session_state.last_persona:
            st.markdown(f"**Last Persona:** {st.session_state.last_persona.value}")

        st.divider()

        # ── Conversation History ──────────────────────────────────────────
        st.markdown("### 💬 History")
        if st.button("🗑️ Clear Conversation", use_container_width=True):
            st.session_state.conversation_history = []
            st.session_state.negative_turn_count = 0
            st.session_state.turn_count = 0
            st.session_state.last_persona = None
            st.session_state.last_escalation = None
            st.session_state.last_retrieval = None
            st.session_state.last_handoff = None
            st.rerun()

        # Show compact history
        with st.expander("View History", expanded=False):
            for msg in st.session_state.conversation_history[-10:]:
                role = msg.get("role", "user")
                icon = "👤" if role == "user" else "🤖"
                content = msg.get("content", "")[:100]
                st.markdown(f"{icon} **{role.title()}:** {content}…" if len(msg.get('content','')) > 100 else f"{icon} **{role.title()}:** {content}")

        st.divider()
        st.markdown(
            "<div style='text-align:center; color:#6b7280; font-size:0.75rem;'>"
            "Powered by Gemini 2.5 Flash + LangChain + ChromaDB"
            "</div>",
            unsafe_allow_html=True,
        )


# ─────────────────────────────────────────────────────────────────────────────
# Main Chat Processing
# ─────────────────────────────────────────────────────────────────────────────

def process_message(query: str, pipeline: dict) -> None:
    """Run the full pipeline for a user query and store results in session state."""

    # 1. Add user message to history
    st.session_state.conversation_history.append({"role": "user", "content": query})
    st.session_state.turn_count += 1

    # 2. Classify Persona
    persona_result = pipeline["classifier"].classify(
        query, st.session_state.conversation_history[:-1]
    )
    st.session_state.last_persona = persona_result.persona

    # Update negative turn count
    if persona_result.sentiment_label == "Negative":
        st.session_state.negative_turn_count += 1
    else:
        st.session_state.negative_turn_count = max(
            0, st.session_state.negative_turn_count - 1
        )

    # 3. Retrieve Documents
    retrieval_result = pipeline["retriever"].retrieve(query)
    st.session_state.last_retrieval = retrieval_result

    # 4. Evaluate Escalation
    escalation_decision = pipeline["escalation_engine"].evaluate(
        query=query,
        retrieval_result=retrieval_result,
        persona_result=persona_result,
        conversation_history=st.session_state.conversation_history,
        negative_turn_count=st.session_state.negative_turn_count,
    )
    st.session_state.last_escalation = escalation_decision

    # 5. Generate Response
    generation_result = pipeline["generator"].generate(
        query=query,
        persona=persona_result.persona,
        retrieval_result=retrieval_result,
        conversation_history=st.session_state.conversation_history[:-1],
        retriever=pipeline["retriever"],
    )

    # 6. Human Handoff (if escalated)
    handoff_summary = None
    if escalation_decision.should_escalate:
        handoff_summary = pipeline["handoff_generator"].generate(
            query=query,
            persona=persona_result.persona,
            escalation_decision=escalation_decision,
            retrieval_result=retrieval_result,
            conversation_history=st.session_state.conversation_history,
            sentiment=persona_result.sentiment_label,
        )
    st.session_state.last_handoff = handoff_summary

    # 7. Store assistant response
    assistant_message = {
        "role":             "assistant",
        "content":          generation_result.response_text,
        "persona":          persona_result,
        "retrieval":        retrieval_result,
        "escalation":       escalation_decision,
        "handoff":          handoff_summary,
    }
    st.session_state.conversation_history.append(assistant_message)


# ─────────────────────────────────────────────────────────────────────────────
# Render Chat
# ─────────────────────────────────────────────────────────────────────────────

def render_chat() -> None:
    """Render all conversation messages."""
    history = st.session_state.conversation_history
    if not history:
        st.markdown("""
        <div style="text-align:center; padding: 60px 20px; color: #6b7280;">
            <div style="font-size: 3rem; margin-bottom: 16px;">💬</div>
            <h3 style="color: #9ca3af;">Start the Conversation</h3>
            <p>Ask a question about passwords, billing, APIs, or account management.</p>
        </div>
        """, unsafe_allow_html=True)
        return

    for msg in history:
        role = msg.get("role", "user")

        if role == "user":
            st.markdown(
                f'<div class="chat-message">'
                f'<div class="user-bubble">{msg["content"]}</div>'
                f'</div>',
                unsafe_allow_html=True,
            )

        elif role == "assistant":
            st.markdown(
                f'<div class="chat-message">'
                f'<div class="assistant-bubble">{msg["content"]}</div>'
                f'</div>',
                unsafe_allow_html=True,
            )

            # ── Metadata Row ──────────────────────────────────────────────
            p_result = msg.get("persona")
            r_result = msg.get("retrieval")
            e_result = msg.get("escalation")
            h_result = msg.get("handoff")

            meta_cols = st.columns([2, 2, 2, 1])

            # Persona
            with meta_cols[0]:
                if p_result:
                    st.markdown(
                        f"**Detected Persona**<br>{persona_badge(p_result.persona)}",
                        unsafe_allow_html=True,
                    )
                    st.caption(f"Sentiment: {p_result.sentiment_label} ({p_result.sentiment_score:+.2f})")

            # Sources
            with meta_cols[1]:
                if r_result and r_result.sources:
                    st.markdown("**Sources Used**")
                    pills = " ".join(
                        f'<span class="source-pill">📄 {s}</span>'
                        for s in r_result.sources
                    )
                    st.markdown(pills, unsafe_allow_html=True)
                    scores = ", ".join(f"{s:.2f}" for s in r_result.scores)
                    st.caption(f"Similarity: {scores}")
                else:
                    st.markdown("**Sources**")
                    st.caption("No documents retrieved")

            # Escalation
            with meta_cols[2]:
                if e_result:
                    css = "escalation-yes" if e_result.should_escalate else "escalation-no"
                    label = "🚨 YES — ESCALATE" if e_result.should_escalate else "✅ NO — Handled"
                    st.markdown(f"**Escalation**")
                    st.markdown(f'<div class="{css}">{label}</div>', unsafe_allow_html=True)
                    if e_result.should_escalate:
                        st.caption(e_result.primary_reason.value)

            # Confidence gauge
            with meta_cols[3]:
                if r_result:
                    fig = confidence_gauge(r_result.top_score, "Score")
                    st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})

            # ── Expandable Details ────────────────────────────────────────
            with st.expander("🔍 Retrieved Context & Details"):
                if r_result and r_result.retrieved_docs:
                    for i, (doc, score) in enumerate(
                        zip(r_result.retrieved_docs, r_result.scores), start=1
                    ):
                        src  = doc.metadata.get("source_document", "Unknown")
                        page = doc.metadata.get("page_number_or_section", "N/A")
                        st.markdown(
                            f"**[{i}] {src}** | Section/Page: {page} | "
                            f"Score: `{score:.4f}`"
                        )
                        st.text_area(
                            label="",
                            value=doc.page_content,
                            height=100,
                            key=f"ctx_{id(msg)}_{i}",
                            disabled=True,
                        )
                else:
                    st.info("No documents retrieved for this query.")

                if p_result and p_result.key_signals:
                    st.markdown(f"**Key Signals:** {', '.join(p_result.key_signals)}")
                    st.markdown(f"**Classification Reasoning:** {p_result.reasoning}")

            # ── Handoff Summary ───────────────────────────────────────────
            if h_result:
                with st.expander("📋 Human Handoff Summary", expanded=True):
                    from escalation.handoff import HandoffGenerator
                    hg = HandoffGenerator.__new__(HandoffGenerator)
                    summary_json = json.dumps(
                        {
                            "persona": h_result.persona,
                            "issue": h_result.issue,
                            "documents_used": h_result.documents_used,
                            "conversation_history": h_result.conversation_history,
                            "attempted_steps": h_result.attempted_steps,
                            "recommendation": h_result.recommendation,
                            "escalation_reason": h_result.escalation_reason,
                            "sentiment": h_result.sentiment,
                        },
                        indent=2,
                        ensure_ascii=False,
                    )
                    st.markdown(
                        f'<div class="handoff-container"><pre>{summary_json}</pre></div>',
                        unsafe_allow_html=True,
                    )
                    col_a, col_b = st.columns(2)
                    col_a.download_button(
                        "⬇️ Download Handoff JSON",
                        data=summary_json,
                        file_name="handoff_summary.json",
                        mime="application/json",
                        key=f"dl_{id(msg)}",
                    )

            st.markdown("<br>", unsafe_allow_html=True)


# ─────────────────────────────────────────────────────────────────────────────
# Example Queries
# ─────────────────────────────────────────────────────────────────────────────

EXAMPLE_QUERIES = {
    "Technical Expert": [
        "How do I configure OAuth 2.0 refresh token rotation in your API?",
        "My API is returning 429 Too Many Requests — what's the rate limit algorithm?",
        "What SAML assertions are required for SSO configuration with Azure AD?",
    ],
    "Frustrated User": [
        "I've been locked out of my account AGAIN and nothing is working! This is ridiculous!",
        "I still can't log in after waiting 15 minutes. This is completely broken!",
        "My dashboard hasn't loaded for 2 hours and I have a presentation. Help!!!",
    ],
    "Business Executive": [
        "What is the SLA for critical security incidents and what is the resolution timeline?",
        "How does our subscription plan affect API call limits and business operations?",
        "What compliance certifications do you hold and what is the business impact?",
    ],
}


# ─────────────────────────────────────────────────────────────────────────────
# Main
# ─────────────────────────────────────────────────────────────────────────────

def main() -> None:
    pipeline = load_pipeline()

    # Auto-load KB on first run if docs exist but KB is empty
    if not st.session_state.kb_loaded and pipeline["vector_store"].count() == 0:
        docs_dir = Path(os.getenv("DOCS_DIRECTORY", "docs"))
        if docs_dir.exists() and any(docs_dir.rglob("*")):
            count = load_knowledge_base(pipeline)
            st.session_state.kb_loaded = True
            if count:
                st.success(f"✅ Auto-indexed {count} knowledge base chunks")
    elif pipeline["vector_store"].count() > 0:
        st.session_state.kb_loaded = True

    render_sidebar(pipeline)

    # ── Header ────────────────────────────────────────────────────────────
    st.markdown("""
    <div style="text-align:center; padding: 20px 0 10px;">
        <h1 style="
            background: linear-gradient(135deg, #667eea, #764ba2, #f093fb);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
            font-size: 2.2rem;
            font-weight: 700;
            margin: 0;
        ">🤖 Persona-Aware Customer Support Agent</h1>
        <p style="color: #9ca3af; margin-top: 8px;">
            Intelligent · Adaptive · Context-Aware · RAG-Powered
        </p>
    </div>
    """, unsafe_allow_html=True)

    # ── Status Bar ────────────────────────────────────────────────────────
    status_cols = st.columns(4)
    kb_count = pipeline["vector_store"].count()
    status_cols[0].metric("📚 KB Chunks", kb_count)
    status_cols[1].metric("💬 Turns", st.session_state.turn_count)
    status_cols[2].metric(
        "🎭 Persona",
        st.session_state.last_persona.value if st.session_state.last_persona else "—"
    )
    last_score = (
        st.session_state.last_retrieval.top_score
        if st.session_state.last_retrieval else 0
    )
    status_cols[3].metric("🎯 Last Score", f"{last_score:.3f}")

    st.divider()

    # ── Example Queries ───────────────────────────────────────────────────
    with st.expander("💡 Example Queries by Persona", expanded=False):
        ex_cols = st.columns(3)
        for col, (persona_name, queries) in zip(ex_cols, EXAMPLE_QUERIES.items()):
            with col:
                icon = {"Technical Expert": "⚙️", "Frustrated User": "😤", "Business Executive": "💼"}[persona_name]
                st.markdown(f"**{icon} {persona_name}**")
                for q in queries:
                    if st.button(q, key=f"ex_{q[:20]}", use_container_width=True):
                        process_message(q, pipeline)
                        st.rerun()

    st.divider()

    # ── Chat Display ──────────────────────────────────────────────────────
    chat_container = st.container()
    with chat_container:
        render_chat()

    # ── Input Area ────────────────────────────────────────────────────────
    st.divider()
    with st.form(key="chat_form", clear_on_submit=True):
        input_cols = st.columns([8, 1])
        with input_cols[0]:
            user_input = st.text_input(
                label="Your message",
                placeholder="Describe your issue or ask a question…",
                label_visibility="collapsed",
            )
        with input_cols[1]:
            submitted = st.form_submit_button("Send 🚀", use_container_width=True)

    if submitted and user_input.strip():
        if not st.session_state.kb_loaded and pipeline["vector_store"].count() == 0:
            st.warning("⚠️ Knowledge base is empty. Load documents first via the sidebar.")
        else:
            with st.spinner("🔍 Analysing query & generating response…"):
                process_message(user_input.strip(), pipeline)
            st.rerun()


if __name__ == "__main__":
    main()
