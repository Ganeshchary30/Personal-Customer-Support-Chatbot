"""
persona/classifier.py
─────────────────────
Detects the customer persona from their message using Google Gemini.

Personas
--------
- TechnicalExpert   : Uses technical jargon, asks for logs/API details.
- FrustratedUser    : Emotionally charged, repetitive complaints, urgency.
- BusinessExecutive : Outcome-focused, concise, interested in timelines/impact.
"""

from __future__ import annotations

import json
import logging
from dataclasses import dataclass
from enum import Enum
from typing import Optional

import google.genai as genai
from google.genai import types as genai_types
from textblob import TextBlob

logger = logging.getLogger(__name__)


# ─────────────────────────────────────────────────────────────────────────────
# Enum & Data Classes
# ─────────────────────────────────────────────────────────────────────────────

class Persona(str, Enum):
    TECHNICAL_EXPERT = "Technical Expert"
    FRUSTRATED_USER  = "Frustrated User"
    BUSINESS_EXECUTIVE = "Business Executive"
    UNKNOWN = "Unknown"


@dataclass
class PersonaResult:
    persona: Persona
    confidence: float          # 0.0 – 1.0
    reasoning: str
    sentiment_score: float     # −1.0 (negative) to +1.0 (positive)
    sentiment_label: str       # Positive / Neutral / Negative
    key_signals: list[str]


# ─────────────────────────────────────────────────────────────────────────────
# Prompt Templates
# ─────────────────────────────────────────────────────────────────────────────

CLASSIFICATION_PROMPT = """
You are an expert customer persona classifier for a customer support system.

Analyze the customer message below and classify it into exactly ONE of these personas:

1. **Technical Expert**
   - Uses technical terminology (API, logs, configuration, stack trace, endpoint, etc.)
   - Asks for root-cause analysis or detailed explanations
   - References specific error codes, system components, or developer tools
   - Confident in technical vocabulary

2. **Frustrated User**
   - Uses emotional or urgent language (e.g. "still broken", "again", "unacceptable")
   - Expresses dissatisfaction or frustration explicitly
   - Repeats the same problem multiple times
   - Uses exclamation marks, capslock, or strong negative words

3. **Business Executive**
   - Outcome-focused; asks about impact, timelines, ROI, SLAs
   - Wants concise, high-level answers
   - Avoids technical deep-dives
   - References business metrics, contracts, or teams

Customer Message:
\"\"\"
{message}
\"\"\"

Conversation History (last 3 turns):
\"\"\"
{history}
\"\"\"

Respond ONLY with valid JSON in this exact format:
{{
  "persona": "<Technical Expert|Frustrated User|Business Executive>",
  "confidence": <float 0.0-1.0>,
  "reasoning": "<one sentence explaining why>",
  "key_signals": ["<signal1>", "<signal2>", "<signal3>"]
}}
"""


# ─────────────────────────────────────────────────────────────────────────────
# Classifier
# ─────────────────────────────────────────────────────────────────────────────

