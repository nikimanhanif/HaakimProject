from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
import uvicorn
from datetime import datetime

# Import services
from services.pose_detector import PoseDetector
from services.form_classifier import FormClassifier
from services.video_processor import VideoProcessor

# Import routes
from api.routes import realtime, upload
from api.models import HealthCheck

# Import config
import config


# Global service instances
pose_detector = None
form_classifier = None
video_processor = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager for startup and shutdown events."""
    global pose_detector, form_classifier, video_processor
    
    # Startup
    print("Starting PosePerfect API server...")
    
    # Create necessary directories
    config.MODELS_DIR.mkdir(parents=True, exist_ok=True)
    config.YOLO_MODELS_DIR.mkdir(parents=True, exist_ok=True)
    config.UPLOADS_DIR.mkdir(parents=True, exist_ok=True)
    config.OUTPUTS_DIR.mkdir(parents=True, exist_ok=True)
    
    # Initialize services
    print("Initializing services...")
    try:
        pose_detector = PoseDetector()
        print("✓ Pose detector initialized")
        
        form_classifier = FormClassifier()
        print("✓ Form classifier initialized")
        
        video_processor = VideoProcessor()
        print("✓ Video processor initialized")
        
        # Initialize route services
        realtime.initialize_services(pose_detector, form_classifier)
        upload.initialize_video_processor(video_processor)
        
        print("✓ All services initialized successfully")
        
    except Exception as e:
        print(f"✗ Error initializing services: {e}")
        raise
    
    yield
    
    # Shutdown
    print("Shutting down PosePerfect API server...")


# Create FastAPI application
app = FastAPI(
    title="PosePerfect API",
    description="AI-powered exercise form analysis using YOLO pose detection and XGBoost classification",
    version="1.0.0",
    lifespan=lifespan
)

# CORS middleware for Next.js frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",  # Next.js dev server
        "http://127.0.0.1:3000",
        "https://your-domain.com"  # Production domain
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(realtime.router, prefix="/api/realtime", tags=["realtime"])
app.include_router(upload.router, prefix="/api/upload", tags=["upload"])


@app.get("/", response_model=dict)
async def root():
    """Root endpoint with API information."""
    return {
        "message": "PosePerfect API",
        "version": "1.0.0",
        "description": "AI-powered exercise form analysis",
        "docs": "/docs",
        "health": "/health"
    }


@app.get("/health", response_model=HealthCheck)
async def health_check():
    """Health check endpoint."""
    global form_classifier
    
    models_loaded = 0
    available_exercises = []
    
    if form_classifier:
        available_exercises = form_classifier.get_available_exercises()
        models_loaded = len(available_exercises)
    
    return HealthCheck(
        status="healthy" if models_loaded > 0 else "degraded",
        timestamp=datetime.now(),
        models_loaded=models_loaded,
        total_models=len(config.EXERCISE_MODELS),
        available_exercises=available_exercises
    )


@app.get("/test-websocket")
async def test_websocket():
    """Test endpoint to verify WebSocket connectivity."""
    return {
        "message": "WebSocket test endpoint",
        "websocket_url": "ws://localhost:8000/api/realtime/ws/realtime/barbell_bicep_curl",
        "status": "ready"
    }


@app.get("/info")
async def get_info():
    """Get detailed API information."""
    global pose_detector, form_classifier, video_processor
    
    info = {
        "api": {
            "name": "PosePerfect API",
            "version": "1.0.0",
            "description": "AI-powered exercise form analysis"
        },
        "services": {
            "pose_detector": "initialized" if pose_detector else "not_initialized",
            "form_classifier": "initialized" if form_classifier else "not_initialized",
            "video_processor": "initialized" if video_processor else "not_initialized"
        },
        "configuration": {
            "frame_buffer_size": config.FRAME_BUFFER_SIZE,
            "max_upload_size_mb": config.MAX_UPLOAD_SIZE // (1024 * 1024),
            "python_version": config.PYTHON_VERSION
        },
        "directories": {
            "models": str(config.MODELS_DIR),
            "yolo_models": str(config.YOLO_MODELS_DIR),
            "uploads": str(config.UPLOADS_DIR),
            "outputs": str(config.OUTPUTS_DIR)
        }
    }
    
    if form_classifier:
        info["exercises"] = {
            "available": form_classifier.get_available_exercises(),
            "total": len(config.EXERCISE_MODELS)
        }
    
    return info


if __name__ == "__main__":
    # Run the server
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )
