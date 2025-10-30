import joblib
import numpy as np
from typing import Dict, Optional, Tuple, List
from pathlib import Path
import config
from utils.feature_extractor import extract_features_from_keypoints, validate_keypoints_data


class FormClassifier:
    """
    XGBoost-based form classification service for exercise form analysis.
    """
    
    def __init__(self):
        self.models = {}
        self._load_models()
    
    def _load_models(self):
        """Load all XGBoost models for different exercises."""
        for exercise, model_path in config.EXERCISE_MODELS.items():
            try:
                if model_path.exists():
                    self.models[exercise] = joblib.load(model_path)
                    print(f"Loaded {exercise} model from {model_path}")
                else:
                    print(f"Warning: Model file not found: {model_path}")
                    self.models[exercise] = None
            except Exception as e:
                print(f"Error loading {exercise} model: {e}")
                self.models[exercise] = None
    
    def classify_form(self, exercise: str, keypoints_data: List[Dict]) -> Optional[Dict[str, any]]:
        """
        Classify exercise form as good or bad.
        
        Args:
            exercise: Exercise type (plank, squats, etc.)
            keypoints_data: List of keypoint dictionaries
            
        Returns:
            Dictionary with form classification result or None if classification fails
        """
        if exercise not in self.models or self.models[exercise] is None:
            return {
                "error": f"No model available for exercise: {exercise}",
                "form": "unknown",
                "confidence": 0.0
            }
        
        # Validate keypoints data
        if not validate_keypoints_data(keypoints_data):
            return {
                "form": "unknown", 
                "confidence": 0.0,
                "message": "Need more keypoints for analysis"
            }
        
        try:
            # Extract features from keypoints
            features = extract_features_from_keypoints(keypoints_data)
            if features is None:
                return {
                    "form": "unknown",
                    "confidence": 0.0,
                    "message": "Failed to extract features from keypoints"
                }
            
            # Prepare features for prediction
            features_array = np.array(features).reshape(1, -1)
            
            # Get prediction and probability
            model = self.models[exercise]
            prediction = model.predict(features_array)[0]
            probabilities = model.predict_proba(features_array)[0]
            
            # Convert prediction to form string
            form = "good" if prediction == 0 else "bad"
            
            # Get confidence (probability of predicted class)
            confidence = float(probabilities[prediction])
            
            return {
                "form": form,
                "confidence": confidence,
                "prediction": int(prediction),
                "probabilities": {
                    "good": float(probabilities[0]),
                    "bad": float(probabilities[1])
                }
            }
            
        except Exception as e:
            print(f"Error in form classification: {e}")
            return {
                "error": f"Classification failed: {str(e)}",
                "form": "unknown",
                "confidence": 0.0
            }
    
    def classify_form_batch(self, exercise: str, keypoints_batch: List[List[Dict]]) -> List[Optional[Dict[str, any]]]:
        """
        Classify form for multiple sets of keypoints data.
        
        Args:
            exercise: Exercise type
            keypoints_batch: List of keypoints data for each analysis
            
        Returns:
            List of classification results
        """
        results = []
        for keypoints_data in keypoints_batch:
            result = self.classify_form(exercise, keypoints_data)
            results.append(result)
        return results
    
    def get_available_exercises(self) -> List[str]:
        """
        Get list of exercises with loaded models.
        
        Returns:
            List of exercise names with available models
        """
        return [exercise for exercise, model in self.models.items() if model is not None]
    
    def is_model_available(self, exercise: str) -> bool:
        """
        Check if model is available for given exercise.
        
        Args:
            exercise: Exercise type
            
        Returns:
            True if model is available, False otherwise
        """
        return (exercise in self.models and 
                self.models[exercise] is not None)
    
    def get_model_info(self, exercise: str) -> Optional[Dict[str, any]]:
        """
        Get information about a specific model.
        
        Args:
            exercise: Exercise type
            
        Returns:
            Model information dictionary or None if not available
        """
        if not self.is_model_available(exercise):
            return None
        
        model = self.models[exercise]
        model_path = config.EXERCISE_MODELS[exercise]
        
        return {
            "exercise": exercise,
            "model_path": str(model_path),
            "model_type": type(model).__name__,
            "n_features": getattr(model, 'n_features_in_', 'unknown'),
            "classes": getattr(model, 'classes_', 'unknown')
        }
    
    def reload_model(self, exercise: str) -> bool:
        """
        Reload a specific model from disk.
        
        Args:
            exercise: Exercise type
            
        Returns:
            True if reloaded successfully, False otherwise
        """
        if exercise not in config.EXERCISE_MODELS:
            return False
        
        model_path = config.EXERCISE_MODELS[exercise]
        try:
            if model_path.exists():
                self.models[exercise] = joblib.load(model_path)
                print(f"Reloaded {exercise} model from {model_path}")
                return True
            else:
                print(f"Model file not found: {model_path}")
                self.models[exercise] = None
                return False
        except Exception as e:
            print(f"Error reloading {exercise} model: {e}")
            self.models[exercise] = None
            return False
