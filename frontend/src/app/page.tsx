"use client";

import { useCallback, useEffect, useState } from "react";
import {
  CandidateResult,
  createRun,
  draftOutreach,
  exportJson,
  exportMarkdown,
  fetchRun,
  fetchSampleJd,
  OutreachDraft,
  ProgressEvent,
  ScreeningRun,
  subscribeToEvents,
} from "@/lib/api";

const STAGES = ["parsing", "evaluating", "advocating", "ranking", "complete"];

export default function Home() {
  const [jd, setJd] = useState("");
  const [files, setFiles] = useState<File[]>([]);
  const [runId, setRunId] = useState<string | null>(null);
  const [run, setRun] = useState<ScreeningRun | null>(null);
  const [events, setEvents] = useState<ProgressEvent[]>([]);
  const [selected, setSelected] = useState<CandidateResult | null>(null);
  const [shortlist, setShortlist] = useState<Set<string>>(new Set());
  const [outreach, setOutreach] = useState<OutreachDraft[] | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [stage, setStage] = useState("idle");

  const loadSampleJd = useCallback(async () => {
    try {
      const data = await fetchSampleJd();
      setJd(data.job_description);
    } catch {
      setError("Failed to load sample JD. Is the backend running?");
    }
  }, []);

  useEffect(() => {
    loadSampleJd();
  }, [loadSampleJd]);

  const refreshRun = useCallback(async (id: string) => {
    const data = await fetchRun(id);
    setRun(data);
    return data;
  }, []);

  const handleScreen = async (useSample: boolean) => {
    if (!jd.trim()) {
      setError("Paste a job description or load the sample.");
      return;
    }
    setError(null);
    setLoading(true);
    setEvents([]);
    setRun(null);
    setSelected(null);
    setOutreach(null);
    setStage("parsing");

    try {
      const { run_id } = await createRun(jd, files, useSample);
      setRunId(run_id);
      subscribeToEvents(run_id, (event) => {
        setEvents((prev) => [...prev, event]);
        if (event.stage) setStage(event.stage);
      });
      const poll = setInterval(async () => {
        const data = await refreshRun(run_id);
        if (data.completed_at || data.stage === "complete") {
          clearInterval(poll);
          setLoading(false);
          setStage("complete");
        }
      }, 2000);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Screening failed");
      setLoading(false);
    }
  };

  const toggleShortlist = (id: string) => {
    setShortlist((prev) => {
      const next = new Set(prev);
      if (next.has(id)) next.delete(id);
      else next.add(id);
      return next;
    });
  };

  const handleOutreach = async () => {
    if (!runId || shortlist.size === 0) return;
    const drafts = await draftOutreach(runId, Array.from(shortlist));
    setOutreach(drafts);
  };

  const handleExport = async (format: "json" | "markdown") => {
    if (!runId) return;
    if (format === "markdown") {
      const md = await exportMarkdown(runId);
      downloadFile("screenloop-report.md", md);
    } else {
      const data = await exportJson(runId);
      downloadFile("screenloop-report.json", JSON.stringify(data, null, 2));
    }
  };

  const ranked = run?.candidates
    .filter((c) => c.rank)
    .sort((a, b) => (a.rank || 99) - (b.rank || 99)) || [];

  return (
    <div style={{ maxWidth: 1200, margin: "0 auto", padding: "24px 32px" }}>
      <header style={{ marginBottom: 32 }}>
        <h1 style={{ fontSize: 31, fontWeight: 700, letterSpacing: "-0.02em" }}>
          ScreenLoop
        </h1>
        <p style={{ color: "var(--text-secondary)", marginTop: 4 }}>
          Explainable multi-agent resume screener — every decision is auditable.
        </p>
      </header>

      {error && (
        <div
          role="alert"
          style={{
            background: "#fef2f2",
            border: "1px solid #fecaca",
            color: "var(--destructive)",
            padding: 12,
            borderRadius: "var(--radius)",
            marginBottom: 16,
          }}
        >
          {error}
        </div>
      )}

      <section
        style={{
          background: "var(--surface)",
          border: "1px solid var(--border)",
          borderRadius: "var(--radius)",
          padding: 24,
          marginBottom: 24,
        }}
      >
        <h2 style={{ fontSize: 20, fontWeight: 600, marginBottom: 16 }}>
          Job Description
        </h2>
        <textarea
          value={jd}
          onChange={(e) => setJd(e.target.value)}
          placeholder="Paste job description here..."
          aria-label="Job description"
        />
        <div style={{ display: "flex", gap: 8, marginTop: 16, flexWrap: "wrap" }}>
          <button className="btn-secondary" onClick={loadSampleJd} type="button">
            Load sample JD
          </button>
          <label style={{ display: "flex", alignItems: "center", gap: 8 }}>
            <input
              type="file"
              multiple
              accept=".pdf,.txt"
              onChange={(e) => setFiles(Array.from(e.target.files || []))}
              aria-label="Upload resumes"
            />
            {files.length > 0 && (
              <span style={{ fontSize: 14, color: "var(--text-secondary)" }}>
                {files.length} file(s)
              </span>
            )}
          </label>
          <button
            className="btn-primary"
            onClick={() => handleScreen(false)}
            disabled={loading}
            type="button"
          >
            Screen candidates
          </button>
          <button
            className="btn-primary"
            onClick={() => handleScreen(true)}
            disabled={loading}
            type="button"
          >
            Load 15 sample resumes &amp; screen
          </button>
        </div>
      </section>

      {(loading || events.length > 0) && (
        <PipelineView stage={stage} events={events} />
      )}

      {run && ranked.length > 0 && (
        <>
          <ResultsTable
            candidates={ranked}
            selected={selected}
            shortlist={shortlist}
            onSelect={setSelected}
            onToggleShortlist={toggleShortlist}
          />

          <div style={{ display: "flex", gap: 8, marginTop: 16, flexWrap: "wrap" }}>
            <button
              className="btn-primary"
              onClick={handleOutreach}
              disabled={shortlist.size === 0}
              type="button"
            >
              Draft outreach ({shortlist.size})
            </button>
            <button className="btn-secondary" onClick={() => handleExport("markdown")} type="button">
              Export Markdown
            </button>
            <button className="btn-secondary" onClick={() => handleExport("json")} type="button">
              Export JSON
            </button>
          </div>
        </>
      )}

      {selected && <AuditPanel candidate={selected} onClose={() => setSelected(null)} />}
      {outreach && <OutreachModal drafts={outreach} onClose={() => setOutreach(null)} />}
    </div>
  );
}

