from pydantic import BaseModel
from typing import Optional, Dict, Any
from datetime import datetime


class AnalysisResult(BaseModel):
    """Analysis result for exercise form."""
    form: str  # "good", "bad", or "unknown"
    confidence: float
    timestamp: datetime
    prediction: Optional[int] = None
    probabilities: Optional[Dict[str, float]] = None
    error: Optional[str] = None


class VideoUploadResponse(BaseModel):
    """Response for video upload and processing."""
    video_id: str
    download_url: str
    analysis: AnalysisResult
    success: bool
    error: Optional[str] = None
    processing_time: Optional[float] = None


class WebSocketMessage(BaseModel):
    """WebSocket message structure."""
    command: Optional[str] = None  # "start_analysis", "stop_analysis"
    frame: Optional[str] = None    # Base64 encoded frame
    exercise: Optional[str] = None
    timestamp: Optional[datetime] = None


class WebSocketResponse(BaseModel):
    """WebSocket response structure."""
    type: str  # "status", "analysis", "error"
    message: Optional[str] = None
    analysis: Optional[AnalysisResult] = None
    timestamp: datetime


class HealthCheck(BaseModel):
    """Health check response."""
    status: str
    timestamp: datetime
    models_loaded: int
    total_models: int
    available_exercises: list[str]


class ErrorResponse(BaseModel):
    """Error response structure."""
    error: str
    detail: Optional[str] = None
    timestamp: datetime
