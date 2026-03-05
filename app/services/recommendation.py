from enum import Enum
from dataclasses import dataclass
import numpy as np

class Signal(str, Enum):
    HOLD = "HOLD"
    CONVERT_NOW = "CONVERT_NOW"

@dataclass
class RecommendationResult:
    signal: Signal
    current_rate: float
    predicted_peak: float
    predicted_trough: float
    percent_change: float

class RecommendationEngine:
    def __init__(self, threshold: float = 0.001):
        """
        threshold: minimum expected gain to justify HOLDing (e.g., 0.001 = 0.1%).
        """
        self.threshold = threshold

    def analyze(self, current_rate: float, forecast: np.ndarray) -> RecommendationResult:
        """
        Translates a numerical forecast into a HOLD or CONVERT signal.
        Logic: If predicted peak > current_rate * (1 + threshold), HOLD.
        Otherwise, CONVERT_NOW.
        """
        predicted_peak = float(np.max(forecast))
        predicted_trough = float(np.min(forecast))
        
        # Calculate max potential gain relative to current
        max_gain = (predicted_peak - current_rate) / current_rate
        
        if max_gain >= self.threshold:
            signal = Signal.HOLD
        else:
            signal = Signal.CONVERT_NOW
            
        return RecommendationResult(
            signal=signal,
            current_rate=current_rate,
            predicted_peak=predicted_peak,
            predicted_trough=predicted_trough,
            percent_change=max_gain * 100
        )
