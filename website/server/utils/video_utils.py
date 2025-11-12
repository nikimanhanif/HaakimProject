import cv2
import os
import subprocess
import shutil
import sys
from contextlib import contextmanager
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
    # Try different codecs in order of preference
    # 'mp4v' is widely supported but writes moov atom at end
    # 'XVID' is more reliable for finalization
    codecs = ['mp4v', 'XVID', 'MJPG']
    fourcc = None
    writer = None
    
    for codec in codecs:
        try:
            fourcc = cv2.VideoWriter_fourcc(*codec)
            writer = cv2.VideoWriter(output_path, fourcc, fps, (width, height))
            if writer.isOpened():
                return writer
            else:
                writer.release()
        except Exception:
            continue
    
    # Fallback to mp4v if all else fails
    if writer is None:
        fourcc = cv2.VideoWriter_fourcc(*'mp4v')
        writer = cv2.VideoWriter(output_path, fourcc, fps, (width, height))
    
    return writer


@contextmanager
def suppress_stderr():
    """Context manager to suppress stderr output."""
    with open(os.devnull, 'w') as devnull:
        old_stderr = sys.stderr
        sys.stderr = devnull
        try:
            yield
        finally:
            sys.stderr = old_stderr


@contextmanager
def suppress_opencv_warnings():
    """Context manager to suppress OpenCV warnings."""
    # Set OpenCV log level to suppress warnings
    try:
        # Try to set log level (available in OpenCV 4.x)
        cv2.setLogLevel(1)  # 1 = SILENT, 0 = VERBOSE
    except AttributeError:
        # Older OpenCV versions don't have setLogLevel
        pass
    
    # Also suppress stderr
    with suppress_stderr():
        try:
            yield
        finally:
            # Restore log level
            try:
                cv2.setLogLevel(0)  # Restore to default
            except AttributeError:
                pass


def ensure_video_finalized(video_path: str, max_wait: float = 2.0, silent: bool = True) -> bool:
    """
    Ensure a video file is properly finalized and readable.
    
    Args:
        video_path: Path to video file
        max_wait: Maximum time to wait in seconds
        silent: If True, suppress OpenCV error messages
        
    Returns:
        True if video is readable, False otherwise
    """
    import time
    
    if not os.path.exists(video_path):
        return False
    
    # Wait a bit first to let the file system catch up
    time.sleep(0.5)
    
    # Check if file has content
    if os.path.getsize(video_path) == 0:
        return False
    
    # Try a few times with increasing delays, but don't spam attempts
    attempts = 0
    max_attempts = 3
    start_time = time.time()
    
    while attempts < max_attempts and (time.time() - start_time) < max_wait:
        # Try to open and read the video
        # Suppress OpenCV errors if silent mode is enabled
        if silent:
            with suppress_opencv_warnings():
                cap = cv2.VideoCapture(video_path)
                if cap.isOpened():
                    ret, _ = cap.read()
                    cap.release()
                    if ret:
                        return True
        else:
            cap = cv2.VideoCapture(video_path)
            if cap.isOpened():
                ret, _ = cap.read()
                cap.release()
                if ret:
                    return True
        
        attempts += 1
        # Wait longer between attempts
        time.sleep(0.5)
    
    return False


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


