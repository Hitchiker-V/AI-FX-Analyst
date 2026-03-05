from logging.config import dictConfig
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    database_url: str = "sqlite:///./fx_analyst.db"
    tick_interval_seconds: int = 5
    forecast_context_length: int = 512
    forecast_horizon: int = 32
    hold_threshold_percent: float = 0.1
    enable_timesfm: bool = True
    timesfm_model_id: str = "google/timesfm-1.0-200m"
    gemini_api_key: str = ""
    gemini_model_id: str = "gemini-2.0-flash"
    historical_csv_path: str = "USD_INR.csv"

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

settings = Settings()
