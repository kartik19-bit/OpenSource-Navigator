"use client";

import React, { useState } from "react";
import { ThumbsUp, ThumbsDown } from "lucide-react";

interface FeedbackButtonsProps {
  messageId: string;
}

export function FeedbackButtons({ messageId }: FeedbackButtonsProps) {
  const [feedback, setFeedback] = useState<"up" | "down" | null>(null);

  const handleFeedback = (type: "up" | "down") => {
    setFeedback(type);
    // In production, this can call a logging/analytics endpoint
    console.log(`[Feedback] Message ${messageId}: ${type}`);
  };

  return (
    <div className="flex items-center gap-1.5 text-xs text-zinc-400">
      <button
        type="button"
        onClick={() => handleFeedback("up")}
        title="Helpful answer"
        className={`p-1.5 rounded hover:bg-zinc-800 transition-colors ${
          feedback === "up" ? "text-emerald-400 bg-emerald-950/40" : "hover:text-zinc-200"
        }`}
      >
        <ThumbsUp className="w-3.5 h-3.5" />
      </button>

      <button
        type="button"
        onClick={() => handleFeedback("down")}
        title="Inaccurate or unhelpful"
        className={`p-1.5 rounded hover:bg-zinc-800 transition-colors ${
          feedback === "down" ? "text-rose-400 bg-rose-950/40" : "hover:text-zinc-200"
        }`}
      >
        <ThumbsDown className="w-3.5 h-3.5" />
      </button>

      {feedback && (
        <span className="text-[11px] text-zinc-500 ml-1">Thanks for your feedback!</span>
      )}
    </div>
  );
}

