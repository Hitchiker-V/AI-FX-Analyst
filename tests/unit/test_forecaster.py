import pytest
import numpy as np
from unittest.mock import MagicMock, patch
from app.services.forecaster import Forecaster

def test_forecaster_initialization():
    with patch('timesfm.TimesFm') as mock_timesfm:
        forecaster = Forecaster(model_id="google/timesfm-1.0-200m-pytorch", enable_ai=True)
        assert forecaster.model_id == "google/timesfm-1.0-200m-pytorch"
        mock_timesfm.assert_called_once()

def test_forecaster_mock_mode():
    # When enable_ai is False, it shouldn't load the model
    with patch('timesfm.TimesFm') as mock_timesfm:
        forecaster = Forecaster(enable_ai=False)
        assert forecaster.enable_ai is False
        mock_timesfm.assert_not_called()

def test_forecast_output_shape():
    forecaster = Forecaster(enable_ai=False) # Use mock mode
    input_rates = np.random.rand(512)
    forecast = forecaster.forecast(input_rates)
    
    assert len(forecast) == 32 # Default horizon
    assert isinstance(forecast, np.ndarray)

def test_forecast_insufficient_data():
    forecaster = Forecaster(enable_ai=False)
    input_rates = np.random.rand(10) # Less than context/min
    
    with pytest.raises(ValueError, match="Insufficient data for forecasting"):
        forecaster.forecast(input_rates)

@patch('timesfm.TimesFm')
def test_real_forecast_call(mock_tfm_class):
    # Setup mock instance
    mock_instance = MagicMock()
    mock_tfm_class.return_value = mock_instance
    
    # Mock return value of tfm.forecast(inputs, freq)
    # Returns (point_forecast, experimental_quantile_forecast)
    mock_point_forecast = np.random.rand(1, 32)
    mock_instance.forecast.return_value = (mock_point_forecast, None)
    
    forecaster = Forecaster(enable_ai=True)
    input_rates = np.random.rand(512)
    
    result = forecaster.forecast(input_rates)
    
    assert len(result) == 32
    mock_instance.forecast.assert_called_once()
