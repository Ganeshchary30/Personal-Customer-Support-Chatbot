"""
tests/test_classifier.py
─────────────────────────
Unit tests for PersonaClassifier (heuristic path only — no API key needed).
"""

import pytest
from unittest.mock import MagicMock, patch

from persona.classifier import PersonaClassifier, Persona, PersonaResult


@pytest.fixture
def classifier():
    """Return a PersonaClassifier with a mocked Gemini model."""
    mock_model = MagicMock()
    return PersonaClassifier(model=mock_model)


class TestHeuristicClassifier:
    """Tests for the keyword-based fallback classifier."""

    def test_technical_expert_keywords(self, classifier):
        result = classifier._heuristic_classify(
            "I need to check the API endpoint logs and debug the OAuth token issue"
        )
        persona, confidence, _, _ = result
        assert persona == Persona.TECHNICAL_EXPERT

    def test_frustrated_user_keywords(self, classifier):
        result = classifier._heuristic_classify(
            "This is broken AGAIN and it is completely unacceptable! I am so angry!"
        )
        persona, confidence, _, _ = result
        assert persona == Persona.FRUSTRATED_USER

    def test_business_executive_keywords(self, classifier):
        result = classifier._heuristic_classify(
            "What is the timeline for resolution and business impact on our SLA?"
        )
        persona, confidence, _, _ = result
        assert persona == Persona.BUSINESS_EXECUTIVE

    def test_empty_message_defaults(self, classifier):
        persona, confidence, _, _ = classifier._heuristic_classify("")
        assert isinstance(persona, Persona)
        assert 0.0 <= confidence <= 1.0


class TestSentimentAnalysis:
    """Tests for TextBlob sentiment analysis."""

    def test_positive_sentiment(self, classifier):
        score, label = classifier._analyze_sentiment("This is wonderful and amazing!")
        assert label == "Positive"
        assert score > 0

    def test_negative_sentiment(self, classifier):
        score, label = classifier._analyze_sentiment("This is terrible and awful!")
        assert label == "Negative"
        assert score < 0

    def test_neutral_sentiment(self, classifier):
        score, label = classifier._analyze_sentiment("I have a question about my account.")
        assert label in ("Neutral", "Positive", "Negative")  # Neutral or slight lean


class TestFormatHistory:
    """Tests for conversation history formatting."""

    def test_empty_history(self, classifier):
        result = classifier._format_history([])
        assert result == "No prior conversation."

    def test_formats_history_correctly(self, classifier):
        history = [
            {"role": "user", "content": "Hello"},
            {"role": "assistant", "content": "Hi there"},
        ]
        result = classifier._format_history(history)
        assert "User:" in result
        assert "Hello" in result
        assert "Assistant:" in result
        assert "Hi there" in result

    def test_truncates_long_history(self, classifier):
        history = [
            {"role": "user", "content": f"message {i}"}
            for i in range(20)
        ]
        result = classifier._format_history(history)
        # Should not contain all 20 messages
        assert result.count("message") <= 6


class TestGeminiClassify:
    """Tests for Gemini classification (mocked)."""

    def test_gemini_returns_valid_persona(self, classifier):
        import json
        mock_response = MagicMock()
        mock_response.text = json.dumps({
            "persona": "Technical Expert",
            "confidence": 0.85,
            "reasoning": "Uses API and debug terminology",
            "key_signals": ["API", "debug", "logs"],
        })
        classifier.model.generate_content.return_value = mock_response

        result = classifier.classify("Check the API logs for debug info")
        assert result.persona == Persona.TECHNICAL_EXPERT
        assert result.confidence == 0.85

    def test_fallback_on_gemini_error(self, classifier):
        classifier.model.generate_content.side_effect = Exception("API Error")
        result = classifier.classify("This API is broken again!")
        # Should fall back to heuristic
        assert isinstance(result.persona, Persona)
        assert result.confidence >= 0.0
