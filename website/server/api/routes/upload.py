import os
import uuid
import asyncio
from pathlib import Path
from fastapi import APIRouter, UploadFile, File, Form, HTTPException
from fastapi.responses import FileResponse
from typing import Optional
import time
from datetime import datetime

from services.video_processor import VideoProcessor
from api.models import VideoUploadResponse, AnalysisResult, ErrorResponse
import config

router = APIRouter()

# Global video processor (will be initialized in main.py)
video_processor = None


def initialize_video_processor(processor):
    """Initialize video processor from main.py"""
    global video_processor
    video_processor = processor


@router.post("/upload", response_model=VideoUploadResponse)
async def upload_video(
    file: UploadFile = File(...),
    exercise: str = Form(...)
):
    """
    Upload and process a video for exercise form analysis.
    
    Args:
        file: Video file to upload
        exercise: Exercise type for analysis
        
    Returns:
        VideoUploadResponse with analysis results and download URL
    """
    if not video_processor:
        raise HTTPException(status_code=500, detail="Video processor not initialized")
    
    # Validate file size
    if file.size and file.size > config.MAX_UPLOAD_SIZE:
        raise HTTPException(
            status_code=413, 
            detail=f"File too large. Maximum size: {config.MAX_UPLOAD_SIZE // (1024*1024)}MB"
        )
    
    # Validate exercise type
    if exercise not in config.EXERCISE_MODELS:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid exercise type. Available: {list(config.EXERCISE_MODELS.keys())}"
        )
    
    # Generate unique video ID
    video_id = str(uuid.uuid4())
    
    # Create uploads directory if it doesn't exist
    config.UPLOADS_DIR.mkdir(parents=True, exist_ok=True)
    
    # Save uploaded file
    upload_filename = f"{video_id}_{file.filename}"
    upload_path = config.UPLOADS_DIR / upload_filename
    
    try:
        # Write uploaded file
        with open(upload_path, "wb") as buffer:
            content = await file.read()
            buffer.write(content)
        
        # Process video
        start_time = time.time()
        try:
            result = await asyncio.get_event_loop().run_in_executor(
                None, video_processor.process_video, str(upload_path), exercise
            )
            processing_time = time.time() - start_time
        except Exception as e:
            # Clean up uploaded file on error
            if upload_path.exists():
                upload_path.unlink()
            raise HTTPException(
                status_code=500,
                detail=f"Video processing failed: {str(e)}"
            )
        
        if result["success"]:
            # Create analysis result
            analysis_data = result["analysis"]
            analysis = AnalysisResult(
                form=analysis_data.get("form", "unknown"),
                confidence=analysis_data.get("confidence", 0.0),
                timestamp=datetime.now(),
                prediction=analysis_data.get("prediction"),
                probabilities=analysis_data.get("probabilities"),
                error=analysis_data.get("error")
            )
            
            # Generate download URL
            output_filename = Path(result["output_path"]).name
            download_url = f"/api/upload/download/{output_filename}"
            
            # Clean up uploaded file
            os.remove(upload_path)
            
            return VideoUploadResponse(
                video_id=video_id,
                download_url=download_url,
                analysis=analysis,
                success=True,
                processing_time=processing_time
            )
        else:
            # Clean up uploaded file on failure
            if upload_path.exists():
                os.remove(upload_path)
            
            return VideoUploadResponse(
                video_id=video_id,
                download_url="",
                analysis=AnalysisResult(
                    form="unknown",
                    confidence=0.0,
                    timestamp=datetime.now(),
                    error=result.get("error", "Processing failed")
                ),
                success=False,
                error=result.get("error", "Video processing failed")
            )
            
    except Exception as e:
        # Clean up uploaded file on error
        if upload_path.exists():
            os.remove(upload_path)
        
        raise HTTPException(
            status_code=500,
            detail=f"Video processing error: {str(e)}"
        )


@router.get("/download/{filename}")
async def download_video(filename: str):
    """
    Download processed video file.
    
    Args:
        filename: Name of the processed video file
        
    Returns:
        FileResponse with the video file
    """
    # Validate filename to prevent path traversal
    if ".." in filename or "/" in filename or "\\" in filename:
        raise HTTPException(status_code=400, detail="Invalid filename")
    
    file_path = config.OUTPUTS_DIR / filename
    
    if not file_path.exists():
        raise HTTPException(status_code=404, detail="Video file not found")
    
    return FileResponse(
        path=str(file_path),
        media_type="video/mp4",
        filename=filename
    )


@router.delete("/cleanup/{filename}")
async def cleanup_video(filename: str):
    """
    Clean up processed video file.
    
    Args:
        filename: Name of the video file to delete
        
    Returns:
        Success message
    """
    # Validate filename
    if ".." in filename or "/" in filename or "\\" in filename:
        raise HTTPException(status_code=400, detail="Invalid filename")
    
    file_path = config.OUTPUTS_DIR / filename
    
    if not file_path.exists():
        raise HTTPException(status_code=404, detail="Video file not found")
    
    try:
        os.remove(file_path)
        return {"message": f"Video {filename} deleted successfully"}
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error deleting video: {str(e)}"
        )


@router.get("/status/{video_id}")
async def get_processing_status(video_id: str):
    """
    Get processing status for a video (for future async processing).
    
    Args:
        video_id: Video identifier
        
    Returns:
        Processing status information
    """
    if not video_processor:
        raise HTTPException(status_code=500, detail="Video processor not initialized")
    
    status = video_processor.get_processing_status(video_id)
    return status


@router.get("/supported-exercises")
async def get_supported_exercises():
    """
    Get list of supported exercise types.
    
    Returns:
        List of supported exercises
    """
    return {
        "exercises": list(config.EXERCISE_MODELS.keys()),
        "count": len(config.EXERCISE_MODELS)
    }


@router.get("/health")
async def health_check():
    """
    Health check for upload service.
    
    Returns:
        Health status
    """
    return {
        "status": "healthy",
        "service": "upload",
        "timestamp": datetime.now().isoformat(),
        "uploads_dir": str(config.UPLOADS_DIR),
        "outputs_dir": str(config.OUTPUTS_DIR),
        "max_upload_size": config.MAX_UPLOAD_SIZE
    }
