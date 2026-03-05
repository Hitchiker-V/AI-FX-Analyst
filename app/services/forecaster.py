import logging
import numpy as np
import timesfm
from typing import List, Optional
from app.config import settings

logger = logging.getLogger(__name__)

class Forecaster:
    def __init__(
        self, 
        model_id: Optional[str] = None, 
        enable_ai: bool = True,
        context_len: int = 512,
        horizon_len: int = 32
    ):
        self.model_id = model_id or "google/timesfm-1.0-200m-pytorch"
        self.enable_ai = enable_ai
        self.context_len = context_len
        self.horizon_len = horizon_len
        self.model = None

        if self.enable_ai:
            self._load_model()
        else:
            logger.info("Forecaster initialized in MOCK mode (AI disabled).")

    def _load_model(self):
        try:
            logger.info(f"Loading TimesFM model: {self.model_id}...")
            self.model = timesfm.TimesFm(
                hparams=timesfm.TimesFmHparams(
                    backend="cpu", # Default to CPU for now
                    per_core_batch_size=32,
                    horizon_len=self.horizon_len,
                    context_len=self.context_len,
                ),
                checkpoint=timesfm.TimesFmCheckpoint(
                    huggingface_repo_id=self.model_id
                ),
            )
            logger.info("TimesFM model loaded successfully.")
        except Exception as e:
            logger.error(f"Failed to load TimesFM model: {e}")
            self.enable_ai = False
            logger.warning("Falling back to MOCK mode due to load failure.")

    def forecast(self, rates: np.ndarray) -> np.ndarray:
        """
        Generates a forecast for the given rates.
        Input: numpy array of historical rates.
        Output: numpy array of predicted rates.
        """
        if len(rates) < 32: # Min context for reasonable results
            raise ValueError("Insufficient data for forecasting. Minimum 32 ticks required.")

        if not self.enable_ai:
            return self._mock_forecast(rates)

        try:
            # TimesFM expects a list of arrays for batch processing
            # For univariate, we wrap it
            inputs = [rates]
            freq = [0] # 0 = high frequency / daily
            
            point_forecast, _ = self.model.forecast(inputs, freq=freq)
            
            # point_forecast is [batch, horizon]
            return point_forecast[0]
        except Exception as e:
            logger.error(f"Forecasting error: {e}")
            return self._mock_forecast(rates)

    def _mock_forecast(self, rates: np.ndarray) -> np.ndarray:
        """
        Deterministic mock forecast (linear trend based on last 10 ticks).
        """
        last_val = rates[-1]
        if len(rates) >= 2:
            trend = (rates[-1] - rates[-2]) * 0.5
        else:
            trend = 0.001
            
        forecast = np.array([last_val + (trend * i) for i in range(1, self.horizon_len + 1)])
        return forecast
