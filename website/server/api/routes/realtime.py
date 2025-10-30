import json
import base64
import cv2
import numpy as np
from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from typing import Dict, List
from datetime import datetime
import asyncio
from collections import deque

from services.pose_detector import PoseDetector
from services.form_classifier import FormClassifier
from api.models import WebSocketMessage, WebSocketResponse, AnalysisResult
import config

router = APIRouter()

# Global services (will be initialized in main.py)
pose_detector = None
form_classifier = None

# Active connections tracking
active_connections: Dict[str, Dict] = {}


def initialize_services(pose_det, form_class):
    """Initialize services from main.py"""
    global pose_detector, form_classifier
    pose_detector = pose_det
    form_classifier = form_class


@router.websocket("/ws/realtime/{exercise}")
async def realtime_analysis(websocket: WebSocket, exercise: str):
    """
    WebSocket endpoint for real-time exercise form analysis.
    
    Args:
        websocket: WebSocket connection
        exercise: Exercise type (plank, squats, etc.)
    """
    print(f"WebSocket connection attempt for exercise: {exercise}")
    await websocket.accept()
    print(f"WebSocket accepted for exercise: {exercise}")
    
    # Validate exercise type
    if not form_classifier.is_model_available(exercise):
        await websocket.send_json({
            "type": "error",
            "message": f"Exercise '{exercise}' not supported or model not available",
            "timestamp": datetime.now().isoformat()
        })
        await websocket.close()
        return
    
    # Generate connection ID
    connection_id = f"{exercise}_{datetime.now().timestamp()}"
    
    # Initialize connection data
    active_connections[connection_id] = {
        "exercise": exercise,
        "frame_buffer": deque(maxlen=config.FRAME_BUFFER_SIZE),
        "is_analyzing": False,
        "last_analysis": None
    }
    
    try:
        await websocket.send_json({
            "type": "status",
            "message": f"Connected for {exercise} analysis. Send 'start_analysis' to begin.",
            "timestamp": datetime.now().isoformat()
        })
        
        while True:
            # Receive message from client
            data = await websocket.receive_text()
            print(f"Received message: {data[:100]}...")  # Log first 100 chars
            message_data = json.loads(data)
            
            # Handle different message types
            if message_data.get("command") == "start_analysis":
                print(f"Starting analysis for connection {connection_id}")
                active_connections[connection_id]["is_analyzing"] = True
                await websocket.send_json({
                    "type": "status",
                    "message": "Analysis started. Send frames for processing.",
                    "timestamp": datetime.now().isoformat()
                })
                
            elif message_data.get("command") == "stop_analysis":
                active_connections[connection_id]["is_analyzing"] = False
                await websocket.send_json({
                    "type": "status",
                    "message": "Analysis stopped.",
                    "timestamp": datetime.now().isoformat()
                })
                
            elif message_data.get("frame") and active_connections[connection_id]["is_analyzing"]:
                # Process frame
                print(f"Received frame for connection {connection_id}")
                await process_frame(websocket, connection_id, message_data["frame"])
                
            else:
                await websocket.send_json({
                    "type": "error",
                    "message": "Invalid message format or analysis not started",
                    "timestamp": datetime.now().isoformat()
                })
                
    except WebSocketDisconnect:
        print(f"WebSocket disconnected: {connection_id}")
    except Exception as e:
        print(f"WebSocket error: {e}")
        await websocket.send_json({
            "type": "error",
            "message": f"Server error: {str(e)}",
            "timestamp": datetime.now().isoformat()
        })
    finally:
        # Clean up connection
        if connection_id in active_connections:
            del active_connections[connection_id]


