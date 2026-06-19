"""
escalation/escalation.py
─────────────────────────
Decides whether a conversation should be escalated to a human agent.

Escalation triggers
───────────────────
1. Low retrieval confidence (top score < threshold).
2. No documents found in the knowledge base.
3. User remains dissatisfied after N turns (detected via sentiment).
4. Query involves billing, legal, or account-sensitive topics.
5. Explicit escalation keywords in the user message.
"""

from __future__ import annotations

import os
import re
from dataclasses import dataclass, field
from enum import Enum, auto
from typing import Optional

from loguru import logger

from persona.classifier import Persona, PersonaResult
from rag.retriever import RetrievalResult


# ─────────────────────────────────────────────────────────────────────────────
# Enums & Data Classes
# ─────────────────────────────────────────────────────────────────────────────

class EscalationReason(str, Enum):
    LOW_CONFIDENCE        = "Low retrieval confidence"
    NO_DOCUMENTS          = "No relevant documents found"
    USER_DISSATISFIED     = "User repeatedly dissatisfied"
    BILLING_ISSUE         = "Billing/payment related issue"
    LEGAL_ISSUE           = "Legal/compliance related issue"
    ACCOUNT_SENSITIVE     = "Account-sensitive operation"
    EXPLICIT_REQUEST      = "User explicitly requested human agent"
    NONE                  = "No escalation needed"


@dataclass
class EscalationDecision:
    should_escalate: bool
    reasons: list[EscalationReason]
    primary_reason: EscalationReason
    confidence_score: float   # retrieval confidence that triggered check
    message: str              # human-readable explanation


# ─────────────────────────────────────────────────────────────────────────────
# Keyword Sets
# ─────────────────────────────────────────────────────────────────────────────

BILLING_KEYWORDS = re.compile(
    r"\b(bill|billing|invoice|payment|charge|refund|subscription|pricing|cost|fee|"
    r"credit card|debit|transaction|overcharged|money|owe|paid|pay)\b",
    re.IGNORECASE,
)

LEGAL_KEYWORDS = re.compile(
    r"\b(legal|lawsuit|sue|court|compliance|gdpr|regulation|attorney|lawyer|"
    r"contract|breach|liability|terms of service|tos|privacy policy|audit)\b",
    re.IGNORECASE,
)

ACCOUNT_SENSITIVE_KEYWORDS = re.compile(
    r"\b(delete account|close account|data deletion|account suspended|account locked|"
    r"ban|banned|terminate|terminated|cancel subscription|data export|personal data)\b",
    re.IGNORECASE,
)

HUMAN_REQUEST_KEYWORDS = re.compile(
    r"\b(human|agent|person|representative|speak to someone|real person|"
    r"escalate|manager|supervisor|talk to someone)\b",
    re.IGNORECASE,
)


# ─────────────────────────────────────────────────────────────────────────────
# Escalation Engine
# ─────────────────────────────────────────────────────────────────────────────

class EscalationEngine:
    """
    Evaluates multiple signals to decide whether to escalate.
    All thresholds are configurable via environment variables.
    """

    def __init__(
        self,
        confidence_threshold: float = 0.4,
        max_unsatisfied_turns: int = 3,
    ) -> None:
        self.confidence_threshold = float(
            os.getenv("CONFIDENCE_THRESHOLD", confidence_threshold)
        )
        self.max_unsatisfied_turns = int(
            os.getenv("MAX_UNSATISFIED_TURNS", max_unsatisfied_turns)
        )
        logger.info(
            "EscalationEngine init — threshold=%.2f max_unsatisfied=%d",
            self.confidence_threshold, self.max_unsatisfied_turns,
        )

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def evaluate(
        self,
        query: str,
        retrieval_result: RetrievalResult,
        persona_result: PersonaResult,
        conversation_history: Optional[list[dict]] = None,
        negative_turn_count: int = 0,
    ) -> EscalationDecision:
        """
        Evaluate all escalation signals.

        Parameters
        ----------
        query               : Latest user message.
        retrieval_result    : Output of Retriever.retrieve().
        persona_result      : Output of PersonaClassifier.classify().
        conversation_history: Full conversation history.
        negative_turn_count : Count of consecutively negative user turns.

        Returns
        -------
        EscalationDecision
        """
        reasons: list[EscalationReason] = []

        # 1. No documents found
        if not retrieval_result.retrieved_docs:
            reasons.append(EscalationReason.NO_DOCUMENTS)

        # 2. Low retrieval confidence
        elif retrieval_result.top_score < self.confidence_threshold:
            reasons.append(EscalationReason.LOW_CONFIDENCE)

        # 3. Repeated dissatisfaction
        if negative_turn_count >= self.max_unsatisfied_turns:
            reasons.append(EscalationReason.USER_DISSATISFIED)

        # 4. Billing keywords
        if BILLING_KEYWORDS.search(query):
            reasons.append(EscalationReason.BILLING_ISSUE)

        # 5. Legal keywords
        if LEGAL_KEYWORDS.search(query):
            reasons.append(EscalationReason.LEGAL_ISSUE)

        # 6. Account-sensitive keywords
        if ACCOUNT_SENSITIVE_KEYWORDS.search(query):
            reasons.append(EscalationReason.ACCOUNT_SENSITIVE)

        # 7. Explicit human request
        if HUMAN_REQUEST_KEYWORDS.search(query):
            reasons.append(EscalationReason.EXPLICIT_REQUEST)

        should_escalate = len(reasons) > 0
        primary_reason  = reasons[0] if reasons else EscalationReason.NONE

        if should_escalate:
            reason_list = ", ".join(r.value for r in reasons)
            msg = f"Escalation triggered: {reason_list}."
        else:
            msg = "No escalation needed. Issue handled by knowledge base."

        logger.info("Escalation decision: %s | reasons=%s", should_escalate, reasons)

        return EscalationDecision(
            should_escalate=should_escalate,
            reasons=reasons,
            primary_reason=primary_reason,
            confidence_score=retrieval_result.top_score,
            message=msg,
        )