function PipelineView({ stage, events }: { stage: string; events: ProgressEvent[] }) {
  const stageIdx = STAGES.indexOf(stage);

  return (
    <section
      style={{
        background: "var(--surface)",
        border: "1px solid var(--border)",
        borderRadius: "var(--radius)",
        padding: 24,
        marginBottom: 24,
      }}
    >
      <h2 style={{ fontSize: 20, fontWeight: 600, marginBottom: 16 }}>
        Agent Pipeline
      </h2>
      <div style={{ display: "flex", gap: 16, marginBottom: 16 }}>
        {["PARSER", "EVALUATOR", "ADVOCATE"].map((agent, i) => (
          <div
            key={agent}
            style={{
              flex: 1,
              padding: 12,
              borderRadius: "var(--radius)",
              border: "1px solid var(--border)",
              background: stageIdx >= i ? "#f0fdfa" : "var(--bg)",
              borderColor: stageIdx >= i ? "var(--accent)" : "var(--border)",
            }}
          >
            <div style={{ fontWeight: 600, fontSize: 14 }}>Agent {i + 1}: {agent}</div>
            <div style={{ fontSize: 12, color: "var(--text-muted)", marginTop: 4 }}>
              {i === 0 && "Extract structured profile"}
              {i === 1 && "Score against requirements"}
              {i === 2 && "Argue for false negatives"}
            </div>
          </div>
        ))}
      </div>
      <div
        style={{
          maxHeight: 120,
          overflow: "auto",
          fontSize: 13,
          color: "var(--text-secondary)",
          fontFamily: "monospace",
        }}
      >
        {events.slice(-8).map((e, i) => (
          <div key={i}>[{e.stage}] {e.message}</div>
        ))}
      </div>
    </section>
  );
}