async def process_frame(websocket: WebSocket, connection_id: str, frame_data: str):
    """
    Process a single frame for pose detection and form analysis.
    
    Args:
        websocket: WebSocket connection
        connection_id: Connection identifier
        frame_data: Base64 encoded frame data
    """
    try:
        # Decode base64 frame
        frame_bytes = base64.b64decode(frame_data)
        nparr = np.frombuffer(frame_bytes, np.uint8)
        frame = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
        
        if frame is None:
            await websocket.send_json({
                "type": "error",
                "message": "Failed to decode frame",
                "timestamp": datetime.now().isoformat()
            })
            return
        
        # Detect pose
        print(f"Processing frame for connection {connection_id}")
        annotated_frame, keypoints = pose_detector.detect_pose(frame)
        
        if not keypoints:
            # No person detected
            print("No person detected in frame")
            # Send the original frame back with "no person" message
            _, buffer = cv2.imencode('.jpg', frame)
            frame_bytes = buffer.tobytes()
            await websocket.send_json({
                "type": "status",
                "message": "Waiting for detection...",
                "annotated_frame": base64.b64encode(frame_bytes).decode('utf-8'),
                "timestamp": datetime.now().isoformat()
            })
            return
        
        # Add frame number to keypoints
        frame_num = len(active_connections[connection_id]["frame_buffer"])
        for kp in keypoints:
            kp['frame'] = frame_num
        
        # Add to frame buffer
        active_connections[connection_id]["frame_buffer"].append(keypoints)
        
        # Check if we have enough frames for analysis
        buffer_size = len(active_connections[connection_id]["frame_buffer"])
        print(f"Frame buffer size: {buffer_size}/{config.FRAME_BUFFER_SIZE}")
        
        # If still buffering, just send the annotated frame silently (no status message)
        if buffer_size < config.FRAME_BUFFER_SIZE:
            # Encode and send frame silently (no status message at all)
            _, buffer = cv2.imencode('.jpg', annotated_frame)
            frame_bytes = buffer.tobytes()
            
            await websocket.send_json({
                "type": "status",
                "message": "",  # Empty message to avoid showing buffering status
                "annotated_frame": base64.b64encode(frame_bytes).decode('utf-8'),
                "timestamp": datetime.now().isoformat()
            })
            return
        
        if buffer_size >= config.FRAME_BUFFER_SIZE:
            print("Processing buffered frames for analysis")
            # Flatten all keypoints from buffer
            all_keypoints = []
            for frame_keypoints in active_connections[connection_id]["frame_buffer"]:
                all_keypoints.extend(frame_keypoints)
            
            # Classify form
            exercise = active_connections[connection_id]["exercise"]
            print(f"Classifying form for exercise: {exercise}")
            analysis = form_classifier.classify_form(exercise, all_keypoints)
            print(f"Analysis result: {analysis}")
            
            if analysis:
                # Create analysis result
                analysis_result = AnalysisResult(
                    form=analysis["form"],
                    confidence=analysis["confidence"],
                    timestamp=datetime.now(),
                    prediction=analysis.get("prediction"),
                    probabilities=analysis.get("probabilities")
                )
                
                # Store last analysis
                active_connections[connection_id]["last_analysis"] = analysis_result
                
                # Add form feedback to the annotated frame
                form_text = f"Form: {analysis_result.form.upper()}"
                if analysis_result.form == "unknown":
                    confidence_text = analysis.get("message", "Analyzing...")
                else:
                    confidence_text = f"Confidence: {(analysis_result.confidence * 100):.1f}%"
                
                # Choose color based on form result
                if analysis_result.form == "good":
                    color = (0, 255, 0)  # Green
                elif analysis_result.form == "bad":
                    color = (0, 0, 255)  # Red
                else:
                    color = (255, 255, 0)  # Yellow for unknown
                
                # Add text overlay to annotated frame
                cv2.putText(annotated_frame, form_text, (10, 30), 
                           cv2.FONT_HERSHEY_SIMPLEX, 1, color, 2, cv2.LINE_AA)
                cv2.putText(annotated_frame, confidence_text, (10, 70), 
                           cv2.FONT_HERSHEY_SIMPLEX, 0.7, color, 2, cv2.LINE_AA)
                
                # Encode annotated frame to base64
                _, buffer = cv2.imencode('.jpg', annotated_frame)
                frame_bytes = buffer.tobytes()
                
                # Send analysis result with annotated frame
                response_data = {
                    "type": "analysis",
                    "analysis": {
                        "form": analysis_result.form,
                        "confidence": analysis_result.confidence,
                        "timestamp": analysis_result.timestamp.isoformat(),
                        "prediction": analysis_result.prediction,
                        "probabilities": analysis_result.probabilities
                    },
                    "annotated_frame": base64.b64encode(frame_bytes).decode('utf-8'),
                    "timestamp": datetime.now().isoformat()
                }
                print(f"Sending analysis result: {response_data}")
                await websocket.send_json(response_data)
                
                # Clear buffer for next analysis cycle only if we got a valid result
                if analysis_result.form in ["good", "bad"]:
                    active_connections[connection_id]["frame_buffer"].clear()
                    # Add a shorter delay before next analysis
                    await asyncio.sleep(1)  # 1 second pause between analyses
                # Don't clear buffer for "unknown" form - keep collecting frames
            else:
                # Send silent status if no analysis available (don't show message to user)
                await websocket.send_json({
                    "type": "status",
                    "message": "",  # Silent - no message shown to user
                    "timestamp": datetime.now().isoformat()
                })
        
    except Exception as e:
        print(f"Error processing frame: {e}")
        await websocket.send_json({
            "type": "error",
            "message": f"Frame processing error: {str(e)}",
            "timestamp": datetime.now().isoformat()
        })


@router.get("/exercises")
async def get_available_exercises():
    """Get list of available exercises for real-time analysis."""
    if not form_classifier:
        return {"error": "Form classifier not initialized"}
    
    exercises = form_classifier.get_available_exercises()
    return {
        "exercises": exercises,
        "count": len(exercises)
    }


@router.get("/connections")
async def get_active_connections():
    """Get information about active WebSocket connections."""
    return {
        "active_connections": len(active_connections),
        "connections": [
            {
                "id": conn_id,
                "exercise": data["exercise"],
                "is_analyzing": data["is_analyzing"],
                "buffer_size": len(data["frame_buffer"])
            }
            for conn_id, data in active_connections.items()
        ]
    }
