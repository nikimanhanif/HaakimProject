# PosePerfect FastAPI Server

AI-powered exercise form analysis using YOLO pose detection and XGBoost classification.

## Features

- **Real-time Analysis**: WebSocket-based live exercise form feedback
- **Video Upload**: Process uploaded videos with annotated output
- **5 Exercise Types**: Plank, Barbell Bicep Curl, Squats, Bench Press, Deadlifts
- **YOLO Pose Detection**: Automatic human pose keypoint extraction
- **XGBoost Classification**: Pre-trained models for form analysis

## Project Structure

```
HaakimProject/
├── website/
│   ├── client/          # Next.js frontend
│   └── server/          # FastAPI backend
│       ├── main.py
│       ├── config.py
│       ├── requirements.txt
│       ├── models/       # Your .pkl files go here
│       ├── services/
│       ├── api/
│       └── utils/
└── training/            # Your ML training notebooks
```

## Setup

### 1. Install Dependencies

```bash
cd website/server
pip install -r requirements.txt
```

### 2. Add Model Files

Place your trained `.pkl` model files in the `models/` directory:

```
website/server/
├── models/
│   ├── plank_classifier_model.pkl
│   ├── barbell_curl_classifier_model.pkl
│   ├── squat_classifier_model.pkl
│   ├── bench_classifier_model.pkl
│   └── deadlift_classifier_model.pkl
```

### 3. Start the Server

```bash
cd website/server
python start.py
```

The server will start at `http://localhost:8000`

## API Endpoints

### Health & Info
- `GET /` - API information
- `GET /health` - Health check
- `GET /info` - Detailed server information

### Real-time Analysis (WebSocket)
- `WS /api/realtime/ws/realtime/{exercise}` - Real-time form analysis
- `GET /api/realtime/exercises` - Available exercises
- `GET /api/realtime/connections` - Active connections

### Video Upload
- `POST /api/upload/upload` - Upload video for analysis
- `GET /api/upload/download/{filename}` - Download processed video
- `DELETE /api/upload/cleanup/{filename}` - Clean up video file
- `GET /api/upload/supported-exercises` - Supported exercises

## WebSocket Protocol

### Client → Server Messages
```json
{
  "command": "start_analysis" | "stop_analysis",
  "frame": "base64_encoded_image_data"
}
```

### Server → Client Messages
```json
{
  "type": "status" | "analysis" | "error",
  "message": "Status message",
  "analysis": {
    "form": "good" | "bad",
    "confidence": 0.95,
    "timestamp": "2024-01-01T00:00:00Z"
  }
}
```

## Configuration

Edit `config.py` to modify:
- Frame buffer size (default: 30 frames)
- Max upload size (default: 100MB)
- Model paths
- Directory locations

## Development

### Run with Auto-reload
```bash
python start.py
```

### Run with Custom Settings
```bash
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

## Frontend Integration

The Next.js frontend is configured to connect to:
- WebSocket: `ws://localhost:8000/api/realtime/ws/realtime/{exercise}`
- Upload API: `http://localhost:8000/api/upload/upload`

## Troubleshooting

### Common Issues

1. **YOLO Model Download**: First run will auto-download `yolov8n-pose.pt`
2. **Model Files Missing**: Ensure all `.pkl` files are in `models/` directory
3. **CORS Issues**: Check CORS settings in `main.py` for frontend URL
4. **WebSocket Connection**: Verify server is running on port 8000

### Logs

Server logs will show:
- Service initialization status
- WebSocket connections
- Video processing progress
- Error messages

## Production Deployment

For production deployment:
1. Update CORS origins in `main.py`
2. Configure proper file storage
3. Set up reverse proxy (nginx)
4. Use production WSGI server (gunicorn)
5. Add authentication if needed

## API Documentation

Visit `http://localhost:8000/docs` for interactive API documentation.
