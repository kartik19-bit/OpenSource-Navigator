"use client";

import React from "react";
import { SourceItem } from "@/types/rag";
import { ExternalLink, BookOpen, GitPullRequest, AlertCircle, FileText } from "lucide-react";

interface CitationPillProps {
  label: string; // e.g., "[1]"
  source?: SourceItem;
  onClick?: () => void;
}

export function CitationPill({ label, source, onClick }: CitationPillProps) {
  const getIcon = (type?: string) => {
    switch (type?.toLowerCase()) {
      case "pull_request":
      case "pr":
        return <GitPullRequest className="w-3 h-3 text-purple-400" />;
      case "issue":
        return <AlertCircle className="w-3 h-3 text-emerald-400" />;
      case "documentation":
      case "doc":
      case "markdown":
        return <BookOpen className="w-3 h-3 text-sky-400" />;
      default:
        return <FileText className="w-3 h-3 text-zinc-400" />;
    }
  };

  const title = source?.title || source?.document_id || "Source Document";

  return (
    <span className="inline-flex items-center align-baseline mx-0.5">
      {source?.url ? (
        <a
          href={source.url}
          target="_blank"
          rel="noopener noreferrer"
          title={`${label}: ${title} (${source.source_type || "doc"})`}
          className="group inline-flex items-center gap-1 px-1.5 py-0.5 text-xs font-mono font-medium rounded bg-zinc-800 text-sky-300 hover:bg-sky-950/70 hover:text-sky-200 border border-zinc-700/80 hover:border-sky-500/50 transition-all cursor-pointer select-none"
        >
          {getIcon(source.source_type)}
          <span>{label}</span>
          <ExternalLink className="w-2.5 h-2.5 opacity-60 group-hover:opacity-100 transition-opacity" />
        </a>
      ) : (
        <button
          type="button"
          onClick={onClick}
          title={`${label}: ${title}`}
          className="inline-flex items-center gap-1 px-1.5 py-0.5 text-xs font-mono font-medium rounded bg-zinc-800 text-zinc-300 hover:bg-zinc-700 border border-zinc-700 transition-all"
        >
          {getIcon(source?.source_type)}
          <span>{label}</span>
        </button>
      )}
    </span>
  );
}

