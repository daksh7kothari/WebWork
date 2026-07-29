"use client";

import { useEffect, useState } from "react";

const API_BASE = process.env.NEXT_PUBLIC_API || "http://localhost:8000";

/**
 * Panel under the readout: default explanation on plan change, plus a
 * follow-up question box. Renders nothing on a dead network or missing key -
 * the demo must survive a backend/LLM outage without an error banner.
 */
export default function ExplainCard({ planId }: { planId: string | null }) {
  const [explanation, setExplanation] = useState<string | null>(null);
  const [question, setQuestion] = useState("");
  const [busy, setBusy] = useState(false);
  const [dead, setDead] = useState(false);

  useEffect(() => {
    setExplanation(null);
    setDead(false);
    if (planId) ask(planId, undefined);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [planId]);

  async function ask(id: string, q: string | undefined) {
    setBusy(true);
    try {
      const res = await fetch(`${API_BASE}/api/explain`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ plan_id: id, question: q }),
      });
      if (!res.ok) {
        console.warn("explain unavailable", res.status);
        setDead(true);
        return;
      }
      const body = await res.json();
      setExplanation(body.explanation);
    } catch (err) {
      console.warn("explain unreachable", err);
      setDead(true);
    } finally {
      setBusy(false);
    }
  }

  if (!planId || dead) return null;

  return (
    <div
      style={{
        background: "var(--paper-2, #E0D7C3)",
        border: "2px solid var(--ink, #14110F)",
        boxShadow: "3px 3px 0 var(--web-red, #B31E28)",
        padding: "10px",
        marginTop: "10px",
      }}
    >
      <div
        style={{
          fontFamily: "var(--font-display, Anton, sans-serif)",
          textTransform: "uppercase",
          fontSize: "12px",
          letterSpacing: "-0.01em",
          color: "var(--ink, #14110F)",
          marginBottom: "6px",
        }}
      >
        Why it looks like this
      </div>

      <div
        style={{
          fontFamily: "var(--font-body, Inter, sans-serif)",
          fontSize: "13px",
          color: "var(--ink, #14110F)",
          minHeight: "1.4em",
        }}
      >
        {busy && !explanation ? "Thinking..." : explanation}
      </div>

      <div style={{ display: "flex", gap: "6px", marginTop: "8px" }}>
        <input
          value={question}
          onChange={(e) => setQuestion(e.target.value)}
          onKeyDown={(e) => {
            if (e.key === "Enter" && question.trim()) {
              ask(planId, question.trim());
            }
          }}
          placeholder={'Ask, e.g. "why is CS305 on Friday evening?"'}
          style={{
            flex: 1,
            fontFamily: "var(--font-data, ui-monospace, monospace)",
            fontSize: "12px",
            border: "2px solid var(--ink, #14110F)",
            background: "var(--newsprint, #EDE6D6)",
            color: "var(--ink, #14110F)",
            padding: "4px 6px",
          }}
        />
        <button
          onClick={() => question.trim() && ask(planId, question.trim())}
          disabled={busy || !question.trim()}
          style={{
            fontFamily: "var(--font-display, Anton, sans-serif)",
            textTransform: "uppercase",
            fontSize: "12px",
            background: "var(--web-blue, #1D3F8C)",
            color: "#fff",
            border: "2px solid var(--ink, #14110F)",
            padding: "4px 10px",
            cursor: busy ? "default" : "pointer",
            opacity: busy || !question.trim() ? 0.6 : 1,
          }}
        >
          Ask
        </button>
      </div>
    </div>
  );
}
