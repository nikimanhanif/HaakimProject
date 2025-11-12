import cv2
import numpy as np
from pathlib import Path
from typing import Dict, List, Optional, Tuple
import config
from services.pose_detector import PoseDetector
from services.form_classifier import FormClassifier
from utils.video_utils import get_video_info, create_video_writer, generate_unique_filename, ensure_video_finalized, finalize_mp4_video
import os
import time


class VideoProcessor:
    """
    Video processing service for exercise form analysis and annotation.
    """
    
    def __init__(self):
        self.pose_detector = PoseDetector()
        self.form_classifier = FormClassifier()
    
    def process_video(self, video_path: str, exercise: str, frame_skip: int = 1) -> Dict[str, any]:
        """
        Process a video file for exercise form analysis.
        
        Args:
            video_path: Path to input video
            exercise: Exercise type for classification
            frame_skip: Process every Nth frame (1 = all frames)
            
        Returns:
            Dictionary with processing results and output video path
        """
        try:
            # Get video information
            width, height, fps = get_video_info(video_path)
            
            # Generate output paths
            output_filename = generate_unique_filename("mp4")
            output_path = config.OUTPUTS_DIR / output_filename
            
            # Ensure output directory exists
            config.OUTPUTS_DIR.mkdir(parents=True, exist_ok=True)
            
            # Process video
            result = self._process_video_with_annotation(
                video_path, output_path, exercise, width, height, fps, frame_skip
            )
            
            return result
            
        except Exception as e:
            return {
                "success": False,
                "error": f"Video processing failed: {str(e)}",
                "output_path": None,
                "analysis": None
            }
    
    def _process_video_with_annotation(self, input_path: str, output_path: Path, 
                                    exercise: str, width: int, height: int, 
                                    fps: float, frame_skip: int) -> Dict[str, any]:
        """
        Process video with pose detection and form annotation.
        Uses a two-pass approach: first pass collects keypoints for classification,
        second pass writes frames with annotations.
        """
        all_keypoints = []
        frame_num = 0
        annotated_frames = 0
        
        # First pass: collect keypoints for classification
        print("First pass: Collecting keypoints for form classification...")
        cap = cv2.VideoCapture(input_path)
        if not cap.isOpened():
            raise ValueError(f"Could not open video: {input_path}")
        
        try:
            while cap.isOpened():
                ret, frame = cap.read()
                if not ret:
                    break
                
                # Process frame based on skip rate
                if frame_num % frame_skip == 0:
                    # Detect pose
                    annotated_frame, keypoints = self.pose_detector.detect_pose(frame)
                    
                    if keypoints:
                        # Add frame number to keypoints
                        for kp in keypoints:
                            kp['frame'] = frame_num
                            all_keypoints.append(kp)
                        annotated_frames += 1
                
                frame_num += 1
        finally:
            cap.release()
        
        # Classify form based on all keypoints
        if all_keypoints:
            analysis = self.form_classifier.classify_form(exercise, all_keypoints)
        else:
            analysis = {
                "form": "unknown",
                "confidence": 0.0,
                "error": "No keypoints detected in video"
            }
        
        # Second pass: Write frames with pose detection and final annotation
        print("Second pass: Writing annotated video...")
        cap = cv2.VideoCapture(input_path)
        if not cap.isOpened():
            raise ValueError(f"Could not open video for second pass: {input_path}")
        
        # Create video writer
        out = create_video_writer(str(output_path), width, height, fps)
        if not out.isOpened():
            cap.release()
            raise ValueError(f"Could not create output video: {output_path}")
        
        try:
            frame_idx = 0
            while cap.isOpened():
                ret, frame = cap.read()
                if not ret:
                    break
                
                # Process frame based on skip rate
                if frame_idx % frame_skip == 0:
                    # Detect pose again for annotation
                    annotated_frame, keypoints = self.pose_detector.detect_pose(frame)
                    
                    # Add final form annotation overlay if we have analysis
                    if analysis and not analysis.get("error"):
                        annotated_frame = self._draw_form_overlay(annotated_frame, analysis)
                    
                    out.write(annotated_frame)
                else:
                    # Write unprocessed frames to maintain frame rate
                    out.write(frame)
                
                frame_idx += 1
        finally:
            cap.release()
            out.release()
        
        # Ensure video file is properly finalized
        time.sleep(0.5)  # Give OS time to flush
        finalize_mp4_video(str(output_path))
        
        return {
            "success": True,
            "output_path": str(output_path),
            "analysis": analysis,
            "frames_processed": frame_num,
            "frames_annotated": annotated_frames,
            "total_keypoints": len(all_keypoints)
        }
    
    def _add_final_annotation(self, video_path: str, analysis: Dict, width: int, height: int, fps: float):
        """
        Add final form classification overlay to video.
        NOTE: This method is deprecated - annotations are now added during initial write.
        Kept for backward compatibility but should not be called.
        """
        # This method is no longer used as annotations are added during initial write
        # Keeping for backward compatibility
        pass
    
    def _draw_form_overlay(self, frame: np.ndarray, analysis: Dict) -> np.ndarray:
        """
        Draw form classification overlay on frame.
        """
        annotated_frame = frame.copy()
        
        if analysis.get("error"):
            # Draw error message
            text = f"Error: {analysis['error']}"
            color = (0, 0, 255)  # Red
        else:
            # Draw form classification
            form = analysis.get("form", "unknown")
            confidence = analysis.get("confidence", 0.0)
            
            if form == "good":
                text = f"Form: GOOD ({confidence:.2f})"
                color = (0, 255, 0)  # Green
            elif form == "bad":
                text = f"Form: BAD ({confidence:.2f})"
                color = (0, 0, 255)  # Red
            else:
                text = f"Form: {form.upper()} ({confidence:.2f})"
                color = (255, 255, 0)  # Yellow
        
        # Draw text with background
        font = cv2.FONT_HERSHEY_SIMPLEX
        font_scale = 1.0
        thickness = 2
        
        # Get text size for background
        (text_width, text_height), baseline = cv2.getTextSize(text, font, font_scale, thickness)
        
        # Draw background rectangle
        cv2.rectangle(annotated_frame, 
                     (10, 10), 
                     (10 + text_width, 10 + text_height + baseline),
                     (0, 0, 0), -1)
        
        # Draw text
        cv2.putText(annotated_frame, text, (10, 10 + text_height), 
                   font, font_scale, color, thickness)
        
        return annotated_frame
    
    def get_processing_status(self, video_id: str) -> Dict[str, any]:
        """
        Get processing status for a video (for async processing).
        
        Args:
            video_id: Unique video identifier
            
        Returns:
            Processing status information
        """
        # This could be implemented for async processing
        # For now, return basic status
        return {
            "video_id": video_id,
            "status": "completed",  # or "processing", "failed"
            "progress": 100
        }
    
    def cleanup_processed_video(self, video_path: str) -> bool:
        """
        Clean up processed video file.
        
        Args:
            video_path: Path to video file to delete
            
        Returns:
            True if deleted successfully, False otherwise
        """
        try:
            if os.path.exists(video_path):
                os.remove(video_path)
                return True
            return False
        except Exception as e:
            print(f"Error cleaning up video {video_path}: {e}")
            return False
