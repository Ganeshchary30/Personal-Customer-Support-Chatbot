"""
tests/test_escalation.py
─────────────────────────
Unit tests for EscalationEngine.
"""

import pytest
from unittest.mock import MagicMock

from escalation.escalation import EscalationEngine, EscalationReason
from persona.classifier import Persona, PersonaResult
from rag.retriever import RetrievalResult


def make_retrieval(top_score: float = 0.7, num_docs: int = 2) -> RetrievalResult:
    """Helper to create a mock RetrievalResult."""
    docs = [MagicMock() for _ in range(num_docs)]
    return RetrievalResult(
        query="test query",
        retrieved_docs=docs,
        scores=[top_score] * num_docs,
        sources=["doc1.md", "doc2.txt"][:num_docs],
        top_score=top_score,
        avg_score=top_score,
        is_confident=top_score >= 0.4,
        confidence_threshold=0.4,
    )


def make_persona_result(sentiment="Neutral") -> PersonaResult:
    return PersonaResult(
        persona=Persona.FRUSTRATED_USER,
        confidence=0.8,
        reasoning="test",
        sentiment_score=-0.5 if sentiment == "Negative" else 0.5,
        sentiment_label=sentiment,
        key_signals=[],
    )


@pytest.fixture
def engine():
    return EscalationEngine(confidence_threshold=0.4, max_unsatisfied_turns=3)


class TestEscalationEngine:

    def test_no_escalation_high_confidence(self, engine):
        result = engine.evaluate(
            query="How do I reset my password?",
            retrieval_result=make_retrieval(top_score=0.8),
            persona_result=make_persona_result(),
        )
        assert not result.should_escalate
        assert result.primary_reason == EscalationReason.NONE

    def test_escalates_on_low_confidence(self, engine):
        result = engine.evaluate(
            query="Something obscure",
            retrieval_result=make_retrieval(top_score=0.2),
            persona_result=make_persona_result(),
        )
        assert result.should_escalate
        assert EscalationReason.LOW_CONFIDENCE in result.reasons

    def test_escalates_on_no_documents(self, engine):
        empty = RetrievalResult(
            query="test", retrieved_docs=[], scores=[], sources=[],
            top_score=0.0, avg_score=0.0, is_confident=False, confidence_threshold=0.4,
        )
        result = engine.evaluate(
            query="What is this?",
            retrieval_result=empty,
            persona_result=make_persona_result(),
        )
        assert result.should_escalate
        assert EscalationReason.NO_DOCUMENTS in result.reasons

    def test_escalates_on_billing_keywords(self, engine):
        result = engine.evaluate(
            query="I need a refund for my invoice",
            retrieval_result=make_retrieval(top_score=0.8),
            persona_result=make_persona_result(),
        )
        assert result.should_escalate
        assert EscalationReason.BILLING_ISSUE in result.reasons

    def test_escalates_on_legal_keywords(self, engine):
        result = engine.evaluate(
            query="This is a GDPR compliance issue and we may need legal action",
            retrieval_result=make_retrieval(top_score=0.8),
            persona_result=make_persona_result(),
        )
        assert result.should_escalate
        assert EscalationReason.LEGAL_ISSUE in result.reasons

    def test_escalates_on_explicit_human_request(self, engine):
        result = engine.evaluate(
            query="I want to speak to a human agent please",
            retrieval_result=make_retrieval(top_score=0.8),
            persona_result=make_persona_result(),
        )
        assert result.should_escalate
        assert EscalationReason.EXPLICIT_REQUEST in result.reasons

    def test_escalates_on_repeated_dissatisfaction(self, engine):
        result = engine.evaluate(
            query="Still not working",
            retrieval_result=make_retrieval(top_score=0.8),
            persona_result=make_persona_result(sentiment="Negative"),
            negative_turn_count=4,  # > max_unsatisfied_turns=3
        )
        assert result.should_escalate
        assert EscalationReason.USER_DISSATISFIED in result.reasons

    def test_multiple_reasons(self, engine):
        result = engine.evaluate(
            query="I need a refund and I want a human agent now!",
            retrieval_result=make_retrieval(top_score=0.2),
            persona_result=make_persona_result(sentiment="Negative"),
        )
        assert result.should_escalate
        assert len(result.reasons) >= 2
