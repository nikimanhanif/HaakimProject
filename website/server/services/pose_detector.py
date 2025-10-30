import cv2
import numpy as np
from ultralytics import YOLO
from typing import List, Dict, Any, Optional, Tuple
import config
import os


class PoseDetector:
    """
    YOLO-based pose detection service for extracting human keypoints.
    """
    
    def __init__(self):
        self.model = None
        self._load_model()
    
    def _load_model(self):
        """Load YOLO pose model, download if not present."""
        try:
            # Ensure YOLO models directory exists
            config.YOLO_MODELS_DIR.mkdir(parents=True, exist_ok=True)
            
            # Load YOLO model (will auto-download if not present)
            self.model = YOLO("yolov8n-pose.pt")
            print("YOLO pose model loaded successfully")
            
        except Exception as e:
            print(f"Error loading YOLO model: {e}")
            raise
    
    def detect_pose(self, frame: np.ndarray) -> Tuple[Optional[np.ndarray], Optional[List[Dict[str, Any]]]]:
        """
        Detect human pose in a single frame.
        
        Args:
            frame: Input image frame (BGR format)
            
        Returns:
            Tuple of (annotated_frame, keypoints) or (None, None) if no person detected
        """
        if self.model is None:
            return None, None
        
        try:
            # Run YOLO pose detection
            results = self.model(frame, verbose=False)
            
            if not results or len(results) == 0:
                return None, None
            
            # Get keypoints from first detected person
            keypoints = results[0].keypoints
            if keypoints is None or len(keypoints.xy) == 0:
                return None, None
            
            # Extract keypoints data
            keypoints_data = []
            xy_coords = keypoints.xy[0]  # First person's keypoints
            conf_scores = keypoints.conf[0] if keypoints.conf is not None else None
            
            for i, (x, y) in enumerate(xy_coords):
                confidence = float(conf_scores[i]) if conf_scores is not None else 1.0
                keypoints_data.append({
                    'keypoint_id': i,
                    'x': float(x),
                    'y': float(y),
                    'confidence': confidence
                })
            
            # Get annotated frame with keypoints drawn
            annotated_frame = results[0].plot()
            
            return annotated_frame, keypoints_data
            
        except Exception as e:
            print(f"Error in pose detection: {e}")
            return None, None
    
    def detect_pose_batch(self, frames: List[np.ndarray]) -> List[Optional[List[Dict[str, Any]]]]:
        """
        Detect poses in multiple frames.
        
        Args:
            frames: List of input frames
            
        Returns:
            List of keypoint data for each frame (None if no person detected)
        """
        results = []
        for frame in frames:
            keypoints = self.detect_pose(frame)
            results.append(keypoints)
        return results
    
    def detect_pose_video(self, video_path: str, frame_skip: int = 1) -> List[Dict[str, Any]]:
        """
        Detect poses in a video file.
        
        Args:
            video_path: Path to video file
            frame_skip: Process every Nth frame (1 = all frames)
            
        Returns:
            List of all keypoints data with frame numbers
        """
        cap = cv2.VideoCapture(video_path)
        if not cap.isOpened():
            raise ValueError(f"Could not open video: {video_path}")
        
        all_keypoints = []
        frame_num = 0
        
        try:
            while cap.isOpened():
                ret, frame = cap.read()
                if not ret:
                    break
                
                # Process frame based on skip rate
                if frame_num % frame_skip == 0:
                    keypoints = self.detect_pose(frame)
                    if keypoints:
                        # Add frame number to each keypoint
                        for kp in keypoints:
                            kp['frame'] = frame_num
                            all_keypoints.append(kp)
                
                frame_num += 1
                
        finally:
            cap.release()
        
        return all_keypoints
    
    def draw_pose(self, frame: np.ndarray, keypoints: List[Dict[str, Any]]) -> np.ndarray:
        """
        Draw pose keypoints and skeleton on frame.
        
        Args:
            frame: Input frame
            keypoints: List of keypoint data
            
        Returns:
            Annotated frame with pose overlay
        """
        if not keypoints:
            return frame
        
        annotated_frame = frame.copy()
        
        # Draw keypoints
        for kp in keypoints:
            x, y = int(kp['x']), int(kp['y'])
            confidence = kp.get('confidence', 1.0)
            
            # Color based on confidence (green = high, red = low)
            color = (0, 255, 0) if confidence > 0.5 else (0, 0, 255)
            cv2.circle(annotated_frame, (x, y), 3, color, -1)
        
        # Draw skeleton connections (simplified)
        skeleton_connections = [
            (0, 1), (0, 2), (1, 3), (2, 4),  # Head
            (5, 6), (5, 7), (6, 8), (7, 9), (8, 10),  # Arms
            (11, 12), (11, 13), (12, 14), (13, 15), (14, 16)  # Legs
        ]
        
        for start_idx, end_idx in skeleton_connections:
            if (start_idx < len(keypoints) and end_idx < len(keypoints) and
                keypoints[start_idx]['confidence'] > 0.3 and keypoints[end_idx]['confidence'] > 0.3):
                
                start_point = (int(keypoints[start_idx]['x']), int(keypoints[start_idx]['y']))
                end_point = (int(keypoints[end_idx]['x']), int(keypoints[end_idx]['y']))
                cv2.line(annotated_frame, start_point, end_point, (255, 255, 255), 2)
        
        return annotated_frame
    
    def is_person_detected(self, keypoints: Optional[List[Dict[str, Any]]]) -> bool:
        """
        Check if a person is detected in the keypoints.
        
        Args:
            keypoints: Keypoints data or None
            
        Returns:
            True if person detected, False otherwise
        """
        if not keypoints:
            return False
        
        # Check if we have enough keypoints with good confidence
        valid_keypoints = [kp for kp in keypoints if kp.get('confidence', 0) > 0.3]
        return len(valid_keypoints) >= 10  # Need at least 10 keypoints for reliable detection
