"use client";

import React, { useState, useRef, useEffect } from "react";
import {
  Send,
  Terminal,
  Layers,
  Sparkles,
  AlertTriangle,
  RotateCcw,
  ShieldCheck,
  Github,
  Search,
} from "lucide-react";
import { ChatMessage, QueryResponse, SourceItem, ContextStats, GuardrailStatus } from "@/types/rag";
import { AnswerCard } from "@/components/AnswerCard";
import { EvidencePanel } from "@/components/EvidencePanel";
import { FeedbackButtons } from "@/components/FeedbackButtons";
import { LoadingSkeleton } from "@/components/LoadingSkeleton";

const SUGGESTED_QUERIES = [
  "How do I install dependencies and run tests?",
  "How does the hybrid search retriever combine dense and BM25 results?",
  "Explain the 7-stage guardrail pipeline and how citations are validated.",
  "Where is the Docker deployment configuration defined?",
];

export default function ChatPage() {
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [inputQuery, setInputQuery] = useState("");
  const [isLoading, setIsLoading] = useState(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  // Evidence panel state
  const [isEvidenceOpen, setIsEvidenceOpen] = useState(false);
  const [activeEvidence, setActiveEvidence] = useState<ChatMessage["responseMeta"] | null>(null);

  const messagesEndRef = useRef<HTMLDivElement>(null);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages, isLoading]);

  const handleSubmit = async (queryText?: string) => {
    const q = (queryText || inputQuery).trim();
    if (!q || isLoading) return;

    setErrorMsg(null);
    setInputQuery("");

    const userMessage: ChatMessage = {
      id: `user-${Date.now()}`,
      role: "user",
      content: q,
      timestamp: new Date(),
    };

    setMessages((prev) => [...prev, userMessage]);
    setIsLoading(true);

    const startTime = performance.now();

    // Prepare conversational history (user and assistant messages only)
    const historyPayload = messages.map((m) => ({
      role: m.role,
      content: m.content,
    }));

    try {
      const res = await fetch("/api/query", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          query: q,
          top_k: 6,
          stream: true,
          chat_history: historyPayload,
        }),
      });

      if (!res.ok) {
        const errJson = await res.json().catch(() => ({}));
        throw new Error(errJson.error || `HTTP error ${res.status}`);
      }

      if (!res.body) {
        throw new Error("No response body received from server.");
      }

      const assistantId = `assistant-${Date.now()}`;
      // Initialize an empty assistant message in the chat
      const assistantMessage: ChatMessage = {
        id: assistantId,
        role: "assistant",
        content: "",
        timestamp: new Date(),
        responseMeta: {
          sources: [],
          latencySeconds: 0,
        },
      };

      setMessages((prev) => [...prev, assistantMessage]);

      const reader = res.body.getReader();
      const decoder = new TextDecoder("utf-8");
      let buffer = "";
      let accumulatedText = "";
      let currentMeta: NonNullable<ChatMessage["responseMeta"]> = {
        sources: [],
        latencySeconds: 0,
      };

      while (true) {
        const { done, value } = await reader.read();
        if (done) break;

        buffer += decoder.decode(value, { stream: true });
        const events = buffer.split("\n\n");
        buffer = events.pop() || "";

        for (const evt of events) {
          if (!evt.trim()) continue;

          let eventType = "message";
          let dataStr = "";

          for (const line of evt.split("\n")) {
            if (line.startsWith("event:")) {
              eventType = line.replace("event:", "").trim();
            } else if (line.startsWith("data:")) {
              dataStr = line.replace("data:", "").trim();
            }
          }

          if (!dataStr) continue;

          try {
            const data = JSON.parse(dataStr);

            if (eventType === "meta") {
              // Metadata received: sources, stats, guardrail status
              currentMeta = {
                ...currentMeta,
                sources: data.sources || [],
                context_stats: data.context_stats,
                guardrail_status: data.guardrail_status,
              };
              setActiveEvidence(currentMeta);
              setMessages((prev) =>
                prev.map((m) =>
                  m.id === assistantId
                    ? { ...m, responseMeta: currentMeta }
                    : m
                )
              );
            } else if (eventType === "delta") {
              // Word/token delta received
              accumulatedText += data.text || "";
              setMessages((prev) =>
                prev.map((m) =>
                  m.id === assistantId ? { ...m, content: accumulatedText } : m
                )
              );
            } else if (eventType === "done") {
              const elapsed = ((performance.now() - startTime) / 1000).toFixed(2);
              const finalLatency = parseFloat(elapsed);
              const finalMeta: NonNullable<ChatMessage["responseMeta"]> = {
                ...currentMeta,
                sources: data.sources || currentMeta.sources,
                latencySeconds: finalLatency,
              };
              currentMeta = finalMeta;
              setActiveEvidence(finalMeta);
              setMessages((prev) =>
                prev.map((m) =>
                  m.id === assistantId ? { ...m, responseMeta: finalMeta } : m
                )
              );
            } else if (eventType === "error") {
              setErrorMsg(data.error || "Guardrail rejected query.");
            }
          } catch (parseErr) {
            console.error("SSE parse error:", parseErr, dataStr);
          }
        }
      }
    } catch (err: any) {
      console.error("Query failed:", err);
      setErrorMsg(
        err.message || "Failed to reach the RAG backend. Make sure the backend server or Docker container is running."
      );
    } finally {
      setIsLoading(false);
    }
  };

  const handleKeyDown = (e: React.KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      handleSubmit();
    }
  };

  const openEvidenceForMessage = (meta?: ChatMessage["responseMeta"]) => {
    if (!meta) return;
    setActiveEvidence({
      sources: meta.sources || [],
      context_stats: meta.context_stats,
      guardrail_status: meta.guardrail_status,
      latencySeconds: meta.latencySeconds,
    });
    setIsEvidenceOpen(true);
  };

  return (
    <div className="flex flex-col h-screen bg-zinc-950 text-zinc-100 overflow-hidden font-sans">
      {/* Top Navbar */}
      <header className="h-14 border-b border-zinc-800/80 px-6 flex items-center justify-between bg-zinc-950/70 backdrop-blur-md sticky top-0 z-20">
        <div className="flex items-center gap-3">
          <div className="h-8 w-8 rounded-lg bg-sky-500/10 border border-sky-500/30 flex items-center justify-center text-sky-400">
            <Terminal className="w-4 h-4" />
          </div>
          <div>
            <h1 className="text-sm font-semibold text-zinc-100 flex items-center gap-2">
              OpenSource Navigator
              <span className="px-2 py-0.5 text-[10px] font-mono rounded bg-zinc-800 text-sky-400 border border-zinc-700">
                v1.0 RAG
              </span>
            </h1>
            <p className="text-[11px] text-zinc-500">
              Technical RAG Assistant with Grounded Citations & Guardrails
            </p>
          </div>
        </div>

        <div className="flex items-center gap-3">
          <button
            onClick={() => {
              if (activeEvidence) setIsEvidenceOpen(true);
            }}
            disabled={!activeEvidence}
            className={`flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-medium border transition-colors ${
              activeEvidence
                ? "bg-zinc-900 border-zinc-700 text-zinc-200 hover:bg-zinc-800 hover:border-zinc-600"
                : "bg-zinc-950 border-zinc-900 text-zinc-600 cursor-not-allowed"
            }`}
          >
            <Layers className="w-3.5 h-3.5 text-sky-400" />
            <span>Evidence Panel</span>
          </button>

          <a
            href="https://github.com/kartik19-bit/OpenSource-Navigator"
            target="_blank"
            rel="noopener noreferrer"
            className="p-2 rounded-lg text-zinc-400 hover:text-zinc-100 hover:bg-zinc-900 border border-transparent hover:border-zinc-800 transition-colors"
            title="GitHub Repository"
          >
            <Github className="w-4 h-4" />
          </a>
        </div>
      </header>

      {/* Main Content Area */}
      <main className="flex-1 overflow-y-auto px-4 md:px-8 py-6">
        <div className="max-w-3xl mx-auto space-y-6">
          {/* Welcome Screen when no messages */}
          {messages.length === 0 && (
            <div className="py-12 text-center space-y-6">
              <div className="inline-flex items-center justify-center w-14 h-14 rounded-2xl bg-sky-500/10 border border-sky-500/20 text-sky-400 shadow-lg shadow-sky-500/5">
                <Sparkles className="w-7 h-7" />
              </div>
              <div className="space-y-2">
                <h2 className="text-xl font-bold text-zinc-100 tracking-tight">
                  What would you like to explore in the codebase?
                </h2>
                <p className="text-sm text-zinc-400 max-w-md mx-auto">
                  Ask technical questions, inspect pull requests, releases, documentation, and verify grounded evidence citations.
                </p>
              </div>

              {/* Suggested Questions */}
              <div className="pt-4 grid grid-cols-1 md:grid-cols-2 gap-2.5 text-left max-w-xl mx-auto">
                {SUGGESTED_QUERIES.map((sq, i) => (
                  <button
                    key={i}
                    onClick={() => handleSubmit(sq)}
                    className="p-3 text-xs rounded-xl bg-zinc-900/60 border border-zinc-800/80 hover:border-sky-500/40 hover:bg-zinc-900 text-zinc-300 transition-all text-left flex items-start gap-2.5 group"
                  >
                    <Search className="w-3.5 h-3.5 text-zinc-500 group-hover:text-sky-400 mt-0.5 shrink-0" />
                    <span>{sq}</span>
                  </button>
                ))}
              </div>
            </div>
          )}

          {/* Messages Stream */}
          {messages.map((msg) => (
            <div
              key={msg.id}
              className={`flex flex-col ${
                msg.role === "user" ? "items-end" : "items-start"
              }`}
            >
              {msg.role === "user" ? (
                <div className="max-w-[85%] rounded-2xl rounded-br-sm px-4 py-2.5 bg-sky-600 text-white text-sm shadow-md">
                  {msg.content}
                </div>
              ) : (
                <div className="w-full rounded-2xl rounded-bl-sm border border-zinc-800 bg-zinc-900/50 p-5 space-y-4 shadow-sm">
                  {/* Assistant response header metadata */}
                  <div className="flex items-center justify-between text-xs text-zinc-500 pb-2 border-b border-zinc-800/60">
                    <div className="flex items-center gap-2">
                      <span className="font-semibold text-zinc-300">Navigator</span>
                      {msg.responseMeta?.guardrail_status?.passed !== false && (
                        <span className="inline-flex items-center gap-1 text-[11px] text-emerald-400 font-medium">
                          <ShieldCheck className="w-3 h-3" /> Grounded
                        </span>
                      )}
                    </div>
                    {msg.responseMeta?.latencySeconds && (
                      <span className="font-mono text-[11px] text-zinc-400">
                        ⚡ {msg.responseMeta.latencySeconds}s
                      </span>
                    )}
                  </div>

                  {/* Rendered answer with markdown & citations */}
                  <AnswerCard
                    content={msg.content}
                    sources={msg.responseMeta?.sources}
                    onOpenEvidence={() => openEvidenceForMessage(msg.responseMeta)}
                  />

                  {/* Footer actions: Feedback & Evidence Inspector */}
                  <div className="flex items-center justify-between pt-2 border-t border-zinc-800/60">
                    <FeedbackButtons messageId={msg.id} />
                    {msg.responseMeta && (
                      <button
                        onClick={() => openEvidenceForMessage(msg.responseMeta)}
                        className="inline-flex items-center gap-1 text-xs text-sky-400 hover:text-sky-300 font-medium transition-colors"
                      >
                        <Layers className="w-3.5 h-3.5" />
                        <span>Inspect Evidence</span>
                      </button>
                    )}
                  </div>
                </div>
              )}
            </div>
          ))}

          {/* Loading Skeleton before first streamed token arrives */}
          {isLoading &&
            !(
              messages.length > 0 &&
              messages[messages.length - 1].role === "assistant" &&
              messages[messages.length - 1].content.length > 0
            ) && (
            <div className="w-full rounded-2xl rounded-bl-sm border border-zinc-800 bg-zinc-900/50 p-5">
              <LoadingSkeleton />
            </div>
          )}

          {/* Error Banner */}
          {errorMsg && (
            <div className="p-4 rounded-xl border border-rose-900/60 bg-rose-950/40 text-rose-300 text-xs flex items-start gap-3">
              <AlertTriangle className="w-4 h-4 text-rose-400 shrink-0 mt-0.5" />
              <div className="flex-1 space-y-1">
                <div className="font-semibold text-rose-200">Error Generating Response</div>
                <div>{errorMsg}</div>
              </div>
              <button
                onClick={() => setErrorMsg(null)}
                className="text-rose-400 hover:text-rose-200"
              >
                Dismiss
              </button>
            </div>
          )}

          <div ref={messagesEndRef} />
        </div>
      </main>

      {/* Query Input Bar */}
      <footer className="border-t border-zinc-800/80 bg-zinc-950/80 backdrop-blur-md p-4">
        <div className="max-w-3xl mx-auto relative">
          <textarea
            value={inputQuery}
            onChange={(e) => setInputQuery(e.target.value)}
            onKeyDown={handleKeyDown}
            placeholder="Ask anything about the codebase (Press Enter to submit)..."
            rows={2}
            className="w-full rounded-xl bg-zinc-900 border border-zinc-800 px-4 py-3 pr-14 text-sm text-zinc-100 placeholder-zinc-500 focus:outline-none focus:border-sky-500 focus:ring-1 focus:ring-sky-500 resize-none transition-all"
          />
          <button
            type="button"
            onClick={() => handleSubmit()}
            disabled={!inputQuery.trim() || isLoading}
            className="absolute right-3 bottom-3 p-2 rounded-lg bg-sky-600 hover:bg-sky-500 text-white disabled:opacity-40 disabled:hover:bg-sky-600 transition-colors shadow-sm cursor-pointer"
            title="Send query"
          >
            <Send className="w-4 h-4" />
          </button>
        </div>
      </footer>

      {/* Collapsible Evidence Panel */}
      <EvidencePanel
        isOpen={isEvidenceOpen}
        onClose={() => setIsEvidenceOpen(false)}
        sources={activeEvidence?.sources}
        contextStats={activeEvidence?.context_stats}
        guardrailStatus={activeEvidence?.guardrail_status}
        latencySeconds={activeEvidence?.latencySeconds}
      />
    </div>
  );
}

