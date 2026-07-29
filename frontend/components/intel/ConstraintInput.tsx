"use client";

import { useEffect, useState } from "react";

type ParsedConstraint = {
  kind: string | null;
  hard: boolean;
  weight: number;
  params: Record<string, unknown>;
  confidence: number;
  restated: string;
};

type AddedConstraint = {
  kind: string;
  hard: boolean;
  weight: number;
  params: Record<string, unknown>;
};

const API_BASE = process.env.NEXT_PUBLIC_API || "http://localhost:8000";
const LOW_CONFIDENCE = 0.7;

/**
 * A shortcut into agent 3's manual constraint form, not a replacement for it.
 * `onAdd` should call agent 3's existing add-constraint function.
 * `onLowConfidence`, if given, is called instead of showing Confirm when the
 * model isn't sure - the caller should pre-fill the manual form with it.
 */
export default function ConstraintInput({
  onAdd,
  onLowConfidence,
}: {
  onAdd: (constraint: AddedConstraint) => void | Promise<void>;
  onLowConfidence?: (proposal: ParsedConstraint) => void;
}) {
  const [text, setText] = useState("");
  const [proposal, setProposal] = useState<ParsedConstraint | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    if (proposal && proposal.kind && proposal.confidence < LOW_CONFIDENCE && onLowConfidence) {
      onLowConfidence(proposal);
      setProposal(null);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [proposal]);

  async function submit() {
    if (!text.trim() || busy) return;
    setBusy(true);
    setError(null);
    setProposal(null);
    try {
      const res = await fetch(`${API_BASE}/api/parse-constraint`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ text }),
      });
      const body = await res.json();
      if (!res.ok) {
        setError(body.detail || "Couldn't parse that rule.");
        return;
      }
      setProposal(body as ParsedConstraint);
    } catch (err) {
      console.warn("parse-constraint unreachable", err);
      setError("Constraint assistant not reachable — use the form below instead.");
    } finally {
      setBusy(false);
    }
  }

  async function confirm() {
    if (!proposal || !proposal.kind) return;
    await onAdd({
      kind: proposal.kind,
      hard: proposal.hard,
      weight: proposal.weight,
      params: proposal.params,
    });
    setProposal(null);
    setText("");
  }

  return (
    <div
      style={{
        background: "var(--paper-2, #E0D7C3)",
        border: "2px solid var(--ink, #14110F)",
        boxShadow: "3px 3px 0 var(--web-blue, #1D3F8C)",
        padding: "10px",
        marginBottom: "10px",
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
        Type a rule
      </div>

      <textarea
        value={text}
        onChange={(e) => setText(e.target.value)}
        onKeyDown={(e) => {
          if (e.key === "Enter" && !e.shiftKey) {
            e.preventDefault();
            submit();
          }
        }}
        placeholder={"Dr Rao can't teach on Friday afternoons"}
        rows={2}
        style={{
          width: "100%",
          fontFamily: "var(--font-data, ui-monospace, monospace)",
          fontSize: "13px",
          border: "2px solid var(--ink, #14110F)",
          background: "var(--newsprint, #EDE6D6)",
          color: "var(--ink, #14110F)",
          padding: "6px",
          resize: "vertical",
        }}
      />

      <button
        onClick={submit}
        disabled={busy || !text.trim()}
        style={{
          marginTop: "6px",
          fontFamily: "var(--font-display, Anton, sans-serif)",
          textTransform: "uppercase",
          background: "var(--web-red, #B31E28)",
          color: "#fff",
          border: "2px solid var(--ink, #14110F)",
          boxShadow: "3px 3px 0 var(--ink, #14110F)",
          padding: "6px 14px",
          cursor: busy ? "default" : "pointer",
          opacity: busy || !text.trim() ? 0.6 : 1,
        }}
      >
        {busy ? "Reading..." : "Compile it"}
      </button>

      {error && (
        <div
          style={{
            marginTop: "8px",
            fontFamily: "var(--font-data, ui-monospace, monospace)",
            fontSize: "12px",
            color: "var(--web-red, #B31E28)",
          }}
        >
          {error}
        </div>
      )}

      {proposal && (
        <div
          style={{
            marginTop: "8px",
            border: "2px solid var(--ink, #14110F)",
            background: "var(--newsprint, #EDE6D6)",
            padding: "8px",
          }}
        >
          <div
            style={{
              fontFamily: "var(--font-data, ui-monospace, monospace)",
              fontSize: "12px",
              color: "var(--ink, #14110F)",
            }}
          >
            {proposal.restated}
          </div>

          {proposal.kind ? (
            <div style={{ marginTop: "6px", display: "flex", gap: "8px" }}>
              <button
                onClick={confirm}
                style={{
                  fontFamily: "var(--font-display, Anton, sans-serif)",
                  textTransform: "uppercase",
                  fontSize: "12px",
                  background: "var(--web-blue, #1D3F8C)",
                  color: "#fff",
                  border: "2px solid var(--ink, #14110F)",
                  padding: "4px 10px",
                  cursor: "pointer",
                }}
              >
                Confirm
              </button>
              <button
                onClick={() => setProposal(null)}
                style={{
                  fontFamily: "var(--font-display, Anton, sans-serif)",
                  textTransform: "uppercase",
                  fontSize: "12px",
                  background: "transparent",
                  color: "var(--ink, #14110F)",
                  border: "2px solid var(--ink, #14110F)",
                  padding: "4px 10px",
                  cursor: "pointer",
                }}
              >
                Cancel
              </button>
            </div>
          ) : (
            <button
              onClick={() => setProposal(null)}
              style={{
                marginTop: "6px",
                fontFamily: "var(--font-display, Anton, sans-serif)",
                textTransform: "uppercase",
                fontSize: "12px",
                background: "transparent",
                color: "var(--ink, #14110F)",
                border: "2px solid var(--ink, #14110F)",
                padding: "4px 10px",
                cursor: "pointer",
              }}
            >
              Dismiss
            </button>
          )}
        </div>
      )}
    </div>
  );
}
