import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "OpenSource Navigator - AI Technical Assistant",
  description: "RAG-powered developer assistant for open-source repositories with citation grounding and evidence inspection.",
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en" className="dark">
      <body className="min-h-screen bg-zinc-950 text-zinc-100 antialiased selection:bg-sky-500/20 selection:text-sky-300">
        {children}
      </body>
    </html>
  );
}