def finalize_mp4_video(video_path: str) -> bool:
    """
    Finalize an MP4 video file to ensure it's properly readable.
    Uses ffmpeg if available to move moov atom to beginning, otherwise
    just ensures file is flushed and waits for it to be readable.
    
    Args:
        video_path: Path to video file to finalize
        
    Returns:
        True if video is finalized and readable, False otherwise
    """
    import time
    
    if not os.path.exists(video_path):
        return False
    
    # Check if ffmpeg is available
    ffmpeg_available = shutil.which("ffmpeg") is not None
    
    if ffmpeg_available:
        try:
            # Wait a moment to ensure the file is fully written and closed
            time.sleep(0.5)
            
            # Verify input file exists and has content
            if not os.path.exists(video_path) or os.path.getsize(video_path) == 0:
                print(f"Input video file not ready for ffmpeg processing, using fallback method")
                return False
            
            # Use ffmpeg to properly finalize the MP4 by moving moov atom to beginning
            # This makes the file immediately readable
            temp_path = video_path + ".tmp"
            
            # Get full path to ffmpeg if available
            ffmpeg_path = shutil.which("ffmpeg") or "ffmpeg"
            
            # Use ffmpeg to copy and optimize the video
            # -c copy: copy streams without re-encoding (fast)
            # -movflags +faststart: move moov atom to beginning
            # -loglevel error: only show errors (reduces output)
            # -f mp4: force MP4 format
            # -avoid_negative_ts make_zero: handle timestamp issues
            cmd = [
                ffmpeg_path,
                "-loglevel", "error",
                "-i", video_path,
                "-c", "copy",
                "-movflags", "+faststart",
                "-f", "mp4",
                "-avoid_negative_ts", "make_zero",
                "-y",  # Overwrite output file
                temp_path
            ]
            
            # Run ffmpeg and capture stderr for debugging
            result = subprocess.run(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                timeout=30
            )
            
            if result.returncode == 0 and os.path.exists(temp_path):
                # Check if temp file has content
                temp_size = os.path.getsize(temp_path)
                if temp_size > 0:
                    # Replace original with finalized version
                    os.replace(temp_path, video_path)
                    print(f"Video finalized using ffmpeg: {video_path}")
                    # ffmpeg with +faststart makes the file immediately readable, no need to verify
                    return True
                else:
                    print(f"ffmpeg created empty file, using fallback method")
                    if os.path.exists(temp_path):
                        os.remove(temp_path)
            else:
                # Log the full error for debugging
                error_msg = result.stderr.decode('utf-8', errors='ignore') if result.stderr else "Unknown error"
                stdout_msg = result.stdout.decode('utf-8', errors='ignore') if result.stdout else ""
                
                # Try fallback: re-encode instead of copy (slower but more compatible)
                if result.returncode != 0:
                    print(f"ffmpeg copy failed (return code: {result.returncode}), trying re-encode...")
                    try:
                        # Try re-encoding with libx264 (more compatible)
                        reencode_cmd = [
                            ffmpeg_path,
                            "-loglevel", "error",
                            "-i", video_path,
                            "-c:v", "libx264",
                            "-preset", "fast",
                            "-crf", "23",
                            "-c:a", "aac",
                            "-movflags", "+faststart",
                            "-f", "mp4",
                            "-y",
                            temp_path
                        ]
                        reencode_result = subprocess.run(
                            reencode_cmd,
                            stdout=subprocess.PIPE,
                            stderr=subprocess.PIPE,
                            timeout=60  # Re-encoding takes longer
                        )
                        
                        if reencode_result.returncode == 0 and os.path.exists(temp_path) and os.path.getsize(temp_path) > 0:
                            os.replace(temp_path, video_path)
                            print(f"Video finalized using ffmpeg (re-encoded): {video_path}")
                            return True
                        else:
                            print(f"ffmpeg re-encode also failed, using fallback method")
                            if os.path.exists(temp_path):
                                os.remove(temp_path)
                    except Exception as e:
                        print(f"ffmpeg re-encode error: {e}, using fallback method")
                        if os.path.exists(temp_path):
                            os.remove(temp_path)
                
                # Log original error
                print(f"ffmpeg finalization failed (return code: {result.returncode}), using fallback method")
                if error_msg:
                    # Print full error message (not truncated)
                    print(f"ffmpeg stderr: {error_msg}")
                if stdout_msg:
                    print(f"ffmpeg stdout: {stdout_msg}")
                # Clean up temp file if it exists
                if os.path.exists(temp_path):
                    os.remove(temp_path)
        except subprocess.TimeoutExpired:
            print(f"ffmpeg timed out after 30 seconds, using fallback method")
            if 'temp_path' in locals() and os.path.exists(temp_path):
                os.remove(temp_path)
        except FileNotFoundError:
            print(f"ffmpeg not found in PATH, using fallback method")
        except Exception as e:
            print(f"ffmpeg error: {e}, using fallback method")
            import traceback
            traceback.print_exc()
            if 'temp_path' in locals() and os.path.exists(temp_path):
                os.remove(temp_path)
    
    # Fallback: ensure file is flushed and wait for it to be readable
    # Force file system sync
    try:
        # Open file in append mode and flush to ensure writes are on disk
        with open(video_path, "ab") as f:
            f.flush()
            os.fsync(f.fileno())
    except Exception:
        pass
    
    # Wait a bit for the file system to catch up before trying to read
    time.sleep(1.0)
    
    # Verify the video is readable (suppress errors during check)
    # Only check once after waiting, don't loop multiple times
    return ensure_video_finalized(video_path, max_wait=1.0, silent=True)
