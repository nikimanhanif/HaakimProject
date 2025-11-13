"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useCallback, useEffect, useRef, useState } from "react";

const exerciseNames: { [key: string]: string } = {
  "plank": "Plank",
  "barbell_bicep_curl": "Barbell Bicep Curl",
  "squats": "Squats",
  "bench_press": "Bench Press",
  "deadlifts": "Deadlifts",
};

interface AnalysisResult {
  form: string;
  confidence: number;
  timestamp: string;
  prediction?: number;
  probabilities?: {
    good: number;
    bad: number;
  };
}

export default function ExerciseCameraPage() {
  const params = useParams();
  const videoRef = useRef<HTMLVideoElement>(null);
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const wsRef = useRef<WebSocket | null>(null);
  const streamRef = useRef<MediaStream | null>(null);
  const isAnalyzingRef = useRef<boolean>(false);
  const lastFrameTimeRef = useRef<number>(0);
  const lastPoseUpdateRef = useRef<number>(0);
  
  const [hasPermission, setHasPermission] = useState<boolean | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [isAnalyzing, setIsAnalyzing] = useState(false);
  const [isConnected, setIsConnected] = useState(false);
  const [analysisResult, setAnalysisResult] = useState<AnalysisResult | null>(null);
  const [statusMessage, setStatusMessage] = useState<string>("");
  const [hasReceivedResult, setHasReceivedResult] = useState<boolean>(false);

  const exerciseId = params.exercise as string;
  const exerciseName = exerciseNames[exerciseId] || "Exercise";

  const displayAnnotatedFrame = (base64Frame: string) => {
    if (videoRef.current && canvasRef.current) {
      // Create a temporary image element to display the annotated frame
      const img = new Image();
      img.onload = () => {
        const canvas = canvasRef.current;
        const video = videoRef.current;
        if (canvas && video) {
          const ctx = canvas.getContext('2d');
          if (ctx) {
            // Match video dimensions exactly (not image dimensions)
            canvas.width = video.videoWidth;
            canvas.height = video.videoHeight;
            ctx.clearRect(0, 0, canvas.width, canvas.height);
            // Smooth drawing
            ctx.imageSmoothingEnabled = true;
            ctx.imageSmoothingQuality = 'high';
            // Draw image scaled to match video size
            ctx.drawImage(img, 0, 0, canvas.width, canvas.height);
            
            // Track last update time for pose persistence
            lastPoseUpdateRef.current = Date.now();
          }
        }
      };
      img.src = `data:image/jpeg;base64,${base64Frame}`;
    }
  };

  useEffect(() => {
    const requestCameraPermission = async () => {
      try {
        setIsLoading(true);
        // Basic environment checks
        if (typeof navigator === 'undefined') {
          throw new Error("Navigator is unavailable in this environment.");
        }

        if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
          throw new Error("Camera access not supported on this device or browser.");
        }

        // HTTPS is required for getUserMedia on most mobile browsers
        const isSecure = typeof location !== 'undefined' && (location.protocol === 'https:' || location.hostname === 'localhost' || location.hostname === '127.0.0.1');
        if (!isSecure) {
          throw new Error("Camera access requires HTTPS. Please use a secure connection.");
        }

        const stream = await navigator.mediaDevices.getUserMedia({ 
          video: { 
            width: { ideal: 640 },
            height: { ideal: 480 },
            frameRate: { ideal: 30 }
          } 
        });
        
        if (videoRef.current) {
          videoRef.current.srcObject = stream;
          streamRef.current = stream;
          setHasPermission(true);
        }
      } catch (err) {
        console.error("Error accessing camera:", err);
        let message = "Camera access denied. Please allow camera permissions to continue.";
        if (err && typeof err === 'object') {
          const e = err as { message?: string; name?: string };
          if (typeof e.message === 'string') {
            if (e.message.includes('not supported')) {
              message = "Camera access not supported on this device or browser. Try a modern browser or use Video Upload.";
            } else if (e.message.includes('HTTPS')) {
              message = "Camera access requires HTTPS. Open the site over https:// or use localhost during development.";
            } else if (e.name === 'NotAllowedError') {
              message = "Camera permission denied. Please enable camera access and try again.";
            } else if (e.name === 'NotFoundError') {
              message = "No camera found. Please connect a camera and try again.";
            }
          }
        }
        setError(message);
        setHasPermission(false);
      } finally {
        setIsLoading(false);
      }
    };

    requestCameraPermission();

    // Cleanup on unmount
    return () => {
      if (streamRef.current) {
        streamRef.current.getTracks().forEach(track => track.stop());
      }
      if (wsRef.current) {
        wsRef.current.close();
      }
    };
  }, []);

  // (moved below after connectWebSocket is defined)

  // Start capturing frames (stable reference - no dependencies to prevent re-creation)
  const startFrameCapture = useCallback(() => {
    let animationFrameId: number | null = null;
    let isCapturing = true;
    
    const captureFrame = () => {
      // Check if should continue capturing
      if (!isCapturing || !isAnalyzingRef.current || !wsRef.current || 
          wsRef.current.readyState !== WebSocket.OPEN) {
        if (animationFrameId) {
          cancelAnimationFrame(animationFrameId);
          animationFrameId = null;
        }
        return;
      }
      
      const canvas = canvasRef.current;
      const video = videoRef.current;
      
      if (canvas && video && wsRef.current) {
        const ctx = canvas.getContext('2d');
        if (ctx) {
          const now = Date.now();
          const TARGET_FPS = 15;
          const FRAME_INTERVAL = 1000 / TARGET_FPS; // ~66ms
          
          if (now - lastFrameTimeRef.current >= FRAME_INTERVAL) {
            canvas.width = video.videoWidth;
            canvas.height = video.videoHeight;
            ctx.drawImage(video, 0, 0, canvas.width, canvas.height);
            
            const base64 = canvas.toDataURL('image/jpeg', 0.75).split(',')[1];
            
            // Add error handling for WebSocket send
            try {
              wsRef.current.send(JSON.stringify({ frame: base64 }));
              lastFrameTimeRef.current = now;
            } catch (error) {
              console.error("Failed to send frame:", error);
              // Stop capturing if connection is closed
              if (wsRef.current?.readyState !== WebSocket.OPEN) {
                isCapturing = false;
                if (animationFrameId) {
                  cancelAnimationFrame(animationFrameId);
                }
                return;
              }
            }
          }
        }
      }
      
      animationFrameId = requestAnimationFrame(captureFrame);
    };
    
    animationFrameId = requestAnimationFrame(captureFrame);
    
    // Return cleanup function
    return () => {
      isCapturing = false;
      if (animationFrameId) {
        cancelAnimationFrame(animationFrameId);
        animationFrameId = null;
      }
    };
  }, []); // Empty dependencies - function is stable

  const connectWebSocket = useCallback(() => {
    try {
      const wsUrl = `ws://localhost:8000/api/realtime/ws/realtime/${exerciseId}`;
      console.log("Attempting to connect to WebSocket:", wsUrl);
      const ws = new WebSocket(wsUrl);
      wsRef.current = ws;

      // Add connection timeout
      const connectionTimeout = setTimeout(() => {
        if (ws.readyState !== WebSocket.OPEN) {
          console.error("WebSocket connection timeout");
          ws.close();
          setError("Connection timeout. Please check if the server is running on http://localhost:8000");
          setIsConnected(false);
        }
      }, 5000); // 5 second timeout

      ws.onopen = () => {
        clearTimeout(connectionTimeout);
        console.log("WebSocket connected successfully");
        setIsConnected(true);
        setStatusMessage("Connected. Click 'Start Analysis' to begin.");
      };

      ws.onmessage = (event) => {
        const data = JSON.parse(event.data);
        console.log("WebSocket message:", data);

        if (data.type === "status") {
          // Only show important status messages, not buffering updates
          if (data.message && (data.message.includes("Analysis started") || 
              data.message.includes("Analysis stopped") ||
              data.message.includes("Connected") ||
              data.message.includes("Waiting for detection"))) {
            setStatusMessage(data.message);
          }
          
          // Check if analysis has started based on server response
          if (data.message.includes("Analysis started")) {
            console.log("Server confirmed analysis started");
            setIsAnalyzing(true);
            isAnalyzingRef.current = true;
            // Frame capture will be started via useEffect
          } else if (data.message.includes("Analysis stopped")) {
            console.log("Server confirmed analysis stopped");
            setIsAnalyzing(false);
            isAnalyzingRef.current = false;
            // Keep the last result visible, don't reset it
          }
          
          // Display annotated frame if provided
          if (data.annotated_frame) {
            displayAnnotatedFrame(data.annotated_frame);
          }
        } else if (data.type === "analysis") {
          setAnalysisResult(data.analysis);
          setHasReceivedResult(true);
          // Display annotated frame with analysis results
          if (data.annotated_frame) {
            displayAnnotatedFrame(data.annotated_frame);
          }
          // Don't hide result - keep it visible and only update content
        } else if (data.type === "error") {
          setError(data.message);
        }
      };

      ws.onclose = (event) => {
        console.log("WebSocket disconnected:", event.code, event.reason);
        setIsConnected(false);
        setIsAnalyzing(false);
        isAnalyzingRef.current = false;
        setStatusMessage("Disconnected from server.");
      };

      ws.onerror = (error) => {
        clearTimeout(connectionTimeout);
        console.error("WebSocket error:", error);
        setError("Cannot connect to server. Make sure the backend is running on http://localhost:8000");
        setIsConnected(false);
      };
    } catch (error) {
      console.error("Error connecting to WebSocket:", error);
      setError("Failed to connect to analysis server.");
    }
  }, [exerciseId]); // Only depend on exerciseId - startFrameCapture is stable and intentionally excluded

  // Open WebSocket when permission granted
  useEffect(() => {
    if (hasPermission && exerciseId) {
      connectWebSocket();
    }

    return () => {
      if (wsRef.current) {
        wsRef.current.close();
      }
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [hasPermission, exerciseId]); // Removed connectWebSocket from dependencies to prevent infinite re-renders

  // Start frame capture when analyzing and connected
  useEffect(() => {
    if (isAnalyzing && isConnected) {
      const cleanup = startFrameCapture();
      return cleanup; // Cleanup on unmount or when dependencies change
    }
  }, [isAnalyzing, isConnected, startFrameCapture]);

  // Fade pose after 2 seconds of no updates
  useEffect(() => {
    if (!isAnalyzing) {
      // Clear canvas when not analyzing
      if (canvasRef.current) {
        const ctx = canvasRef.current.getContext('2d');
        if (ctx) {
          ctx.clearRect(0, 0, canvasRef.current.width, canvasRef.current.height);
        }
      }
      return;
    }
    
    const checkPoseTimeout = setInterval(() => {
      const timeSinceLastPose = Date.now() - lastPoseUpdateRef.current;
      // Fade pose after 2 seconds of no updates
      if (timeSinceLastPose > 2000 && canvasRef.current) {
        const ctx = canvasRef.current.getContext('2d');
        if (ctx) {
          ctx.clearRect(0, 0, canvasRef.current.width, canvasRef.current.height);
        }
      }
    }, 500); // Check every 500ms
    
    return () => clearInterval(checkPoseTimeout);
  }, [isAnalyzing]);

  const startAnalysis = () => {
    if (wsRef.current && wsRef.current.readyState === WebSocket.OPEN) {
      console.log("Sending start_analysis command");
      wsRef.current.send(JSON.stringify({ command: "start_analysis" }));
      setAnalysisResult(null);
      // Don't set isAnalyzing here - wait for server confirmation
      // The startFrameCapture will be called when server confirms analysis started
    }
  };

  const stopAnalysis = () => {
    if (wsRef.current && wsRef.current.readyState === WebSocket.OPEN) {
      wsRef.current.send(JSON.stringify({ command: "stop_analysis" }));
      setIsAnalyzing(false);
      isAnalyzingRef.current = false;
    }
  };

  // (moved above)

  if (isLoading) {
    return (
      <div className="min-h-screen bg-black text-white flex items-center justify-center">
        <div className="text-center">
          <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-white mx-auto mb-4"></div>
          <p className="text-xl">Requesting camera permission...</p>
        </div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="min-h-screen bg-black text-white">
        <nav className="flex items-center justify-between p-6">
          <Link
            href="/realtime"
            className="flex items-center gap-2 text-zinc-400 hover:text-white transition-colors"
          >
            <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M15 19l-7-7 7-7" />
            </svg>
            Back
          </Link>
          <div className="text-sm text-zinc-400">
            Home {'>'} Real Time {'>'} {exerciseName}
          </div>
        </nav>

        <main className="flex items-center justify-center px-4 py-12">
          <div className="text-center max-w-md">
            <div className="w-16 h-16 bg-red-500 rounded-full flex items-center justify-center mx-auto mb-4">
              <svg className="w-8 h-8 text-white" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-2.5L13.732 4c-.77-.833-1.964-.833-2.732 0L3.732 16.5c-.77.833.192 2.5 1.732 2.5z" />
              </svg>
            </div>
            <h2 className="text-2xl font-bold mb-4">Camera Access Required</h2>
            <p className="text-zinc-400 mb-6">{error}</p>
            <button
              onClick={() => window.location.reload()}
              className="bg-white text-black hover:bg-zinc-200 px-6 py-3 rounded-lg transition-colors"
            >
              Try Again
            </button>
          </div>
        </main>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-black text-white">
      {/* Navigation */}
      <nav className="flex items-center justify-between p-6">
        <Link
          href="/realtime"
          className="flex items-center gap-2 text-zinc-400 hover:text-white transition-colors"
        >
          <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M15 19l-7-7 7-7" />
          </svg>
          Back
        </Link>
        <div className="text-sm text-zinc-400">
          <Link href="/" className="hover:text-white transition-colors">Home</Link>
          {' > '}
          <Link href="/realtime" className="hover:text-white transition-colors">Real Time</Link>
          {' > '}
          <span className="text-white">{exerciseName}</span>
        </div>
      </nav>

      <main className="px-4 pb-6">
        <div className="text-center mb-6">
          <h1 className="text-3xl font-bold mb-2">{exerciseName}</h1>
          <p className="text-zinc-400">Position yourself in front of the camera</p>
        </div>

        {/* Camera Feed */}
        <div className="relative max-w-4xl mx-auto">
          <div className="relative aspect-video bg-black rounded-lg overflow-hidden border border-zinc-800">
            {/* Video always visible */}
            <video
              ref={videoRef}
              autoPlay
              playsInline
              muted
              className="w-full h-full object-cover"
            />
            {/* Canvas overlay for annotations (always on top) */}
            <canvas
              ref={canvasRef}
              className="absolute inset-0 w-full h-full pointer-events-none"
              style={{ display: isAnalyzing ? 'block' : 'none' }}
            />
            
                {/* Status Message */}
                {statusMessage && (
                  <div className="absolute bottom-4 left-4 bg-black bg-opacity-75 p-3 rounded-lg">
                    <div className="text-sm text-zinc-300">{statusMessage}</div>
                  </div>
                )}

                {/* Analysis Status Indicator - Only show when analyzing and no results yet */}
                {isAnalyzing && !hasReceivedResult && (
                  <div className="absolute top-4 right-4 bg-black bg-opacity-75 p-3 rounded-lg">
                    <div className="flex items-center gap-2">
                      <div className="animate-pulse w-2 h-2 bg-green-500 rounded-full"></div>
                      <div className="text-sm text-green-400">Analyzing...</div>
                    </div>
                  </div>
                )}

                {/* Form Result Display - Always visible once we have a result */}
                {hasReceivedResult && (
                  <div className="absolute top-4 left-4 bg-black bg-opacity-90 p-4 rounded-lg border-2">
                    <div className={`text-2xl font-bold ${
                      analysisResult?.form === 'good' ? 'text-green-400' : 
                      analysisResult?.form === 'bad' ? 'text-red-400' : 
                      'text-yellow-400'
                    }`}>
                      Form: {analysisResult?.form?.toUpperCase() || 'ANALYZING'}
                    </div>
                    <div className="text-lg text-zinc-300 mt-1">
                      Confidence: {analysisResult ? (analysisResult.confidence * 100).toFixed(1) : '0.0'}%
                    </div>
                  </div>
                )}
          </div>
          
          {/* Camera Controls */}
          <div className="flex justify-center mt-6 gap-4">
            {!isAnalyzing ? (
              <button 
                onClick={startAnalysis}
                disabled={!isConnected}
                className={`px-6 py-3 rounded-lg transition-colors ${
                  isConnected 
                    ? 'bg-white text-black hover:bg-zinc-200' 
                    : 'bg-zinc-700 text-zinc-400 cursor-not-allowed'
                }`}
              >
                Start Analysis
              </button>
            ) : (
              <button 
                onClick={stopAnalysis}
                className="bg-red-500 hover:bg-red-600 text-white px-6 py-3 rounded-lg transition-colors"
              >
                Stop Analysis
              </button>
            )}
          </div>
          
          {/* Connection Status */}
          <div className="text-center mt-4">
            <div className={`inline-flex items-center gap-2 px-3 py-1 rounded-full text-sm ${
              isConnected ? 'bg-green-900 text-green-300' : 'bg-red-900 text-red-300'
            }`}>
              <div className={`w-2 h-2 rounded-full ${
                isConnected ? 'bg-green-400' : 'bg-red-400'
              }`}></div>
              {isConnected ? 'Connected' : 'Disconnected'}
            </div>
          </div>
        </div>
      </main>
    </div>
  );
}