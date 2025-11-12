"use client";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { useMemo, useState, useEffect } from "react";

interface AnalysisResult {
  form: string;
  confidence: number;
  timestamp: string;
  prediction?: number;
  probabilities?: { [key: string]: number };
  error?: string;
}

interface UploadResult {
  video_id: string;
  download_url: string;
  analysis: AnalysisResult;
  success: boolean;
  error?: string;
  processing_time?: number;
}

export default function UploadResultsPage() {
  const searchParams = useSearchParams();
  const [formattedTimestamp, setFormattedTimestamp] = useState<string>("");
  
  // Use useMemo to derive result from searchParams (avoids setState in effect)
  const result = useMemo<UploadResult | null>(() => {
    const resultData = searchParams.get('result');
    if (resultData) {
      try {
        return JSON.parse(decodeURIComponent(resultData));
      } catch (error) {
        console.error('Error parsing result data:', error);
        return null;
      }
    }
    return null;
  }, [searchParams]);

  // Format timestamp on client side only to avoid hydration mismatch
  useEffect(() => {
    if (result?.analysis?.timestamp) {
      const date = new Date(result.analysis.timestamp);
      // Use consistent format: YYYY-MM-DD, HH:MM:SS (24-hour format)
      const year = date.getFullYear();
      const month = String(date.getMonth() + 1).padStart(2, '0');
      const day = String(date.getDate()).padStart(2, '0');
      const hours = String(date.getHours()).padStart(2, '0');
      const minutes = String(date.getMinutes()).padStart(2, '0');
      const seconds = String(date.getSeconds()).padStart(2, '0');
      setFormattedTimestamp(`${year}-${month}-${day}, ${hours}:${minutes}:${seconds}`);
    }
  }, [result]);
  
  const getFormColor = (form: string) => {
    switch (form) {
      case 'good':
        return 'text-green-400';
      case 'bad':
        return 'text-red-400';
      default:
        return 'text-yellow-400';
    }
  };

  const getFormIcon = (form: string) => {
    switch (form) {
      case 'good':
        return (
          <div className="w-16 h-16 bg-green-500 rounded-full flex items-center justify-center mx-auto mb-4">
            <svg className="w-8 h-8 text-white" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 13l4 4L19 7" />
            </svg>
          </div>
        );
      case 'bad':
        return (
          <div className="w-16 h-16 bg-red-500 rounded-full flex items-center justify-center mx-auto mb-4">
            <svg className="w-8 h-8 text-white" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
            </svg>
          </div>
        );
      default:
        return (
          <div className="w-16 h-16 bg-yellow-500 rounded-full flex items-center justify-center mx-auto mb-4">
            <svg className="w-8 h-8 text-white" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M8.228 9c.549-1.165 2.03-2 3.772-2 2.21 0 4 1.343 4 3 0 1.4-1.278 2.575-3.006 2.907-.542.104-.994.54-.994 1.093m0 3h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
            </svg>
          </div>
        );
    }
  };

  const getFormMessage = (form: string) => {
    switch (form) {
      case 'good':
        return "Excellent form! Keep up the great work.";
      case 'bad':
        return "Your form needs improvement. Focus on proper technique.";
      default:
        return "Unable to analyze form. Please try again.";
    }
  };

  if (!result) {
    return (
      <div className="min-h-screen bg-black text-white">
        <nav className="flex items-center justify-between p-6">
          <Link
            href="/upload"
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
            <Link href="/upload" className="hover:text-white transition-colors">Upload</Link>
            {' > '}
            <span className="text-white">Results</span>
          </div>
        </nav>

        <main className="flex items-center justify-center px-4 py-12">
          <div className="text-center max-w-md">
            <div className="w-16 h-16 bg-red-500 rounded-full flex items-center justify-center mx-auto mb-4">
              <svg className="w-8 h-8 text-white" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-2.5L13.732 4c-.77-.833-1.964-.833-2.732 0L3.732 16.5c-.77.833.192 2.5 1.732 2.5z" />
              </svg>
            </div>
            <h2 className="text-2xl font-bold mb-4">No Results Found</h2>
            <p className="text-zinc-400 mb-6">Unable to load analysis results. Please try uploading again.</p>
            <Link
              href="/upload"
              className="bg-white text-black hover:bg-zinc-200 px-6 py-3 rounded-lg transition-colors"
            >
              Upload Again
            </Link>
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
          href="/upload"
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
          <Link href="/upload" className="hover:text-white transition-colors">Upload</Link>
          {' > '}
          <span className="text-white">Results</span>
        </div>
      </nav>

      <main className="flex flex-col items-center justify-center px-4 py-12">
        <div className="w-full max-w-2xl">
          <h1 className="mb-4 text-4xl font-bold text-center text-white">
            Analysis Results
          </h1>
          <p className="mb-12 text-xl text-center text-zinc-400">
            Your exercise form analysis is complete
          </p>

          {/* Results Card */}
          <div className="bg-zinc-900 border border-zinc-800 rounded-lg p-8 mb-8">
            {/* Form Status */}
            <div className="text-center mb-8">
              {getFormIcon(result.analysis.form)}
              <h2 className={`text-3xl font-bold mb-2 ${getFormColor(result.analysis.form)}`}>
                Form: {result.analysis.form.toUpperCase()}
              </h2>
              <p className="text-zinc-400 text-lg">
                {getFormMessage(result.analysis.form)}
              </p>
            </div>

            {/* Confidence Score */}
            <div className="bg-zinc-800 rounded-lg p-6 mb-6">
              <h3 className="text-xl font-semibold mb-4 text-center">Confidence Score</h3>
              <div className="flex items-center justify-center mb-4">
                <div className="text-4xl font-bold text-white">
                  {(result.analysis.confidence * 100).toFixed(1)}%
                </div>
              </div>
              <div className="w-full bg-zinc-700 rounded-full h-3">
                <div 
                  className={`h-3 rounded-full ${
                    result.analysis.form === 'good' ? 'bg-green-500' : 
                    result.analysis.form === 'bad' ? 'bg-red-500' : 
                    'bg-yellow-500'
                  }`}
                  style={{ width: `${result.analysis.confidence * 100}%` }}
                ></div>
              </div>
            </div>

            {/* Additional Details */}
            {result.analysis.probabilities && (
              <div className="bg-zinc-800 rounded-lg p-6 mb-6">
                <h3 className="text-xl font-semibold mb-4 text-center">Detailed Analysis</h3>
                <div className="grid grid-cols-2 gap-4">
                  <div className="text-center">
                    <div className="text-2xl font-bold text-green-400">
                      {(result.analysis.probabilities.good * 100).toFixed(1)}%
                    </div>
                    <div className="text-sm text-zinc-400">Good Form</div>
                  </div>
                  <div className="text-center">
                    <div className="text-2xl font-bold text-red-400">
                      {(result.analysis.probabilities.bad * 100).toFixed(1)}%
                    </div>
                    <div className="text-sm text-zinc-400">Bad Form</div>
                  </div>
                </div>
              </div>
            )}

            {/* Processing Info */}
            <div className="bg-zinc-800 rounded-lg p-6">
              <h3 className="text-xl font-semibold mb-4 text-center">Processing Information</h3>
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4 text-sm">
                <div>
                  <span className="text-zinc-400">Video ID:</span>
                  <div className="font-mono text-white">{result.video_id}</div>
                </div>
                <div>
                  <span className="text-zinc-400">Analysis Time:</span>
                  <div className="text-white">
                    {result.processing_time ? `${result.processing_time.toFixed(2)}s` : 'N/A'}
                  </div>
                </div>
                <div>
                  <span className="text-zinc-400">Timestamp:</span>
                  <div className="text-white">
                    {formattedTimestamp || "Loading..."}
                  </div>
                </div>
                <div>
                  <span className="text-zinc-400">Status:</span>
                  <div className={`font-semibold ${
                    result.success ? 'text-green-400' : 'text-red-400'
                  }`}>
                    {result.success ? 'Success' : 'Failed'}
                  </div>
                </div>
              </div>
            </div>
          </div>

          {/* Action Buttons */}
          <div className="flex flex-col sm:flex-row gap-4 justify-center">
            {result.download_url && (
              <a
                href={`http://localhost:8000${result.download_url}`}
                target="_blank"
                rel="noopener noreferrer"
                className="bg-white text-black hover:bg-zinc-200 px-8 py-4 rounded-lg font-semibold text-center transition-colors"
              >
                Download Annotated Video
              </a>
            )}
            <Link
              href="/upload"
              className="bg-zinc-900 border border-zinc-800 text-zinc-300 hover:bg-zinc-800 hover:text-white px-8 py-4 rounded-lg font-semibold text-center transition-colors"
            >
              Upload Another Video
            </Link>
            <Link
              href="/"
              className="bg-zinc-900 border border-zinc-800 text-zinc-300 hover:bg-zinc-800 hover:text-white px-8 py-4 rounded-lg font-semibold text-center transition-colors"
            >
              Back to Home
            </Link>
          </div>
        </div>
      </main>
    </div>
  );
}
