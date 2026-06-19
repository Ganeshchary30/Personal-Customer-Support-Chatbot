"""
escalation/handoff.py
──────────────────────
Generates a structured human-handoff summary when escalation is triggered.

Output format:
{
  "persona": str,
  "issue": str,
  "documents_used": list[str],
  "conversation_history": list[dict],
  "attempted_steps": list[str],
  "recommendation": str
}
"""

from __future__ import annotations

import json
import re
from dataclasses import asdict, dataclass
from typing import Optional

import google.genai as genai
from loguru import logger

from escalation.escalation import EscalationDecision
from persona.classifier import Persona
from rag.retriever import RetrievalResult


# ─────────────────────────────────────────────────────────────────────────────
# Data Classes
# ─────────────────────────────────────────────────────────────────────────────

@dataclass
class HandoffSummary:
    persona: str
    issue: str
    documents_used: list[str]
    conversation_history: list[dict]
    attempted_steps: list[str]
    recommendation: str
    escalation_reason: str
    sentiment: str


# ─────────────────────────────────────────────────────────────────────────────
# Prompt
# ─────────────────────────────────────────────────────────────────────────────

HANDOFF_PROMPT = """
You are a customer support AI preparing a handoff summary for a human agent.
Generate a concise, structured summary based on the information below.

PERSONA: {persona}
USER'S LATEST ISSUE: {query}
ESCALATION REASON: {escalation_reason}
DOCUMENTS CONSULTED: {documents}
CONVERSATION HISTORY:
{history}

Generate ONLY a valid JSON object with these exact keys:
{{
  "issue": "<one-paragraph summary of the customer's core issue>",
  "attempted_steps": ["<step 1>", "<step 2>", ...],
  "recommendation": "<what the human agent should do next>"
}}

Do not add any text outside the JSON.
"""


# ─────────────────────────────────────────────────────────────────────────────
# Handoff Generator
# ─────────────────────────────────────────────────────────────────────────────

class HandoffGenerator:
    """
    Creates a structured JSON handoff summary for human agents.
    """

    def __init__(self, client: genai.Client, model_name: str = "gemini-2.5-flash") -> None:
        self.client = client
        self.model_name = model_name

    def generate(
        self,
        query: str,
        persona: Persona,
        escalation_decision: EscalationDecision,
        retrieval_result: RetrievalResult,
        conversation_history: Optional[list[dict]] = None,
        sentiment: str = "Neutral",
    ) -> HandoffSummary:
        """
        Generate a handoff summary.

        Parameters
        ----------
        query                : Latest user query triggering escalation.
        persona              : Detected persona.
        escalation_decision  : Output from EscalationEngine.evaluate().
        retrieval_result     : Retrieved documents (may be empty).
        conversation_history : Full conversation history.
        sentiment            : Detected sentiment label.

        Returns
        -------
        HandoffSummary (also serializable to dict / JSON)
        """
        history = conversation_history or []
        history_str = self._format_history(history)
        docs_str = ", ".join(retrieval_result.sources) or "None"

        prompt = HANDOFF_PROMPT.format(
            persona=persona.value,
            query=query,
            escalation_reason=escalation_decision.primary_reason.value,
            documents=docs_str,
            history=history_str,
        )

        issue = query
        attempted_steps: list[str] = []
        recommendation = "Assign to Tier-2 support team for manual review."

        try:
            response = self.client.models.generate_content(
                model=self.model_name,
                contents=prompt,
            )
            raw = response.text.strip()

            # Strip markdown fences if present
            if raw.startswith("```"):
                raw = raw.split("```")[1]
                if raw.startswith("json"):
                    raw = raw[4:]

            data = json.loads(raw)
            issue           = data.get("issue", issue)
            attempted_steps = data.get("attempted_steps", [])
            recommendation  = data.get("recommendation", recommendation)
        except Exception as exc:
            logger.warning("Handoff prompt failed, using defaults: %s", exc)
            attempted_steps = self._extract_steps_from_history(history)

        summary = HandoffSummary(
            persona=persona.value,
            issue=issue,
            documents_used=retrieval_result.sources,
            conversation_history=self._clean_history(history),
            attempted_steps=attempted_steps,
            recommendation=recommendation,
            escalation_reason=escalation_decision.primary_reason.value,
            sentiment=sentiment,
        )

        logger.info("Handoff summary generated for persona=%s.", persona.value)
        return summary

    def to_json(self, summary: HandoffSummary, indent: int = 2) -> str:
        """Serialize HandoffSummary to a pretty-printed JSON string."""
        return json.dumps(asdict(summary), indent=indent, ensure_ascii=False)

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _format_history(history: list[dict]) -> str:
        lines = []
        for turn in history[-10:]:
            role = "Customer" if turn.get("role") == "user" else "Assistant"
            lines.append(f"{role}: {turn.get('content', '')[:400]}")
        return "\n".join(lines) or "No conversation history."

    @staticmethod
    def _clean_history(history: list[dict]) -> list[dict]:
        """Return a trimmed version of history for the JSON summary."""
        return [
            {"role": t.get("role", "user"), "content": t.get("content", "")[:500]}
            for t in history[-10:]
        ]

    @staticmethod
    def _extract_steps_from_history(history: list[dict]) -> list[str]:
        """Extract assistant messages as 'attempted steps' when Gemini fails."""
        steps = []
        for turn in history:
            if turn.get("role") == "assistant":
                content = turn.get("content", "")[:200]
                if content:
                    steps.append(content)
        return steps[:5]