function ResultsTable({
  candidates,
  selected,
  shortlist,
  onSelect,
  onToggleShortlist,
}: {
  candidates: CandidateResult[];
  selected: CandidateResult | null;
  shortlist: Set<string>;
  onSelect: (c: CandidateResult) => void;
  onToggleShortlist: (id: string) => void;
}) {
  return (
    <section
      style={{
        background: "var(--surface)",
        border: "1px solid var(--border)",
        borderRadius: "var(--radius)",
        padding: 24,
      }}
    >
      <h2 style={{ fontSize: 20, fontWeight: 600, marginBottom: 16 }}>
        Ranked Results
      </h2>
      <table style={{ width: "100%", borderCollapse: "collapse", fontSize: 14 }}>
        <thead>
          <tr style={{ borderBottom: "1px solid var(--border)", textAlign: "left" }}>
            <th style={{ padding: "8px 12px" }}>Rank</th>
            <th style={{ padding: "8px 12px" }}>Name</th>
            <th style={{ padding: "8px 12px" }}>Score</th>
            <th style={{ padding: "8px 12px" }}>Verdict</th>
            <th style={{ padding: "8px 12px" }}>2nd Look</th>
            <th style={{ padding: "8px 12px" }}>Shortlist</th>
          </tr>
        </thead>
        <tbody>
          {candidates.map((c) => {
            const name = c.parsed?.name || c.filename;
            const isSelected = selected?.candidate_id === c.candidate_id;
            return (
              <tr
                key={c.candidate_id}
                onClick={() => onSelect(c)}
                style={{
                  borderBottom: "1px solid var(--border)",
                  cursor: "pointer",
                  background: isSelected ? "#f0fdfa" : "transparent",
                }}
              >
                <td style={{ padding: "8px 12px" }}>{c.rank}</td>
                <td style={{ padding: "8px 12px", fontWeight: 500 }}>{name}</td>
                <td style={{ padding: "8px 12px" }}>
                  {c.final_score}
                  {c.evaluation_before_rescore && (
                    <span style={{ color: "var(--success)", fontSize: 12, marginLeft: 4 }}>
                      ({c.evaluation_before_rescore.score_0_100}→{c.final_score})
                    </span>
                  )}
                </td>
                <td style={{ padding: "8px 12px", color: "var(--text-secondary)" }}>
                  {c.evaluation?.verdict_line || "—"}
                </td>
                <td style={{ padding: "8px 12px" }}>
                  {c.second_look ? (
                    <span style={{ color: "var(--accent)", fontWeight: 600 }}>Rescued</span>
                  ) : "—"}
                </td>
                <td style={{ padding: "8px 12px" }} onClick={(e) => e.stopPropagation()}>
                  <input
                    type="checkbox"
                    checked={shortlist.has(c.candidate_id)}
                    onChange={() => onToggleShortlist(c.candidate_id)}
                    aria-label={`Shortlist ${name}`}
                  />
                </td>
              </tr>
            );
          })}
        </tbody>
      </table>
    </section>
  );
}

