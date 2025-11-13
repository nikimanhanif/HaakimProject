import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "PosePerfect - Better Form, Better Gains",
  description: "AI-powered exercise form detection for perfect workouts",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en">
      <body className="antialiased">
        {children}
      </body>
    </html>
  );
}
