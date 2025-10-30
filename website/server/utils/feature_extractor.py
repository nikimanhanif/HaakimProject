import pandas as pd
import numpy as np
from typing import List, Dict, Any, Optional


def extract_features_from_keypoints(keypoints_data: List[Dict[str, Any]]) -> Optional[List[float]]:
    """
    Extract features from keypoints data matching the notebook logic.
    
    Args:
        keypoints_data: List of dictionaries with keys: 'frame', 'keypoint_id', 'x', 'y', 'confidence'
        
    Returns:
        List of features (mean + std of x,y coordinates for each keypoint) or None if insufficient data
    """
    if not keypoints_data:
        return None
    
    # Convert to DataFrame
    df = pd.DataFrame(keypoints_data)
    
    # Check if we have enough data
    if len(df) == 0:
        return None
    
    # Pivot the data: rows = frames, columns = (x, y) coordinates for each keypoint_id
    try:
        grouped = df.groupby(['frame', 'keypoint_id'])[['x', 'y']].mean().unstack()
        
        # Check if we have valid grouped data
        if grouped.empty:
            return None
            
        # Extract features: mean and std of x,y coordinates for each keypoint
        features = []
        
        # Mean positions (average posture)
        mean_features = grouped.mean().tolist()
        features.extend(mean_features)
        
        # Standard deviation (movement/instability)
        std_features = grouped.std().tolist()
        features.extend(std_features)
        
        return features
        
    except Exception as e:
        print(f"Error extracting features: {e}")
        return None


def extract_features_from_csv(csv_path: str) -> Optional[List[float]]:
    """
    Extract features from a keypoints CSV file (for video processing).
    
    Args:
        csv_path: Path to CSV file with keypoints data
        
    Returns:
        List of features or None if extraction fails
    """
    try:
        df = pd.read_csv(csv_path)
        
        # Convert to the expected format
        keypoints_data = []
        for _, row in df.iterrows():
            keypoints_data.append({
                'frame': int(row['frame']),
                'keypoint_id': int(row['keypoint_id']),
                'x': float(row['x']),
                'y': float(row['y']),
                'confidence': float(row.get('confidence', 1.0))
            })
        
        return extract_features_from_keypoints(keypoints_data)
        
    except Exception as e:
        print(f"Error reading CSV file {csv_path}: {e}")
        return None


def validate_keypoints_data(keypoints_data: List[Dict[str, Any]]) -> bool:
    """
    Validate that keypoints data has the required structure and sufficient data.
    
    Args:
        keypoints_data: List of keypoint dictionaries
        
    Returns:
        True if data is valid, False otherwise
    """
    if not keypoints_data:
        return False
    
    # Check if we have the required keys
    required_keys = {'frame', 'keypoint_id', 'x', 'y'}
    for data_point in keypoints_data:
        if not required_keys.issubset(data_point.keys()):
            return False
    
    # Check if we have enough frames and keypoints
    df = pd.DataFrame(keypoints_data)
    unique_frames = df['frame'].nunique()
    unique_keypoints = df['keypoint_id'].nunique()
    
    # Need at least 2 frames and 5 keypoints for meaningful analysis (more lenient)
    return unique_frames >= 2 and unique_keypoints >= 5
