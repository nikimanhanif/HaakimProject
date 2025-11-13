"use client";

import Link from "next/link";
import { useState, useRef } from "react";

const exercises = [
  { id: "plank", name: "Plank" },
  { id: "barbell_bicep_curl", name: "Barbell Bicep Curl" },
  { id: "squats", name: "Squats" },
  { id: "bench_press", name: "Bench Press" },
  { id: "deadlifts", name: "Deadlifts" },
];

export default function UploadPage() {
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [selectedExercise, setSelectedExercise] = useState<string>("");
  const [isDragOver, setIsDragOver] = useState(false);
  const [isUploading, setIsUploading] = useState(false);
  const fileInputRef = useRef<HTMLInputElement>(null);

  const handleFileSelect = (file: File) => {
    if (file.type.startsWith('video/')) {
      setSelectedFile(file);
    } else {
      alert('Please select a video file.');
    }
  };

  const handleDrop = (e: React.DragEvent) => {
    e.preventDefault();
    setIsDragOver(false);
    const files = e.dataTransfer.files;
    if (files.length > 0) {
      handleFileSelect(files[0]);
    }
  };

  const handleDragOver = (e: React.DragEvent) => {
    e.preventDefault();
    setIsDragOver(true);
  };

  const handleDragLeave = () => {
    setIsDragOver(false);
  };

  const handleFileInputChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const files = e.target.files;
    if (files && files.length > 0) {
      handleFileSelect(files[0]);
    }
  };

  const handleUpload = async () => {
    if (!selectedFile || !selectedExercise) {
      alert('Please select both a video file and an exercise.');
      return;
    }

    setIsUploading(true);
    
    try {
      console.log('Starting upload process...');
      console.log('File:', selectedFile?.name, 'Size:', selectedFile?.size, 'Type:', selectedFile?.type);
      console.log('Exercise:', selectedExercise);
      
      // Check server health before upload
      console.log('Checking server health...');
      try {
        const healthController = new AbortController();
        const healthTimeout = setTimeout(() => healthController.abort(), 5000);
        const healthCheck = await fetch('http://localhost:8000/health', {
          method: 'GET',
          signal: healthController.signal,
        });
        clearTimeout(healthTimeout);
        console.log('Health check response:', healthCheck.status, healthCheck.statusText);
        if (!healthCheck.ok) {
          throw new Error('Server is not available. Please make sure the backend is running.');
        }
        const healthData = await healthCheck.json();
        console.log('Server health:', healthData);
      } catch (error) {
        console.error('Health check failed:', error);
        throw new Error('Cannot connect to server. Please make sure the backend is running on http://localhost:8000');
      }

      const formData = new FormData();
      formData.append('file', selectedFile!);
      formData.append('exercise', selectedExercise);

      console.log('FormData created, starting upload request...');
      console.log('File size:', selectedFile!.size, 'bytes');

      // Add timeout using AbortController
      const controller = new AbortController();
      const timeoutId = setTimeout(() => {
        console.error('Upload timeout triggered after 5 minutes');
        controller.abort();
      }, 300000); // 5 minute timeout

      const uploadStartTime = Date.now();
      console.log('Sending POST request to http://localhost:8000/api/upload/upload');

      const response = await fetch('http://localhost:8000/api/upload/upload', {
        method: 'POST',
        body: formData,
        signal: controller.signal,
      });

      const uploadTime = Date.now() - uploadStartTime;
      console.log(`Upload request completed in ${uploadTime}ms, status:`, response.status);

      clearTimeout(timeoutId);

      console.log('Response status:', response.status, response.statusText);
      console.log('Response headers:', Object.fromEntries(response.headers.entries()));

      if (!response.ok) {
        // Try to parse error response
        let errorMessage = `Upload failed: ${response.statusText}`;
        try {
          const errorData = await response.json();
          console.error('Error response:', errorData);
          errorMessage = errorData.detail || errorMessage;
        } catch (parseError) {
          console.error('Failed to parse error response:', parseError);
          // If JSON parsing fails, try to get text
          try {
            const errorText = await response.text();
            console.error('Error response text:', errorText);
            errorMessage = errorText || errorMessage;
          } catch {
            // If text parsing also fails, use status text
          }
        }
        throw new Error(errorMessage);
      }

      console.log('Parsing response JSON...');
      const result = await response.json();
      console.log('Upload result:', result);
      
      if (result.success) {
        // Redirect to results page with data
        const resultData = encodeURIComponent(JSON.stringify(result));
        window.location.href = `/upload/results?result=${resultData}`;
      } else {
        throw new Error(result.error || 'Upload failed');
      }
    } catch (error) {
      console.error('Upload error:', error);
      if (error instanceof Error && error.name === 'AbortError') {
        alert('Upload timeout. The video may be too large or the server is taking too long to process. Please try a smaller video.');
      } else {
        const message = error instanceof Error ? error.message : String(error);
        alert(`Upload failed: ${message}`);
      }
    } finally {
      setIsUploading(false);
    }
  };

  return (
    <div className="min-h-screen bg-black text-white">
      {/* Navigation */}
      <nav className="flex items-center justify-between p-6">
        <Link
          href="/"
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
          <span className="text-white">Video Upload</span>
        </div>
      </nav>

      <main className="flex flex-col items-center justify-center px-4 py-12">
        <div className="w-full max-w-2xl">
          <h1 className="mb-4 text-4xl font-bold text-center text-white">
            Upload Video
          </h1>
          <p className="mb-12 text-xl text-center text-zinc-400">
            Upload your exercise video for form analysis
          </p>
          
          {/* File Upload Area */}
          <div className="mb-8">
            <div
              className={`relative border-2 border-dashed rounded-lg p-12 text-center transition-colors ${
                isDragOver
                  ? 'border-white bg-zinc-900'
                  : 'border-zinc-800 hover:border-zinc-700'
              }`}
              onDrop={handleDrop}
              onDragOver={handleDragOver}
              onDragLeave={handleDragLeave}
            >
              <input
                ref={fileInputRef}
                type="file"
                accept="video/*"
                onChange={handleFileInputChange}
                className="absolute inset-0 w-full h-full opacity-0 cursor-pointer"
              />
              
              {selectedFile ? (
                <div className="space-y-4">
                  {/* Video Preview */}
                  <div className="relative w-full max-w-md mx-auto">
                    <video
                      src={URL.createObjectURL(selectedFile)}
                      controls
                      className="w-full h-48 object-cover rounded-lg bg-black border border-zinc-800"
                    />
                    <div className="absolute top-2 right-2">
                      <button
                        onClick={() => setSelectedFile(null)}
                        className="bg-red-500 hover:bg-red-600 text-white rounded-full p-2 transition-colors"
                        title="Remove file"
                      >
                        <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
                        </svg>
                      </button>
                    </div>
                  </div>
                  
                  {/* File Info */}
                  <div className="text-center">
                    <p className="text-lg font-semibold text-white">{selectedFile.name}</p>
                    <p className="text-sm text-zinc-400">
                      {(selectedFile.size / (1024 * 1024)).toFixed(2)} MB
                    </p>
                  </div>
                </div>
              ) : (
                <div className="space-y-4">
                  <div className="w-16 h-16 bg-zinc-800 rounded-full flex items-center justify-center mx-auto">
                    <svg className="w-8 h-8 text-zinc-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M7 16a4 4 0 01-.88-7.903A5 5 0 1115.9 6L16 6a5 5 0 011 9.9M15 13l-3-3m0 0l-3 3m3-3v12" />
                    </svg>
                  </div>
                  <div>
                    <p className="text-lg font-semibold text-white">Drop your video here</p>
                    <p className="text-zinc-400">or click to browse</p>
                  </div>
                </div>
              )}
            </div>
          </div>

          {/* Exercise Selection */}
          <div className="mb-8">
            <label className="block text-lg font-semibold text-white mb-4">
              Select Exercise
            </label>
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
              {exercises.map((exercise) => (
                <button
                  key={exercise.id}
                  onClick={() => setSelectedExercise(exercise.id)}
                  className={`p-4 rounded-lg text-left transition-all ${
                    selectedExercise === exercise.id
                      ? 'bg-white text-black'
                      : 'bg-zinc-900 border border-zinc-800 text-zinc-300 hover:bg-zinc-800 hover:text-white'
                  }`}
                >
                  {exercise.name}
                </button>
              ))}
            </div>
          </div>

          {/* Upload Button */}
              <button
                onClick={handleUpload}
                disabled={!selectedFile || !selectedExercise || isUploading}
                className={`w-full py-4 px-8 rounded-lg font-semibold text-lg transition-all ${
                  selectedFile && selectedExercise && !isUploading
                    ? 'bg-white text-black hover:bg-zinc-200'
                    : 'bg-zinc-900 border border-zinc-800 text-zinc-400 cursor-not-allowed'
                }`}
              >
                {isUploading ? (
                  <div className="flex items-center justify-center gap-3">
                    <div className="animate-spin rounded-full h-5 w-5 border-b-2 border-black"></div>
                    Processing Video...
                  </div>
                ) : (
                  'Upload Video'
                )}
              </button>
        </div>
      </main>
    </div>
  );
}
