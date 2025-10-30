#!/usr/bin/env python3
"""
Development startup script for PosePerfect FastAPI server with auto-reload.
"""

import uvicorn
import sys
import os
from pathlib import Path

# Add server directory to Python path
server_dir = Path(__file__).parent
sys.path.insert(0, str(server_dir))

if __name__ == "__main__":
    print("🚀 Starting PosePerfect API Server (Development Mode)...")
    print("📍 Server will be available at: http://localhost:8000")
    print("📚 API Documentation: http://localhost:8000/docs")
    print("🔍 Health Check: http://localhost:8000/health")
    print("🔄 Auto-reload enabled for development")
    print()
    
    # Use uvicorn command line interface for better reload control
    os.system("uvicorn main:app --reload --host 0.0.0.0 --port 8000 --reload-exclude '*.venv/*' --reload-exclude '*/__pycache__/*' --reload-exclude '*.git/*'")
