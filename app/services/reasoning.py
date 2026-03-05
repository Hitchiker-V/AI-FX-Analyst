import logging
from google import genai
from typing import Optional
from app.services.recommendation import RecommendationResult, Signal

logger = logging.getLogger(__name__)

class ReasoningGenerator:
    def __init__(self, api_key: Optional[str] = None, model_id: str = "gemini-2.0-flash"):
        self.api_key = api_key
        self.model_id = model_id
        self.client = None

        if self.api_key:
            try:
                self.client = genai.Client(api_key=self.api_key)
                logger.info(f"Gemini client ({self.model_id}) initialized.")
            except Exception as e:
                logger.error(f"Failed to initialize Gemini client: {e}")

    def generate(self, data: RecommendationResult) -> str:
        """
        Uses Gemini LLM to generate a human-readable 2-sentence explanation of the signal.
        """
        if not self.client:
            return self._fallback_explanation(data)

        prompt = (
            f"You are an expert FX analyst. Based on our AI forecast for USD/INR:\n"
            f"- Current Rate: {data.current_rate}\n"
            f"- Forecasted Peak: {data.predicted_peak}\n"
            f"- Forecasted Trough: {data.predicted_trough}\n"
            f"- Recommendation: {data.signal}\n\n"
            f"Please generate a concise 2-sentence market insight explaining this recommendation "
            f"to a non-technical user. Professional yet encouraging tone."
        )

        try:
            response = self.client.models.generate_content(
                model=self.model_id,
                contents=prompt
            )
            return response.text.strip()
        except Exception as e:
            logger.error(f"Gemini generation error: {e}")
            return self._fallback_explanation(data)

    def _fallback_explanation(self, data: RecommendationResult) -> str:
        """
        Fallback logic if Gemini API is unavailable.
        """
        if data.signal == Signal.HOLD:
            return (
                f"Market forecast indicates a bullish trend reaching a peak of {data.predicted_peak:.4f}. "
                f"We recommend holding your USD position to capitalize on this upside."
            )
        else:
            return (
                f"Forecast suggests limited upside or a potential downward move. "
                f"Converting now at {data.current_rate:.4f} protects your existing value."
            )
