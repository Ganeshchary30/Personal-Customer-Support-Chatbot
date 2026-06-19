"""
response/generator.py
─────────────────────
Generates persona-adaptive responses using Google Gemini.

Each persona has a dedicated prompt template:
- TechnicalExpert   → detailed, root-cause, step-by-step.
- FrustratedUser    → empathetic, simple, action-oriented.
- BusinessExecutive → concise, outcome-focused, minimal jargon.

Responses are strictly grounded in the retrieved context (no hallucination).
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Optional

import google.genai as genai
from loguru import logger

from persona.classifier import Persona
from rag.retriever import RetrievalResult


# ─────────────────────────────────────────────────────────────────────────────
# Prompt Templates
# ─────────────────────────────────────────────────────────────────────────────

_BASE_INSTRUCTIONS = """
You are an intelligent customer support assistant.
Your ONLY source of truth is the CONTEXT PROVIDED below — do NOT invent information that is not present.
If the context does not contain sufficient information to fully answer the question, say so clearly and suggest escalation.
"""

TEMPLATES: dict[Persona, str] = {

    Persona.TECHNICAL_EXPERT: _BASE_INSTRUCTIONS + """
PERSONA: Technical Expert
──────────────────────────
The user is technically proficient. Respond with:
- Detailed technical explanation
- Root cause analysis where applicable
- Precise terminology (API, endpoint, authentication token, config, etc.)
- Numbered step-by-step troubleshooting instructions
- Error code references or log analysis hints if mentioned

Tone: Professional, precise, information-dense.
DO NOT over-simplify.

CONTEXT:
{context}

CONVERSATION HISTORY:
{history}

USER QUESTION:
{query}

RESPONSE (Technical Expert):
""",

    Persona.FRUSTRATED_USER: _BASE_INSTRUCTIONS + """
PERSONA: Frustrated User
─────────────────────────
The user is frustrated or upset. Respond with:
- Genuine empathy and acknowledgment of their frustration in the FIRST sentence
- Simple, jargon-free language
- Clear, numbered action steps they can follow immediately
- Reassurance that the issue will be resolved
- A closing statement with next-steps or ETA

Tone: Warm, empathetic, calm, action-oriented.
DO NOT use technical jargon without explanation.

CONTEXT:
{context}

CONVERSATION HISTORY:
{history}

USER QUESTION:
{query}

RESPONSE (Frustrated User):
""",

    Persona.BUSINESS_EXECUTIVE: _BASE_INSTRUCTIONS + """
PERSONA: Business Executive
────────────────────────────
The user is a business decision-maker. Respond with:
- A concise, high-level answer (max 3–4 short paragraphs)
- Focus on business impact, timelines, and resolution outcome
- Avoid deep technical details; summarise technically where needed
- Include expected resolution timeframe or next steps
- Quantify impact where possible (e.g. "typically resolved within 2 hours")

Tone: Professional, concise, outcome-focused.
DO NOT over-explain technical details.

CONTEXT:
{context}

CONVERSATION HISTORY:
{history}

USER QUESTION:
{query}

RESPONSE (Business Executive):
""",

    Persona.UNKNOWN: _BASE_INSTRUCTIONS + """
CONTEXT:
{context}

CONVERSATION HISTORY:
{history}

USER QUESTION:
{query}

RESPONSE:
""",
}


# ─────────────────────────────────────────────────────────────────────────────
# Data Class
# ─────────────────────────────────────────────────────────────────────────────

@dataclass
class GenerationResult:
    response_text: str
    persona: Persona
    sources_used: list[str]
    context_used: str
    prompt_used: str


# ─────────────────────────────────────────────────────────────────────────────
# Generator
# ─────────────────────────────────────────────────────────────────────────────

class ResponseGenerator:
    """
    Generates persona-adaptive responses from retrieved context using Gemini.
    """

    def __init__(self, client: genai.Client, model_name: str = "gemini-2.5-flash") -> None:
        self.client = client
        self.model_name = model_name

    def generate(
        self,
        query: str,
        persona: Persona,
        retrieval_result: RetrievalResult,
        conversation_history: Optional[list[dict]] = None,
        retriever=None,
    ) -> GenerationResult:
        """
        Generate a response grounded in the retrieval context.

        Parameters
        ----------
        query               : User's current question.
        persona             : Detected persona.
        retrieval_result    : Output of Retriever.retrieve().
        conversation_history: Prior conversation turns.
        retriever           : Retriever instance (for context formatting).

        Returns
        -------
        GenerationResult
        """
        # Format context
        if retriever is not None:
            context = retriever.build_context(retrieval_result)
        else:
            context = self._fallback_context(retrieval_result)

        history_str = self._format_history(conversation_history or [])

        # Select template
        template = TEMPLATES.get(persona, TEMPLATES[Persona.UNKNOWN])
        prompt = template.format(
            context=context,
            history=history_str,
            query=query,
        )

        # Call Gemini
        try:
            response = self.client.models.generate_content(
                model=self.model_name,
                contents=prompt,
            )
            text = response.text.strip()
        except Exception as exc:
            logger.error("Gemini generation failed: %s", exc)
            text = (
                "I'm sorry, I encountered an error while generating a response. "
                "Please try again or contact support directly."
            )

        logger.info("Generated %d-character response for persona=%s.", len(text), persona.value)

        return GenerationResult(
            response_text=text,
            persona=persona,
            sources_used=retrieval_result.sources,
            context_used=context,
            prompt_used=prompt,
        )

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _format_history(history: list[dict], max_turns: int = 6) -> str:
        turns = history[-(max_turns * 2):]
        lines: list[str] = []
        for turn in turns:
            role = "Customer" if turn.get("role") == "user" else "Assistant"
            lines.append(f"{role}: {turn.get('content', '')[:300]}")
        return "\n".join(lines) if lines else "No prior conversation."

    @staticmethod
    def _fallback_context(result: RetrievalResult) -> str:
        if not result.retrieved_docs:
            return "No relevant information found in the knowledge base."
        parts = []
        for doc, score in zip(result.retrieved_docs, result.scores):
            src = doc.metadata.get("source_document", "Unknown")
            parts.append(f"[{src} | Score: {score:.3f}]\n{doc.page_content}")
        return "\n\n---\n\n".join(parts)
