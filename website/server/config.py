from pathlib import Path

BASE_DIR = Path(__file__).parent
MODELS_DIR = BASE_DIR / "models"
YOLO_MODELS_DIR = BASE_DIR / "yolo_models"
UPLOADS_DIR = BASE_DIR / "uploads"
OUTPUTS_DIR = BASE_DIR / "outputs"

# Python 3.11 target
PYTHON_VERSION = "3.11"

# Frame buffer for real-time analysis (2 frames = minimum for validation, 5 frames for sliding window)
FRAME_BUFFER_SIZE = 2

# Realtime processing configuration
REALTIME_TARGET_FPS = 15  # Frames per second to process
REALTIME_FRAME_RESIZE_WIDTH = 640  # Reduce resolution for speed
REALTIME_FRAME_RESIZE_HEIGHT = 480
REALTIME_JPEG_QUALITY = 75  # Balance quality/speed

# Max video upload size (100MB)
MAX_UPLOAD_SIZE = 100 * 1024 * 1024  # 100MB in bytes

EXERCISE_MODELS = {
    "plank": MODELS_DIR / "plank_classifier_model.pkl",
    "barbell_bicep_curl": MODELS_DIR / "barbell_bicep_curl_classifier_model.pkl",
    "squats": MODELS_DIR / "squats_classifier_model.pkl",
    "bench_press": MODELS_DIR / "bench_press_classifier_model.pkl",
    "deadlifts": MODELS_DIR / "deadlift_classifier_model.pkl",
}

EXERCISE_SCALERS = {
    "plank": MODELS_DIR / "plank_feature_scaler.pkl",
    "barbell_bicep_curl": MODELS_DIR / "barbell_bicep_curl_feature_scaler.pkl",
    "squats": MODELS_DIR / "squats_feature_scaler.pkl",
    "bench_press": MODELS_DIR / "bench_press_feature_scaler.pkl",
    "deadlifts": MODELS_DIR / "deadlift_feature_scaler.pkl",
}

YOLO_MODEL_PATH = YOLO_MODELS_DIR / "yolo11n-pose.pt"
