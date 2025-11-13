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
        "frame_buffer": deque(maxlen=5),  # Sliding window: keep last 5 frames
        "is_analyzing": False,
        "last_analysis": None,
        "frame_counter": 0,  # Sequence counter for correct frame numbering
        "processing_lock": asyncio.Lock(),  # Lock to prevent race conditions
        "pending_frames": 0  # Track pending processing for overload protection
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
            # Reset pending_frames counter
            active_connections[connection_id]["pending_frames"] = 0
            del active_connections[connection_id]


async def process_frame(websocket: WebSocket, connection_id: str, frame_data: str):
    """
    Process a single frame for pose detection and form analysis.
    Optimized for speed with async processing and minimal lock scope.
    
    Args:
        websocket: WebSocket connection
        connection_id: Connection identifier
        frame_data: Base64 encoded frame data
    """
    try:
        # CRITICAL: Validate connection exists
        if connection_id not in active_connections:
            return  # Connection closed
        
        # 1. Decode and resize frame OUTSIDE lock (can be done in parallel)
        frame_bytes = base64.b64decode(frame_data)
        nparr = np.frombuffer(frame_bytes, np.uint8)
        frame = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
        
        if frame is None:
            try:
                await websocket.send_json({
                    "type": "error",
                    "message": "Failed to decode frame",
                    "timestamp": datetime.now().isoformat()
                })
            except:
                pass  # Connection might be closed
            return
        
        # Resize frame immediately (640x480 matches frontend)
        frame = cv2.resize(frame, (config.REALTIME_FRAME_RESIZE_WIDTH, config.REALTIME_FRAME_RESIZE_HEIGHT), 
                          interpolation=cv2.INTER_LINEAR)
        
        # 2. Async pose detection OUTSIDE lock (allows parallel processing)
        try:
            annotated_frame, keypoints = await asyncio.get_event_loop().run_in_executor(
                None, pose_detector.detect_pose, frame
            )
        except Exception as e:
            print(f"Pose detection error: {e}")
            try:
                await websocket.send_json({
                    "type": "error",
                    "message": f"Pose detection failed: {str(e)}",
                    "timestamp": datetime.now().isoformat()
                })
            except:
                pass  # Connection might be closed
            return
        
        # 3. Handle no person detected - DON'T SEND FRAME (keep last pose visible)
        # CRITICAL: Check for empty list as well (empty list is truthy but has no data)
        if not keypoints or len(keypoints) == 0:
            # Don't send frame - keep last annotated frame visible on client
            # This prevents flickering when person temporarily moves out of frame
            return
        
        # 4. Lock ONLY for buffer operations (minimal lock scope)
        async with active_connections[connection_id]["processing_lock"]:
            # Double-check connection still exists after acquiring lock
            if connection_id not in active_connections:
                return
            
            # Initialize frame_counter if not exists
            if "frame_counter" not in active_connections[connection_id]:
                active_connections[connection_id]["frame_counter"] = 0
            
            # Get frame number from counter (not buffer length)
            frame_num = active_connections[connection_id]["frame_counter"]
            active_connections[connection_id]["frame_counter"] = (active_connections[connection_id]["frame_counter"] + 1) % 10000  # Prevent overflow
            
            # Add frame number to keypoints
            for kp in keypoints:
                kp['frame'] = frame_num
            
            # Add to buffer (auto-managed by deque maxlen=5)
            active_connections[connection_id]["frame_buffer"].append(keypoints)
            
            # Check buffer size
            buffer_size = len(active_connections[connection_id]["frame_buffer"])
            
            # Optional: Skip frame if buffer already full (overload protection)
            if "pending_frames" not in active_connections[connection_id]:
                active_connections[connection_id]["pending_frames"] = 0
            
            if buffer_size >= 5 and active_connections[connection_id]["pending_frames"] > 2:
                return  # Skip this frame, server is overloaded
            
            active_connections[connection_id]["pending_frames"] += 1
        
        # 5. Always send annotated frame when pose detected (even during buffering)
        # This keeps pose overlay smooth and visible
        if annotated_frame is not None:
            _, buffer = cv2.imencode('.jpg', annotated_frame, [cv2.IMWRITE_JPEG_QUALITY, config.REALTIME_JPEG_QUALITY])
            try:
                await websocket.send_json({
                    "type": "status",
                    "message": "",
                    "annotated_frame": base64.b64encode(buffer.tobytes()).decode('utf-8'),
                    "timestamp": datetime.now().isoformat()
                })
            except:
                pass  # Connection might be closed
        
        # 6. Fast 2-frame analysis OUTSIDE lock
        # Validate connection still exists before using buffer_size
        if connection_id not in active_connections:
            return
        
        if buffer_size >= 2:
            # Use last 2 frames for immediate analysis
            all_keypoints = []
            for frame_keypoints in list(active_connections[connection_id]["frame_buffer"])[-2:]:
                all_keypoints.extend(frame_keypoints)
            
            # Async classification with error handling
            try:
                exercise = active_connections[connection_id]["exercise"]
                analysis = await asyncio.get_event_loop().run_in_executor(
                    None, form_classifier.classify_form, exercise, all_keypoints
                )
            except Exception as e:
                print(f"Classification error: {e}")
                # Send error response
                try:
                    await websocket.send_json({
                        "type": "error",
                        "message": f"Classification failed: {str(e)}",
                        "timestamp": datetime.now().isoformat()
                    })
                except:
                    pass
                finally:
                    # Decrement pending counter
                    if connection_id in active_connections:
                        active_connections[connection_id]["pending_frames"] = max(0, active_connections[connection_id]["pending_frames"] - 1)
                return
            
            # Decrement pending counter
            if connection_id in active_connections:
                active_connections[connection_id]["pending_frames"] = max(0, active_connections[connection_id]["pending_frames"] - 1)
            
            # 6. Handle analysis result - SEND RESPONSE for all cases
            if analysis and analysis.get("form") in ["good", "bad", "unknown"]:
                # Create analysis result
                analysis_result = AnalysisResult(
                    form=analysis["form"],
                    confidence=analysis["confidence"],
                    timestamp=datetime.now(),
                    prediction=analysis.get("prediction"),
                    probabilities=analysis.get("probabilities")
                )
                
                # Store last analysis
                if connection_id in active_connections:
                    active_connections[connection_id]["last_analysis"] = analysis_result
                
                # Add form feedback to the annotated frame (if available)
                if annotated_frame is not None:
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
                
                # Encode annotated frame OUTSIDE lock (CPU-intensive)
                if annotated_frame is not None:
                    _, buffer = cv2.imencode('.jpg', annotated_frame, [cv2.IMWRITE_JPEG_QUALITY, config.REALTIME_JPEG_QUALITY])
                else:
                    _, buffer = cv2.imencode('.jpg', frame, [cv2.IMWRITE_JPEG_QUALITY, config.REALTIME_JPEG_QUALITY])
                
                # Send response with error handling
                try:
                    await websocket.send_json({
                        "type": "analysis",
                        "analysis": {
                            "form": analysis_result.form,
                            "confidence": analysis_result.confidence,
                            "timestamp": analysis_result.timestamp.isoformat(),
                            "prediction": analysis_result.prediction,
                            "probabilities": analysis_result.probabilities
                        },
                        "annotated_frame": base64.b64encode(buffer.tobytes()).decode('utf-8'),
                        "timestamp": datetime.now().isoformat()
                    })
                except Exception as e:
                    print(f"Failed to send response: {e}")
                    # Connection might be closed
            else:
                # Analysis is None or invalid - send status response
                if annotated_frame is not None:
                    _, buffer = cv2.imencode('.jpg', annotated_frame, [cv2.IMWRITE_JPEG_QUALITY, config.REALTIME_JPEG_QUALITY])
                else:
                    _, buffer = cv2.imencode('.jpg', frame, [cv2.IMWRITE_JPEG_QUALITY, config.REALTIME_JPEG_QUALITY])
                
                try:
                    await websocket.send_json({
                        "type": "status",
                        "message": "",
                        "annotated_frame": base64.b64encode(buffer.tobytes()).decode('utf-8'),
                        "timestamp": datetime.now().isoformat()
                    })
                except:
                    pass
        
    except Exception as e:
        print(f"Error processing frame: {e}")
        try:
            await websocket.send_json({
                "type": "error",
                "message": f"Frame processing error: {str(e)}",
                "timestamp": datetime.now().isoformat()
            })
        except:
            pass  # Connection might be closed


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
