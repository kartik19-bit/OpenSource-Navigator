"use client";

import React from "react";
import { Sparkles } from "lucide-react";

export function LoadingSkeleton() {
  return (
    <div className="space-y-3.5 py-2 animate-pulse">
      {/* Status indicator */}
      <div className="flex items-center gap-2 text-xs font-medium text-sky-400">
        <Sparkles className="w-4 h-4 animate-spin text-sky-400" />
        <span>Searching codebase, reranking, and evaluating guardrails...</span>
      </div>

      {/* Skeleton text bars */}
      <div className="space-y-2.5 pt-1">
        <div className="h-3.5 bg-zinc-800 rounded-md w-11/12" />
        <div className="h-3.5 bg-zinc-800 rounded-md w-4/5" />
        <div className="h-3.5 bg-zinc-800 rounded-md w-full" />
        <div className="h-3.5 bg-zinc-800/60 rounded-md w-2/3" />
      </div>

      {/* Fake code block skeleton */}
      <div className="h-20 bg-zinc-900/80 border border-zinc-800/80 rounded-lg p-3 space-y-2">
        <div className="h-2.5 bg-zinc-800 rounded w-1/4" />
        <div className="h-2.5 bg-zinc-800/60 rounded w-1/2" />
      </div>
    </div>
  );
}

