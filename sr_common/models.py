from pydantic import BaseModel, Field
from typing import Optional, Dict, Any, List

class RunRequest(BaseModel):
    start_row: int = 10
    mode: str = "full"
    sheet_id: Optional[str] = None
    apply_formatting: bool = True

class ProgressState(BaseModel):
    current: int = 0
    total: int = 0
    success: int = 0
    fail: int = 0

class LLMResult(BaseModel):
    text: str
    prompt_tokens: int = 0
    candidate_tokens: int = 0
    success: bool = True

class ScrapeResult(BaseModel):
    status: str = "IDLE"
    url: str
    job_id: Optional[str] = None
    s3_url: Optional[str] = None
    markdown: str = ""
    is_index: bool = False
    is_parked: bool = False
    http_status: int = 0
    error: Optional[str] = None

class APIResponse(BaseModel):
    status: str
    message: Optional[str] = None
    data: Optional[Dict[str, Any]] = None
