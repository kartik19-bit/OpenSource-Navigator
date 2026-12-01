"use client";

import React, { useState } from "react";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import { Copy, Check, Terminal, ExternalLink } from "lucide-react";
import { SourceItem } from "@/types/rag";
import { CitationPill } from "./CitationPill";

interface AnswerCardProps {
  content: string;
  sources?: SourceItem[];
  onOpenEvidence?: () => void;
}

export function AnswerCard({ content, sources = [], onOpenEvidence }: AnswerCardProps) {
  const [copiedCodeId, setCopiedCodeId] = useState<string | null>(null);

  // Map label e.g. "[1]" to the matching SourceItem
  const sourceMap = React.useMemo(() => {
    const map = new Map<string, SourceItem>();
    sources.forEach((s, idx) => {
      const key = s.label || `[${idx + 1}]`;
      map.set(key, s);
      // Also index by raw number e.g. "1" in case format differs
      map.set(key.replace(/[\[\]]/g, ""), s);
    });
    return map;
  }, [sources]);

  // Copy code block helper
  const handleCopy = (code: string, id: string) => {
    navigator.clipboard.writeText(code);
    setCopiedCodeId(id);
    setTimeout(() => setCopiedCodeId(null), 2000);
  };

  // Custom text renderer to intercept citation patterns like [1], [2]
  const renderTextWithCitations = (text: string) => {
    const parts = text.split(/(\[\d+\])/g);
    return parts.map((part, i) => {
      if (/^\[\d+\]$/.test(part)) {
        const source = sourceMap.get(part);
        return (
          <CitationPill
            key={i}
            label={part}
            source={source}
            onClick={onOpenEvidence}
          />
        );
      }
      return part;
    });
  };

  return (
    <div className="space-y-4 text-zinc-200">
      <div className="prose prose-invert max-w-none prose-p:leading-relaxed prose-pre:p-0 prose-pre:bg-transparent">
        <ReactMarkdown
          remarkPlugins={[remarkGfm]}
          components={{
            p({ children }) {
              return (
                <p className="mb-3 text-zinc-200 text-sm md:text-base leading-relaxed">
                  {React.Children.map(children, (child) => {
                    if (typeof child === "string") {
                      return renderTextWithCitations(child);
                    }
                    return child;
                  })}
                </p>
              );
            },
            code({ className, children, ...props }) {
              const codeString = String(children).replace(/\n$/, "");
              const isInline = !className && !codeString.includes("\n");

              if (isInline) {
                return (
                  <code
                    className="px-1.5 py-0.5 rounded bg-zinc-800 text-amber-300 font-mono text-xs border border-zinc-700/60"
                    {...props}
                  >
                    {children}
                  </code>
                );
              }

              const match = /language-(\w+)/.exec(className || "");
              const lang = match ? match[1] : "bash";
              const codeId = `${lang}-${codeString.slice(0, 15)}`;

              return (
                <div className="my-4 rounded-lg overflow-hidden border border-zinc-800 bg-zinc-950/80 shadow-md">
                  <div className="flex items-center justify-between px-3 py-1.5 bg-zinc-900 border-b border-zinc-800 text-xs font-mono text-zinc-400">
                    <span className="flex items-center gap-1.5">
                      <Terminal className="w-3.5 h-3.5 text-zinc-500" />
                      {lang}
                    </span>
                    <button
                      type="button"
                      onClick={() => handleCopy(codeString, codeId)}
                      className="inline-flex items-center gap-1 px-2 py-0.5 rounded hover:bg-zinc-800 text-zinc-400 hover:text-zinc-200 transition-colors"
                      title="Copy code"
                    >
                      {copiedCodeId === codeId ? (
                        <>
                          <Check className="w-3 h-3 text-emerald-400" />
                          <span className="text-emerald-400">Copied</span>
                        </>
                      ) : (
                        <>
                          <Copy className="w-3 h-3" />
                          <span>Copy</span>
                        </>
                      )}
                    </button>
                  </div>
                  <pre className="p-3.5 text-xs md:text-sm font-mono overflow-x-auto text-zinc-300 bg-zinc-950/90 leading-relaxed">
                    <code>{codeString}</code>
                  </pre>
                </div>
              );
            },
          }}
        >
          {content}
        </ReactMarkdown>
      </div>

      {/* Sources bottom rail */}
      {sources.length > 0 && (
        <div className="pt-3 border-t border-zinc-800/80">
          <div className="text-xs font-semibold uppercase tracking-wider text-zinc-400 mb-2">
            Referenced Sources ({sources.length})
          </div>
          <div className="flex flex-wrap gap-2">
            {sources.map((s, idx) => {
              const label = s.label || `[${idx + 1}]`;
              return (
                <a
                  key={idx}
                  href={s.url || "#"}
                  target={s.url ? "_blank" : undefined}
                  rel="noopener noreferrer"
                  className="inline-flex items-center gap-2 px-2.5 py-1 text-xs rounded-md bg-zinc-900/90 border border-zinc-800 hover:border-zinc-700 hover:bg-zinc-800/60 text-zinc-300 transition-colors group"
                >
                  <span className="font-mono text-sky-400 font-semibold">{label}</span>
                  <span className="max-w-[200px] truncate" title={s.title || s.document_id}>
                    {s.title || s.document_id || "Source"}
                  </span>
                  {s.url && (
                    <ExternalLink className="w-3 h-3 text-zinc-500 group-hover:text-zinc-300" />
                  )}
                </a>
              );
            })}
          </div>
        </div>
      )}
    </div>
  );
}