class PersonaClassifier:
    """Uses Gemini to classify customer personas and TextBlob for sentiment."""

    _PERSONA_MAP = {
        "Technical Expert":   Persona.TECHNICAL_EXPERT,
        "Frustrated User":    Persona.FRUSTRATED_USER,
        "Business Executive": Persona.BUSINESS_EXECUTIVE,
    }

    def __init__(self, client: genai.Client, model_name: str = "gemini-2.5-flash") -> None:
        self.client = client
        self.model_name = model_name

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def classify(
        self,
        message: str,
        conversation_history: Optional[list[dict]] = None,
    ) -> PersonaResult:
        """
        Classify the persona of the given customer message.

        Parameters
        ----------
        message : str
            The latest customer message.
        conversation_history : list[dict], optional
            Previous turns [{role: ..., content: ...}].

        Returns
        -------
        PersonaResult
            Detected persona with confidence and sentiment details.
        """
        history_str = self._format_history(conversation_history or [])

        try:
            persona, confidence, reasoning, signals = self._gemini_classify(
                message, history_str
            )
        except Exception as exc:
            logger.warning("Gemini classification failed, falling back to heuristics. %s", exc)
            persona, confidence, reasoning, signals = self._heuristic_classify(message)

        sentiment_score, sentiment_label = self._analyze_sentiment(message)

        # Boost confidence toward FrustratedUser if sentiment is very negative
        if sentiment_score < -0.5 and persona == Persona.FRUSTRATED_USER:
            confidence = min(1.0, confidence + 0.1)

        logger.info(
            "Classified persona=%s confidence=%.2f sentiment=%s",
            persona.value, confidence, sentiment_label,
        )
        return PersonaResult(
            persona=persona,
            confidence=confidence,
            reasoning=reasoning,
            sentiment_score=sentiment_score,
            sentiment_label=sentiment_label,
            key_signals=signals,
        )

    # ------------------------------------------------------------------
    # Private Helpers
    # ------------------------------------------------------------------

    def _gemini_classify(
        self, message: str, history_str: str
    ) -> tuple[Persona, float, str, list[str]]:
        """Call Gemini and parse the JSON response."""
        prompt = CLASSIFICATION_PROMPT.format(message=message, history=history_str)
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
        persona_str = data.get("persona", "Unknown")
        persona = self._PERSONA_MAP.get(persona_str, Persona.UNKNOWN)
        confidence = float(data.get("confidence", 0.7))
        reasoning = data.get("reasoning", "")
        signals = data.get("key_signals", [])
        return persona, confidence, reasoning, signals

    def _heuristic_classify(
        self, message: str
    ) -> tuple[Persona, float, str, list[str]]:
        """Keyword-based fallback when Gemini is unavailable."""
        text = message.lower()

        technical_kw = [
            "api", "endpoint", "log", "stack trace", "config", "error code",
            "authentication", "token", "oauth", "sdk", "integration", "debug",
            "exception", "latency", "throughput",
        ]
        frustrated_kw = [
            "still", "again", "broken", "unacceptable", "ridiculous", "furious",
            "angry", "fix this", "terrible", "worst", "never works", "fed up",
            "outrageous", "!",
        ]
        executive_kw = [
            "timeline", "roi", "impact", "sla", "business", "revenue",
            "resolution", "deadline", "stakeholder", "strategic", "cost",
        ]

        tech_score = sum(1 for k in technical_kw if k in text)
        frus_score = sum(1 for k in frustrated_kw if k in text)
        exec_score = sum(1 for k in executive_kw if k in text)

        scores = {
            Persona.TECHNICAL_EXPERT: tech_score,
            Persona.FRUSTRATED_USER: frus_score,
            Persona.BUSINESS_EXECUTIVE: exec_score,
        }
        best = max(scores, key=lambda p: scores[p])
        total = max(sum(scores.values()), 1)
        confidence = round(scores[best] / total, 2) if total > 0 else 0.5

        if confidence == 0:
            best = Persona.FRUSTRATED_USER
            confidence = 0.4

        signals = [k for k in (technical_kw + frustrated_kw + executive_kw) if k in text][:5]
        return best, min(confidence, 1.0), "Heuristic keyword matching (fallback).", signals

    @staticmethod
    def _format_history(history: list[dict]) -> str:
        """Format the last 3 conversation turns as a readable string."""
        relevant = history[-6:] if len(history) >= 6 else history
        lines = []
        for turn in relevant:
            role = turn.get("role", "user").capitalize()
            lines.append(f"{role}: {turn.get('content', '')[:200]}")
        return "\n".join(lines) if lines else "No prior conversation."

    @staticmethod
    def _analyze_sentiment(text: str) -> tuple[float, str]:
        """Return (polarity −1..+1, label)."""
        try:
            blob = TextBlob(text)
            score = round(blob.sentiment.polarity, 3)
            if score > 0.1:
                label = "Positive"
            elif score < -0.1:
                label = "Negative"
            else:
                label = "Neutral"
            return score, label
        except Exception:
            return 0.0, "Neutral"
