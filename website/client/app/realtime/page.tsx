"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";

const exercises = [
  { id: "plank", name: "Plank" },
  { id: "barbell_bicep_curl", name: "Barbell Bicep Curl" },
  { id: "squats", name: "Squats" },
  { id: "bench_press", name: "Bench Press" },
  { id: "deadlifts", name: "Deadlifts" },
];

export default function RealtimePage() {
  const router = useRouter();

  const handleExerciseSelect = (exerciseId: string) => {
    router.push(`/realtime/${exerciseId}`);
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
          <span className="text-white">Real Time</span>
        </div>
      </nav>

      <main className="flex flex-col items-center justify-center px-4 py-12">
        <div className="w-full max-w-4xl">
          <h1 className="mb-4 text-4xl font-bold text-center text-white">
            Select Exercise
          </h1>
          <p className="mb-12 text-xl text-center text-zinc-400">
            Choose the exercise you want to practice
          </p>
          
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
            {exercises.map((exercise) => (
              <button
                key={exercise.id}
                onClick={() => handleExerciseSelect(exercise.id)}
                className="group relative overflow-hidden rounded-lg bg-zinc-900 border border-zinc-800 p-8 text-left transition-all duration-300 hover:bg-white hover:text-black hover:border-zinc-200 hover:shadow-lg"
              >
                <div className="relative z-10">
                  <h3 className="text-2xl font-bold mb-2">
                    {exercise.name}
                  </h3>
                  <div className="w-12 h-1 bg-white rounded-full"></div>
                </div>
              </button>
            ))}
          </div>
        </div>
      </main>
    </div>
  );
}
