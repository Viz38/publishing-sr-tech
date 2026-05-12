import os
from typing import Optional
from pydantic_settings import BaseSettings, SettingsConfigDict
from dotenv import load_dotenv

# Discovery: Find .env in the project root
_current_dir = os.path.dirname(os.path.abspath(__file__))
_root_dir = os.path.dirname(_current_dir)
_env_path = os.path.join(_root_dir, ".env")

# Debugging: This will show up in api.logs
print(f"DEBUG: Config loading from root: {_root_dir}")
print(f"DEBUG: Env file path: {_env_path}")
print(f"DEBUG: Env file exists: {os.path.exists(_env_path)}")

# Manually load the .env file into os.environ
if os.path.exists(_env_path):
    load_dotenv(_env_path, override=True)

class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=_env_path,
        env_file_encoding='utf-8',
        extra="ignore"
    )

    # API Keys & Tokens
    TYPEA_GEMINI_API_KEY: str = ""
    TYPEB_GEMINI_API_KEY: str = ""
    TYPEC_GEMINI_API_KEY: str = ""
    
    TYPEA_TRACXN_ACCESS_TOKEN: str = ""
    TYPEB_TRACXN_ACCESS_TOKEN: str = ""
    TYPEC_TRACXN_ACCESS_TOKEN: str = ""
    
    # Credential Reconstruction (JSON strings from .env)
    TYPEA_CREDS_JSON: str = ""
    TYPEB_CREDS_JSON: str = ""
    TYPEC_CREDS_JSON: str = ""
    
    # Tech Scraper API (Unified)
    TECH_SCRAPER_ACCESS_TOKEN: str = ""
    TECH_SCRAPER_TRACK_URL: str = ""
    TECH_SCRAPER_SIGN_URL: str = ""
    TECH_SCRAPER_SUBMIT_URL: str = ""
    TECH_SCRAPER_POLL_INTERVAL: float = 2.0
    TECH_SCRAPER_MAX_POLL_ATTEMPTS: int = 30
    
    # Tracxn API Endpoints
    TRACXN_DOMAIN_PROFILE_URL: str = "https://platform.tracxn.com/data/entities/2.0/domain-profile"
    TRACXN_THEME_ASSOCIATION_URL: str = "https://platform.tracxn.com/data/entities/3.0/w/theme-company-association"
    TRACXN_FUNNEL_MOVE_URL: str = "https://platform.tracxn.com/data/funnel-action/move"
    
    # Sheet IDs
    TYPEA_SHEET_ID: str = ""
    TYPEB_SHEET_ID: str = ""
    TYPEC_SHEET_ID: str = ""
    
    MASTER_SHEET_ID: str = ""
    PROMPTS_SHEET_ID: str = ""
    FEED_OWNER_SHEET_ID: str = ""
    FEED_DEF_SHEET_ID_1: str = ""
    FEED_DEF_SHEET_ID_2: str = ""
    
    # Engine Settings
    GEMINI_API_URL: str = "https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash:generateContent"
    MAX_PROMPT_SIZE: int = 40000
    BATCH_SIZE: int = 10
    REQUEST_TIMEOUT: int = 90
    MAX_RETRIES: int = 5
    RETRY_DELAY: int = 2
    
    # Service Auth
    SERVICE_AUTH_TOKEN: str = ""

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        # Manually sync from environ if Pydantic missed them (some .env systems behave differently)
        for field in self.model_fields:
            env_val = os.getenv(field)
            if env_val:
                setattr(self, field, env_val)

settings = Settings()
