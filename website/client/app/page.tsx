import Link from "next/link";

export default function Home() {
  return (
    <div className="min-h-screen bg-black text-white">
      <main className="flex min-h-screen flex-col items-center justify-center px-4">
        <div className="text-center">
          <h1 className="mb-4 text-6xl font-bold text-white">
            PosePerfect
          </h1>
          <p className="mb-12 text-xl text-zinc-400">
            Better Form, Better Gains
          </p>
          
          <div className="flex flex-col gap-6 sm:flex-row">
            <Link
              href="/realtime"
              className="group relative overflow-hidden rounded-lg bg-white text-black px-8 py-4 text-lg font-semibold transition-all duration-300 hover:bg-zinc-200 hover:shadow-lg"
            >
              <span className="relative z-10">Real Time</span>
            </Link>
            
            <Link
              href="/upload"
              className="group relative overflow-hidden rounded-lg border border-zinc-800 bg-zinc-900 text-zinc-300 px-8 py-4 text-lg font-semibold transition-all duration-300 hover:bg-zinc-800 hover:text-white hover:border-zinc-700"
            >
              <span className="relative z-10">Video Upload</span>
            </Link>
          </div>
        </div>
      </main>
    </div>
  );
}
