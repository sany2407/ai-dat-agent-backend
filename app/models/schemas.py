from pydantic import BaseModel, Field
from typing import Optional, Dict, List, Any
from datetime import datetime
import uuid

class FileUploadResponse(BaseModel):
    file_id: str
    filename: str
    status: str
    message: str

class DatasetInfo(BaseModel):
    id: str
    file_id: str
    sheet_name: Optional[str]
    columns: List[str]
    row_count: int
    data_quality_score: Optional[float]
    created_at: datetime

class ChatMessage(BaseModel):
    role: str = Field(..., description="'user' or 'assistant'")
    content: str
    timestamp: Optional[datetime] = None
    metadata: Optional[Dict[str, Any]] = None

class ChatRequest(BaseModel):
    dataset_id: str
    message: str
    conversation_id: Optional[str] = None

class ChatResponse(BaseModel):
    response: str
    chart_config: Optional[Dict[str, Any]] = None
    conversation_id: str
    execution_time: float

class DataPreviewResponse(BaseModel):
    columns: List[str]
    sample_data: List[Dict[str, Any]]
    data_types: Dict[str, str]
    row_count: int
    summary_stats: Optional[Dict[str, Any]] = None