import pytest
from unittest.mock import MagicMock, patch
from app.services.reasoning import ReasoningGenerator
from app.services.recommendation import Signal, RecommendationResult

@patch('google.genai.Client')
def test_reasoning_generator_success(mock_client_class):
    mock_client = MagicMock()
    mock_client_class.return_value = mock_client
    
    # Mock response object
    mock_response = MagicMock()
    mock_response.text = "The USD/INR pair is expected to hit a peak. Hold your position."
    mock_client.models.generate_content.return_value = mock_response
    
    generator = ReasoningGenerator(api_key="fake-key")
    result = RecommendationResult(
        signal=Signal.HOLD,
        current_rate=83.00,
        predicted_peak=83.50,
        predicted_trough=82.90,
        percent_change=0.60
    )
    
    reasoning = generator.generate(result)
    assert "The USD/INR pair" in reasoning
    mock_client.models.generate_content.assert_called_once()

@patch('google.genai.Client')
def test_reasoning_generator_fallback(mock_client_class):
    # Setup mock to fail
    mock_client = MagicMock()
    mock_client_class.return_value = mock_client
    mock_client.models.generate_content.side_effect = Exception("API quota exceeded")
    
    generator = ReasoningGenerator(api_key="fake-key")
    result = RecommendationResult(
        signal=Signal.HOLD,
        current_rate=83.00,
        predicted_peak=83.50,
        predicted_trough=82.90,
        percent_change=0.60
    )
    
    reasoning = generator.generate(result)
    assert "Market forecast indicates a bullish trend" in reasoning
    assert "83.5000" in reasoning
