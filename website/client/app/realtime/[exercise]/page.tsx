"use client";

import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import { useEffect, useRef, useState } from "react";

const exerciseNames: { [key: string]: string } = {
  "plank": "Plank",
  "bicep-curl": "Barbell Bicep Curl",
  "squats": "Squats",
  "bench-press": "Bench Press",
  "deadlifts": "Deadlifts",
};

export default function ExerciseCameraPage() {
  const params = useParams();
  const router = useRouter();
  const videoRef = useRef<HTMLVideoElement>(null);
  const [hasPermission, setHasPermission] = useState<boolean | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const exerciseId = params.exercise as string;
  const exerciseName = exerciseNames[exerciseId] || "Exercise";

  useEffect(() => {
    const requestCameraPermission = async () => {
      try {
        setIsLoading(true);
        const stream = await navigator.mediaDevices.getUserMedia({ 
          video: { 
            width: { ideal: 1280 },
            height: { ideal: 720 }
          } 
        });
        
        if (videoRef.current) {
          videoRef.current.srcObject = stream;
          setHasPermission(true);
        }
      } catch (err) {
        console.error("Error accessing camera:", err);
        setError("Camera access denied. Please allow camera permissions to continue.");
        setHasPermission(false);
      } finally {
        setIsLoading(false);
      }
    };

    requestCameraPermission();
  }, []);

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
            <video
              ref={videoRef}
              autoPlay
              playsInline
              muted
              className="w-full h-full object-cover"
            />
          </div>
          
          {/* Camera Controls */}
          <div className="flex justify-center mt-6 gap-4">
            <button className="bg-zinc-900 border border-zinc-800 text-zinc-300 hover:bg-zinc-800 hover:text-white px-6 py-3 rounded-lg transition-colors">
              Stop Recording
            </button>
            <button className="bg-white text-black hover:bg-zinc-200 px-6 py-3 rounded-lg transition-colors">
              Start Analysis
            </button>
          </div>
        </div>
      </main>
    </div>
  );
}
