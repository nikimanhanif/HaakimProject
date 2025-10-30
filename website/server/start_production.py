#!/usr/bin/env python3
"""
Production startup script for PosePerfect FastAPI server.
"""

import uvicorn
import sys
import os
from pathlib import Path

# Add server directory to Python path
server_dir = Path(__file__).parent
sys.path.insert(0, str(server_dir))

if __name__ == "__main__":
    print("🚀 Starting PosePerfect API Server (Production Mode)...")
    print("📍 Server will be available at: http://localhost:8000")
    print("📚 API Documentation: http://localhost:8000/docs")
    print("🔍 Health Check: http://localhost:8000/health")
    print()
    
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=False,
        log_level="info"
    )
