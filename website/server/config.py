from pathlib import Path

BASE_DIR = Path(__file__).parent
MODELS_DIR = BASE_DIR / "models"
YOLO_MODELS_DIR = BASE_DIR / "yolo_models"
UPLOADS_DIR = BASE_DIR / "uploads"
OUTPUTS_DIR = BASE_DIR / "outputs"

# Python 3.11 target
PYTHON_VERSION = "3.11"

# Frame buffer for real-time analysis (3 frames = ~1.5 seconds at 2 FPS for balanced performance)
FRAME_BUFFER_SIZE = 3

# Max video upload size (100MB)
MAX_UPLOAD_SIZE = 100 * 1024 * 1024  # 100MB in bytes

EXERCISE_MODELS = {
    "plank": MODELS_DIR / "plank_classifier_model.pkl",
    "barbell_bicep_curl": MODELS_DIR / "barbell_curl_classifier_model.pkl",
    "squats": MODELS_DIR / "squat_classifier_model.pkl",
    "bench_press": MODELS_DIR / "bench_classifier_model.pkl",
    "deadlifts": MODELS_DIR / "deadlift_classifier_model.pkl",
}

YOLO_MODEL_PATH = YOLO_MODELS_DIR / "yolov8n-pose.pt"