function AuditPanel({ candidate, onClose }: { candidate: CandidateResult; onClose: () => void }) {
  const name = candidate.parsed?.name || candidate.filename;

  return (
    <div
      role="dialog"
      aria-label={`Audit panel for ${name}`}
      style={{
        position: "fixed",
        top: 0,
        right: 0,
        width: "min(480px, 100vw)",
        height: "100vh",
        background: "var(--surface)",
        borderLeft: "1px solid var(--border)",
        padding: 24,
        overflow: "auto",
        boxShadow: "-4px 0 24px rgba(0,0,0,0.08)",
        zIndex: 100,
      }}
    >
      <div style={{ display: "flex", justifyContent: "space-between", marginBottom: 16 }}>
        <h2 style={{ fontSize: 20, fontWeight: 600 }}>{name}</h2>
        <button className="btn-secondary" onClick={onClose} type="button" aria-label="Close">
          Close
        </button>
      </div>

      <div style={{ marginBottom: 16 }}>
        <div style={{ fontSize: 25, fontWeight: 700 }}>{candidate.final_score}/100</div>
        <div style={{ color: "var(--text-secondary)" }}>{candidate.evaluation?.verdict_line}</div>
      </div>

      {candidate.evaluation_before_rescore && (
        <div
          style={{
            background: "#f0fdfa",
            border: "1px solid var(--accent)",
            borderRadius: "var(--radius)",
            padding: 12,
            marginBottom: 16,
          }}
        >
          <strong>Advocate Rescue</strong>
          <div style={{ fontSize: 14, marginTop: 4 }}>
            Score: {candidate.evaluation_before_rescore.score_0_100} → {candidate.final_score}
          </div>
          {candidate.advocate && (
            <p style={{ fontSize: 14, marginTop: 8 }}>{candidate.advocate.case_for}</p>
          )}
        </div>
      )}

      <h3 style={{ fontSize: 16, fontWeight: 600, marginBottom: 8 }}>Requirement Evidence</h3>
      {candidate.evaluation?.requirements.map((req, i) => (
        <div
          key={i}
          style={{
            border: "1px solid var(--border)",
            borderRadius: "var(--radius)",
            padding: 12,
            marginBottom: 8,
          }}
        >
          <div style={{ fontWeight: 500, fontSize: 14 }}>{req.requirement}</div>
          <div style={{ fontSize: 12, marginTop: 4 }}>
            <span
              style={{
                padding: "2px 6px",
                borderRadius: 4,
                background:
                  req.met === "yes" ? "#dcfce7" : req.met === "partial" ? "#fef9c3" : "#fee2e2",
              }}
            >
              {req.met}
            </span>
            <span style={{ marginLeft: 8, color: "var(--text-muted)" }}>
              weight: {req.weight}
            </span>
          </div>
          <blockquote
            style={{
              fontSize: 13,
              color: "var(--text-secondary)",
              borderLeft: "3px solid var(--border)",
              paddingLeft: 8,
              margin: "8px 0",
            }}
          >
            &ldquo;{req.evidence_quote}&rdquo;
          </blockquote>
          <div style={{ fontSize: 13 }}>{req.note}</div>
        </div>
      ))}

      {candidate.evaluation?.red_flags && candidate.evaluation.red_flags.length > 0 && (
        <>
          <h3 style={{ fontSize: 16, fontWeight: 600, marginTop: 16, marginBottom: 8 }}>
            Red Flags
          </h3>
          <ul style={{ fontSize: 14, color: "var(--destructive)", paddingLeft: 20 }}>
            {candidate.evaluation.red_flags.map((f, i) => (
              <li key={i}>{f}</li>
            ))}
          </ul>
        </>
      )}
    </div>
  );
}

function OutreachModal({ drafts, onClose }: { drafts: OutreachDraft[]; onClose: () => void }) {
  return (
    <div
      role="dialog"
      aria-label="Outreach drafts"
      style={{
        position: "fixed",
        inset: 0,
        background: "rgba(0,0,0,0.4)",
        display: "flex",
        alignItems: "center",
        justifyContent: "center",
        zIndex: 200,
        padding: 24,
      }}
      onClick={onClose}
    >
      <div
        style={{
          background: "var(--surface)",
          borderRadius: "var(--radius)",
          padding: 24,
          maxWidth: 600,
          width: "100%",
          maxHeight: "80vh",
          overflow: "auto",
        }}
        onClick={(e) => e.stopPropagation()}
      >
        <div style={{ display: "flex", justifyContent: "space-between", marginBottom: 16 }}>
          <h2 style={{ fontSize: 20, fontWeight: 600 }}>Outreach Drafts</h2>
          <button className="btn-secondary" onClick={onClose} type="button">
            Close
          </button>
        </div>
        {drafts.map((d) => (
          <div
            key={d.candidate_id}
            style={{
              border: "1px solid var(--border)",
              borderRadius: "var(--radius)",
              padding: 16,
              marginBottom: 12,
            }}
          >
            <div style={{ fontWeight: 600 }}>{d.candidate_name}</div>
            <div style={{ fontSize: 14, color: "var(--text-secondary)", marginTop: 4 }}>
              Subject: {d.subject}
            </div>
            <pre
              style={{
                fontSize: 13,
                whiteSpace: "pre-wrap",
                marginTop: 8,
                fontFamily: "inherit",
              }}
            >
              {d.body}
            </pre>
          </div>
        ))}
      </div>
    </div>
  );
}

function downloadFile(filename: string, content: string) {
  const blob = new Blob([content], { type: "text/plain" });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  a.click();
  URL.revokeObjectURL(url);
}
