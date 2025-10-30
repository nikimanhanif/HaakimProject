import cv2
import os
from pathlib import Path
from typing import Tuple, Optional
import uuid


def get_video_info(video_path: str) -> Tuple[int, int, float]:
    """
    Get video dimensions and FPS.
    
    Args:
        video_path: Path to video file
        
    Returns:
        Tuple of (width, height, fps)
    """
    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened():
        raise ValueError(f"Could not open video: {video_path}")
    
    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    fps = cap.get(cv2.CAP_PROP_FPS)
    
    cap.release()
    return width, height, fps


def create_video_writer(output_path: str, width: int, height: int, fps: float) -> cv2.VideoWriter:
    """
    Create a video writer for saving processed videos.
    
    Args:
        output_path: Path for output video
        width: Video width
        height: Video height
        fps: Frames per second
        
    Returns:
        OpenCV VideoWriter object
    """
    fourcc = cv2.VideoWriter_fourcc(*'mp4v')
    return cv2.VideoWriter(output_path, fourcc, fps, (width, height))


def generate_unique_filename(extension: str = "mp4") -> str:
    """
    Generate a unique filename for temporary files.
    
    Args:
        extension: File extension (default: mp4)
        
    Returns:
        Unique filename
    """
    unique_id = str(uuid.uuid4())
    return f"{unique_id}.{extension}"


def cleanup_temp_files(file_paths: list) -> None:
    """
    Clean up temporary files.
    
    Args:
        file_paths: List of file paths to delete
    """
    for file_path in file_paths:
        try:
            if os.path.exists(file_path):
                os.remove(file_path)
        except Exception as e:
            print(f"Error deleting file {file_path}: {e}")


def ensure_directory_exists(directory: Path) -> None:
    """
    Ensure a directory exists, create if it doesn't.
    
    Args:
        directory: Path to directory
    """
    directory.mkdir(parents=True, exist_ok=True)
