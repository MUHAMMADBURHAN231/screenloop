"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import {
  CandidateResult,
  createRun,
  draftOutreach,
  exportJson,
  exportMarkdown,
  fetchHealth,
  fetchRun,
  fetchRunHistory,
  fetchSampleJd,
  OutreachDraft,
  previewRequirements,
  ProgressEvent,
  RunSummary,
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
  const [outreachLoading, setOutreachLoading] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [stage, setStage] = useState("idle");
  const [backendUp, setBackendUp] = useState<boolean | null>(null);
  const [demoMode, setDemoMode] = useState(false);
  const [transportNotice, setTransportNotice] = useState<string | null>(null);
  const [requirements, setRequirements] = useState<string[]>([]);
  const [newRequirement, setNewRequirement] = useState("");
  const [extracting, setExtracting] = useState(false);
  const [requirementsSource, setRequirementsSource] = useState<string | null>(null);
  const [history, setHistory] = useState<RunSummary[]>([]);
  const pollRef = useRef<ReturnType<typeof setTimeout> | null>(null);
  const eventSourceRef = useRef<EventSource | null>(null);
  const activeRunRef = useRef<string | null>(null);

  const connectBackend = useCallback(async () => {
    try {
      const health = await fetchHealth();
      setDemoMode(Boolean(health.demo_mode));
      setBackendUp(true);
    } catch {
      setBackendUp(false);
      return;
    }
    try {
      const data = await fetchSampleJd();
      setJd((prev) => prev || data.job_description);
      setRequirements((prev) => {
        if (prev.length > 0) return prev;
        setRequirementsSource("heuristic");
        return data.requirements;
      });
    } catch {
      setError("Backend is online, but the sample job description could not be loaded.");
    }
    try {
      setHistory(await fetchRunHistory());
    } catch {
      /* history is optional — never block the main flow */
    }
  }, []);

  useEffect(() => {
    connectBackend();
    return () => {
      if (pollRef.current) clearTimeout(pollRef.current);
      eventSourceRef.current?.close();
    };
  }, [connectBackend]);

  const stopPolling = () => {
    if (pollRef.current) {
      clearTimeout(pollRef.current);
      pollRef.current = null;
    }
  };

  const stopEventStream = () => {
    eventSourceRef.current?.close();
    eventSourceRef.current = null;
  };

  const handleScreen = async () => {
    if (!jd.trim()) {
      setError("Paste a job description first (or use the pre-loaded sample).");
      return;
    }
    if (requirements.length === 0) {
      setError("Add at least one requirement in step 2 — that's what candidates are scored against.");
      return;
    }
    const useSample = files.length === 0;
    setError(null);
    setLoading(true);
    setEvents([]);
    setRun(null);
    setSelected(null);
    setOutreach(null);
    setShortlist(new Set());
    setStage("parsing");
    setTransportNotice(null);

    try {
      const { run_id } = await createRun(jd, files, useSample, requirements);
      setRunId(run_id);
      activeRunRef.current = run_id;
      stopEventStream();
      eventSourceRef.current = subscribeToEvents(
        run_id,
        (event) => {
          if (activeRunRef.current !== run_id) return;
          setEvents((prev) => [...prev, event]);
          if (event.stage) setStage(event.stage);
        },
        () => {
          if (activeRunRef.current === run_id) {
            setTransportNotice("Live updates disconnected; status polling continues.");
          }
        },
      );
      stopPolling();
      let failures = 0;
      const poll = async () => {
        if (activeRunRef.current !== run_id) return;
        try {
          const data = await fetchRun(run_id);
          failures = 0;
          setRun(data);
          if (data.error || data.stage === "failed") {
            stopPolling();
            stopEventStream();
            setLoading(false);
            setStage("idle");
            setError(data.error || "Screening failed. Please try again.");
          } else if (data.completed_at || data.stage === "complete") {
            stopPolling();
            stopEventStream();
            setLoading(false);
            setStage("complete");
            setTransportNotice(null);
            fetchRunHistory().then(setHistory).catch(() => {});
          } else {
            pollRef.current = setTimeout(poll, 1500);
          }
        } catch (pollError) {
          failures += 1;
          if (failures >= 4) {
            stopPolling();
            stopEventStream();
            setLoading(false);
            setError(
              pollError instanceof Error
                ? pollError.message
                : "Lost contact with the backend while screening.",
            );
          } else {
            pollRef.current = setTimeout(poll, 1500);
          }
        }
      };
      pollRef.current = setTimeout(poll, 0);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Screening failed");
      setLoading(false);
      setStage("idle");
    }
  };

  const addRequirement = () => {
    const value = newRequirement.trim();
    if (!value || requirements.includes(value)) return;
    setRequirements((prev) => [...prev, value]);
    setNewRequirement("");
  };

  const removeRequirement = (index: number) => {
    setRequirements((prev) => prev.filter((_, i) => i !== index));
  };

  const reExtractRequirements = async () => {
    if (!jd.trim()) return;
    setExtracting(true);
    try {
      const data = await previewRequirements(jd);
      setRequirements(data.requirements);
      setRequirementsSource(data.source || "structured");
    } catch {
      setError("Could not extract requirements from the job description.");
    } finally {
      setExtracting(false);
    }
  };

  const loadHistoricalRun = async (id: string) => {
    setError(null);
    try {
      const data = await fetchRun(id);
      stopPolling();
      stopEventStream();
      activeRunRef.current = id;
      setRunId(id);
      setRun(data);
      setJd(data.job_description);
      setRequirements(data.requirements);
      setEvents([]);
      setSelected(null);
      setOutreach(null);
      setShortlist(new Set());
      setLoading(false);
      setStage("complete");
    } catch {
      setError("Could not load that run.");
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
    setOutreachLoading(true);
    try {
      const drafts = await draftOutreach(runId, Array.from(shortlist));
      setOutreach(drafts);
    } catch {
      setError("Failed to draft outreach. Please try again.");
    } finally {
      setOutreachLoading(false);
    }
  };

  const handleExport = async (format: "json" | "markdown") => {
    if (!runId) return;
    try {
      if (format === "markdown") {
        const md = await exportMarkdown(runId);
        downloadFile("screenloop-report.md", md);
      } else {
        const data = await exportJson(runId);
        downloadFile("screenloop-report.json", JSON.stringify(data, null, 2));
      }
    } catch (exportError) {
      setError(
        exportError instanceof Error ? exportError.message : "Export failed.",
      );
    }
  };

  const ranked = run?.candidates
    .filter((c) => c.status === "complete" && c.rank)
    .sort((a, b) => (a.rank || 99) - (b.rank || 99)) || [];
  const reviewRequired =
    run?.candidates.filter((c) =>
      ["needs_manual_review", "failed"].includes(c.status),
    ) || [];
  const previousRanks = getPreviousRanks(run?.candidates || []);

  return (
    <div style={{ maxWidth: 1200, margin: "0 auto", padding: "24px 32px" }}>
      <header style={{ marginBottom: 24, display: "flex", alignItems: "baseline", gap: 12, flexWrap: "wrap" }}>
        <h1 style={{ fontSize: 31, fontWeight: 700, letterSpacing: "-0.02em" }}>
          ScreenLoop
        </h1>
        <p style={{ color: "var(--text-secondary)" }}>
          Screen resumes with three AI agents — every score backed by evidence.
        </p>
        {demoMode && (
          <div>
            <span className="pill" style={{ background: "#fef9c3", color: "#854d0e" }}>
              Deterministic sample mode — no GPT calls
            </span>
            <p style={{ fontSize: 13, color: "var(--text-muted)", marginTop: 4 }}>
              Job description and requirements are locked to the bundled sample in demo mode.
              Add an OpenAI key to screen your own JD live.
            </p>
          </div>
        )}
      </header>

      {backendUp === false && (
        <div
          role="alert"
          className="card"
          style={{ background: "#fffbeb", borderColor: "#fde68a" }}
        >
          <strong>Backend not reachable.</strong>{" "}
          <span style={{ color: "var(--text-secondary)" }}>
            Start it with <code>./run.ps1</code> (or{" "}
            <code>python -m uvicorn backend.main:app --port 8000</code>), then
          </span>{" "}
          <button className="btn-secondary" onClick={connectBackend} type="button">
            Retry connection
          </button>
        </div>
      )}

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

      {transportNotice && (
        <div aria-live="polite" className="transport-notice">
          {transportNotice}
        </div>
      )}

      <section className="card">
        <h2 style={{ fontSize: 18, fontWeight: 600, marginBottom: 12, display: "flex", alignItems: "center" }}>
          <span className="step-label">1</span> Job description
        </h2>
        <textarea
          value={jd}
          onChange={(e) => setJd(e.target.value)}
          placeholder="Paste the job description here — the sample loads automatically when the backend is running."
          aria-label="Job description"
          disabled={demoMode}
        />

        <h2 style={{ fontSize: 18, fontWeight: 600, margin: "20px 0 4px", display: "flex", alignItems: "center" }}>
          <span className="step-label">2</span> Requirements the AI scores against
        </h2>
        <p style={{ fontSize: 13, color: "var(--text-muted)", marginBottom: 12 }}>
          Extracted from the job description — remove, edit, or add your own before
          screening. Every candidate is scored requirement by requirement, with evidence.
          {requirementsSource && (
            <>
              {" "}
              Source:{" "}
              <code>
                {requirementsSource === "fallback"
                  ? "heuristic fallback"
                  : requirementsSource === "heuristic"
                    ? "sample heuristic"
                    : requirementsSource === "mock"
                      ? "deterministic mock"
                      : "GPT-5.6 structured"}
              </code>
            </>
          )}
        </p>
        <div style={{ display: "flex", flexWrap: "wrap", gap: 8, marginBottom: 12 }}>
          {requirements.map((req, i) => (
            <span key={`${req}-${i}`} className="req-chip">
              {req}
              <button
                type="button"
                aria-label={`Remove requirement: ${req}`}
                onClick={() => removeRequirement(i)}
                disabled={demoMode}
              >
                ×
              </button>
            </span>
          ))}
          {requirements.length === 0 && (
            <span style={{ fontSize: 13, color: "var(--text-muted)" }}>
              No requirements yet — add one below or extract them from the job description.
            </span>
          )}
        </div>
        <div style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
          <input
            type="text"
            className="req-input"
            value={newRequirement}
            onChange={(e) => setNewRequirement(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === "Enter") {
                e.preventDefault();
                addRequirement();
              }
            }}
            placeholder="Add a requirement, e.g. '3+ years Greenhouse experience'"
            aria-label="Add a requirement"
            disabled={demoMode}
          />
          <button
            className="btn-secondary"
            onClick={addRequirement}
            type="button"
            disabled={demoMode}
          >
            Add
          </button>
          <button
            className="btn-secondary"
            onClick={reExtractRequirements}
            disabled={extracting || !jd.trim() || demoMode}
            type="button"
          >
            {extracting ? "Extracting…" : "Re-extract from JD"}
          </button>
        </div>

        <h2 style={{ fontSize: 18, fontWeight: 600, margin: "20px 0 12px", display: "flex", alignItems: "center" }}>
          <span className="step-label">3</span> Resumes
        </h2>
        <label className="upload-area">
          <input
            type="file"
            multiple
            accept=".pdf,.txt"
            onChange={(e) => setFiles(Array.from(e.target.files || []))}
            aria-label="Upload resumes"
            className="visually-hidden-input"
            disabled={demoMode}
          />
          {files.length > 0 ? (
            <span>
              <strong>{files.length} file{files.length > 1 ? "s" : ""} selected</strong>
              <span style={{ color: "var(--text-secondary)" }}>
                {" "}— {files.map((f) => f.name).slice(0, 3).join(", ")}
                {files.length > 3 ? "…" : ""}
              </span>
            </span>
          ) : demoMode ? (
            <span style={{ color: "var(--text-secondary)" }}>
              Demo mode uses the 15 bundled sample resumes. Add an OpenAI key to
              .env to upload your own.
            </span>
          ) : (
            <span style={{ color: "var(--text-secondary)" }}>
              <strong style={{ color: "var(--text-primary)" }}>Click to upload</strong>{" "}
              PDF or TXT resumes — or leave empty to use the 15 bundled samples.
            </span>
          )}
        </label>
        {files.length > 0 && (
          <button
            className="btn-secondary"
            style={{ marginTop: 8 }}
            onClick={() => setFiles([])}
            type="button"
          >
            Clear files — use samples instead
          </button>
        )}

        <div style={{ marginTop: 20 }}>
          <button
            className="btn-primary"
            onClick={handleScreen}
            disabled={loading || backendUp === false}
            type="button"
            style={{ fontSize: 16, padding: "12px 24px" }}
          >
            {loading
              ? "Screening…"
              : files.length > 0
                ? `Screen ${files.length} resume${files.length > 1 ? "s" : ""}`
                : "Screen 15 sample resumes"}
          </button>
        </div>
      </section>

      {(loading || events.length > 0) && (
        <PipelineView stage={stage} events={events} run={run} loading={loading} />
      )}

      {run && ranked.length > 0 && (
        <>
          {stage === "complete" && <RunSummaryStrip candidates={ranked} />}
          {run.requirements_trace && (
            <section className="card" style={{ marginBottom: 16 }}>
              <h2 style={{ fontSize: 16, fontWeight: 600, marginBottom: 8 }}>
                JD requirement extraction
              </h2>
              <p style={{ fontSize: 13, color: "var(--text-secondary)", marginBottom: 8 }}>
                Preprocessing for the three screening agents
                {typeof run.requirements_trace.parsed === "object" &&
                run.requirements_trace.parsed &&
                "source" in (run.requirements_trace.parsed as Record<string, unknown>)
                  ? ` — source: ${(run.requirements_trace.parsed as { source?: string }).source}`
                  : ""}
                {run.requirements_trace.error ? " (model failed; heuristic fallback used)" : ""}.
              </p>
              <details className="audit-details">
                <summary>View extraction prompt and response</summary>
                {run.requirements_trace.error && (
                  <div className="trace-error">{run.requirements_trace.error}</div>
                )}
                <h4>Prompt</h4>
                <pre>{run.requirements_trace.prompt || "No prompt captured."}</pre>
                <h4>Raw response</h4>
                <pre>{run.requirements_trace.response_raw || "No response captured."}</pre>
                <h4>Parsed output</h4>
                <pre>
                  {run.requirements_trace.parsed
                    ? JSON.stringify(run.requirements_trace.parsed, null, 2)
                    : "No parsed output."}
                </pre>
              </details>
            </section>
          )}
          <ResultsTable
            candidates={ranked}
            selected={selected}
            shortlist={shortlist}
            previousRanks={previousRanks}
            onSelect={setSelected}
            onToggleShortlist={toggleShortlist}
          />

          <div style={{ display: "flex", gap: 8, marginTop: 16, flexWrap: "wrap", alignItems: "center" }}>
            <button
              className="btn-primary"
              onClick={handleOutreach}
              disabled={shortlist.size === 0 || outreachLoading}
              type="button"
            >
              {outreachLoading
                ? "Drafting…"
                : `Draft outreach (${shortlist.size})`}
            </button>
            {shortlist.size === 0 && (
              <span style={{ fontSize: 13, color: "var(--text-muted)" }}>
                Tick candidates in the Shortlist column to draft outreach emails.
              </span>
            )}
            <button className="btn-secondary" onClick={() => handleExport("markdown")} type="button">
              Export Markdown
            </button>
            <button className="btn-secondary" onClick={() => handleExport("json")} type="button">
              Export JSON
            </button>
          </div>
        </>
      )}

      {reviewRequired.length > 0 && (
        <section className="card review-card">
          <h2 style={{ fontSize: 18, fontWeight: 600 }}>Requires manual review</h2>
          <p style={{ color: "var(--text-secondary)", margin: "4px 0 12px" }}>
            These candidates were not ranked because an agent result failed validation.
          </p>
          {reviewRequired.map((candidate) => (
            <button
              className="review-row"
              key={candidate.candidate_id}
              onClick={() => setSelected(candidate)}
              type="button"
            >
              <strong>{candidate.parsed?.name || candidate.filename}</strong>
              <span>{candidate.error || candidate.status}</span>
            </button>
          ))}
        </section>
      )}

      {history.length > 0 && !loading && (
        <section className="card" style={{ marginTop: 24 }}>
          <h2 style={{ fontSize: 18, fontWeight: 600, marginBottom: 4 }}>Screening history</h2>
          <p style={{ fontSize: 13, color: "var(--text-muted)", marginBottom: 12 }}>
            Every run is saved with its full agent traces — reopen any past screening to
            re-audit its decisions.
          </p>
          {history.slice(0, 5).map((h) => (
            <button
              key={h.run_id}
              type="button"
              className="history-row"
              onClick={() => loadHistoricalRun(h.run_id)}
            >
              <span>
                <strong>
                  {h.created_at
                    ? new Date(h.created_at * 1000).toLocaleString()
                    : h.run_id}
                </strong>{" "}
                — {h.candidate_count} candidates
                {h.rescued_count > 0 ? `, ${h.rescued_count} rescued` : ""}
              </span>
              <span style={{ color: "var(--text-secondary)" }}>
                Top: {h.top_candidate ?? "—"}
                {h.top_score != null ? ` (${h.top_score})` : ""}
              </span>
            </button>
          ))}
        </section>
      )}

      {selected && (
        <AuditPanel
          candidate={selected}
          previousRank={previousRanks.get(selected.candidate_id)}
          onClose={() => setSelected(null)}
        />
      )}
      {outreach && <OutreachModal drafts={outreach} onClose={() => setOutreach(null)} />}
    </div>
  );
}

function getPreviousRanks(candidates: CandidateResult[]): Map<string, number> {
  const sorted = [...candidates]
    .filter((candidate) => candidate.evaluation)
    .sort((a, b) => {
      const aScore = a.evaluation_before_rescore?.score_0_100 ?? a.final_score;
      const bScore = b.evaluation_before_rescore?.score_0_100 ?? b.final_score;
      return bScore - aScore || a.candidate_id.localeCompare(b.candidate_id);
    });
  return new Map(sorted.map((candidate, index) => [candidate.candidate_id, index + 1]));
}

function computeProgress(stage: string, run: ScreeningRun | null): number {
  if (stage === "complete") return 100;
  const total = run?.candidates.length || 0;
  const evaluated = run?.candidates.filter((c) => c.evaluation).length || 0;
  if (stage === "ranking") return 90;
  if (stage === "advocating") return 75;
  if (total > 0) return 10 + Math.round((evaluated / total) * 60);
  return 10;
}

function PipelineView({
  stage,
  events,
  run,
  loading,
}: {
  stage: string;
  events: ProgressEvent[];
  run: ScreeningRun | null;
  loading: boolean;
}) {
  const stageIdx = STAGES.indexOf(stage);
  const pct = computeProgress(stage, run);
  const lastMessage = events.length > 0 ? events[events.length - 1].message : "Starting…";

  return (
    <section className="card">
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "baseline", marginBottom: 12 }}>
        <h2 style={{ fontSize: 18, fontWeight: 600 }}>Agent pipeline</h2>
        <span style={{ fontSize: 14, color: "var(--text-secondary)" }}>
          {loading ? `${pct}%` : "Done"}
        </span>
      </div>
      <div className="progress-track" style={{ marginBottom: 16 }}>
        <div className="progress-fill" style={{ width: `${pct}%` }} />
      </div>
      <div style={{ display: "flex", gap: 16, marginBottom: 12, flexWrap: "wrap" }}>
        {[
          ["Parser", "Reads each resume into a structured profile"],
          ["Evaluator", "Scores it against the job requirements with evidence"],
          ["Advocate", "Argues for overlooked candidates — strong cases get re-scored"],
        ].map(([agent, desc], i) => (
          <div
            key={agent}
            style={{
              flex: "1 1 180px",
              padding: 12,
              borderRadius: "var(--radius)",
              border: "1px solid",
              background: stageIdx >= i ? "#f0fdfa" : "var(--bg)",
              borderColor: stageIdx >= i ? "var(--accent)" : "var(--border)",
            }}
          >
            <div style={{ fontWeight: 600, fontSize: 14 }}>
              {stageIdx > i || stage === "complete" ? "✓ " : ""}{agent}
            </div>
            <div style={{ fontSize: 12, color: "var(--text-muted)", marginTop: 4 }}>{desc}</div>
          </div>
        ))}
      </div>
      <div style={{ fontSize: 13, color: "var(--text-secondary)", fontFamily: "monospace" }}>
        {lastMessage}
      </div>
    </section>
  );
}

function RunSummaryStrip({ candidates }: { candidates: CandidateResult[] }) {
  const rescued = candidates.filter((c) => c.second_look && c.evaluation_before_rescore);
  const avg = Math.round(
    candidates.reduce((sum, c) => sum + c.final_score, 0) / Math.max(candidates.length, 1),
  );
  const biggestSave = rescued.reduce<CandidateResult | null>((best, c) => {
    const gain = c.final_score - (c.evaluation_before_rescore?.score_0_100 ?? c.final_score);
    const bestGain = best
      ? best.final_score - (best.evaluation_before_rescore?.score_0_100 ?? best.final_score)
      : -1;
    return gain > bestGain ? c : best;
  }, null);
  const biggestGain = biggestSave
    ? biggestSave.final_score - (biggestSave.evaluation_before_rescore?.score_0_100 ?? 0)
    : 0;

  const stats: Array<[string, string]> = [
    ["Screened", String(candidates.length)],
    ["Average score", `${avg}/100`],
    ["Advocate rescues", String(rescued.length)],
  ];
  if (biggestSave) {
    stats.push([
      "Biggest save",
      `${biggestSave.parsed?.name || biggestSave.filename} +${biggestGain}`,
    ]);
  }

  return (
    <div style={{ display: "flex", gap: 16, marginBottom: 24, flexWrap: "wrap" }}>
      {stats.map(([label, value]) => (
        <div key={label} className="stat-card">
          <div style={{ fontSize: 12, color: "var(--text-muted)", textTransform: "uppercase", letterSpacing: "0.04em" }}>
            {label}
          </div>
          <div style={{ fontSize: 22, fontWeight: 700, marginTop: 2 }}>{value}</div>
        </div>
      ))}
    </div>
  );
}

function scoreBadgeColors(score: number): { background: string; color: string } {
  if (score >= 75) return { background: "#dcfce7", color: "#166534" };
  if (score >= 55) return { background: "#fef9c3", color: "#854d0e" };
  return { background: "#fee2e2", color: "#991b1b" };
}

function ResultsTable({
  candidates,
  selected,
  shortlist,
  previousRanks,
  onSelect,
  onToggleShortlist,
}: {
  candidates: CandidateResult[];
  selected: CandidateResult | null;
  shortlist: Set<string>;
  previousRanks: Map<string, number>;
  onSelect: (c: CandidateResult) => void;
  onToggleShortlist: (id: string) => void;
}) {
  return (
    <section className="card" style={{ marginBottom: 0 }}>
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "baseline", marginBottom: 16, flexWrap: "wrap", gap: 8 }}>
        <h2 style={{ fontSize: 18, fontWeight: 600 }}>Ranked results</h2>
        <span style={{ fontSize: 13, color: "var(--text-muted)" }}>
          Click any row to see the evidence behind its score.
        </span>
      </div>
      <div style={{ overflowX: "auto" }}>
        <table style={{ width: "100%", borderCollapse: "collapse", fontSize: 14 }}>
          <thead>
            <tr style={{ borderBottom: "1px solid var(--border)", textAlign: "left" }}>
              <th style={{ padding: "8px 12px" }}>Rank</th>
              <th style={{ padding: "8px 12px" }}>Name</th>
              <th style={{ padding: "8px 12px" }}>Score</th>
              <th style={{ padding: "8px 12px" }}>Verdict</th>
              <th style={{ padding: "8px 12px" }}>Advocate</th>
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
                  onKeyDown={(event) => {
                    if (event.key === "Enter" || event.key === " ") {
                      event.preventDefault();
                      onSelect(c);
                    }
                  }}
                  tabIndex={0}
                  style={{
                    borderBottom: "1px solid var(--border)",
                    cursor: "pointer",
                    background: isSelected ? "#f0fdfa" : "transparent",
                  }}
                >
                  <td style={{ padding: "8px 12px" }}>{c.rank}</td>
                  <td style={{ padding: "8px 12px", fontWeight: 500 }}>{name}</td>
                  <td style={{ padding: "8px 12px" }}>
                    <span className="score-badge" style={scoreBadgeColors(c.final_score)}>
                      {c.final_score}
                    </span>
                    {c.evaluation_before_rescore && (
                      <span style={{ color: "var(--success)", fontSize: 12, marginLeft: 6 }}>
                        was {c.evaluation_before_rescore.score_0_100}
                      </span>
                    )}
                  </td>
                  <td style={{ padding: "8px 12px", color: "var(--text-secondary)" }}>
                    {c.evaluation?.verdict_line || "—"}
                  </td>
                  <td style={{ padding: "8px 12px" }}>
                    {c.second_look ? (
                      <>
                        <span className="pill" style={{ background: "#ccfbf1", color: "#115e59" }}>
                          Rescued
                        </span>
                        <div style={{ fontSize: 12, color: "var(--text-secondary)", marginTop: 4 }}>
                          #{previousRanks.get(c.candidate_id)} → #{c.rank}
                        </div>
                      </>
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
      </div>
    </section>
  );
}

function normalizeEvidence(value: string): string {
  return value
    .normalize("NFKC")
    .toLocaleLowerCase()
    .replace(/[—–]/g, "-")
    .replace(/[“”]/g, '"')
    .replace(/\s+/g, " ")
    .trim();
}

function evidenceIsGrounded(candidate: CandidateResult, quote: string): boolean {
  return (
    quote.toLocaleLowerCase() !== "not found" &&
    normalizeEvidence(candidate.raw_text).includes(normalizeEvidence(quote))
  );
}

function AuditPanel({
  candidate,
  previousRank,
  onClose,
}: {
  candidate: CandidateResult;
  previousRank?: number;
  onClose: () => void;
}) {
  const name = candidate.parsed?.name || candidate.filename;
  const closeRef = useRef<HTMLButtonElement>(null);

  useEffect(() => {
    closeRef.current?.focus();
    const handleEscape = (event: KeyboardEvent) => {
      if (event.key === "Escape") onClose();
    };
    window.addEventListener("keydown", handleEscape);
    return () => window.removeEventListener("keydown", handleEscape);
  }, [onClose]);

  return (
    <div
      role="dialog"
      aria-modal="true"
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
        <button ref={closeRef} className="btn-secondary" onClick={onClose} type="button" aria-label="Close">
          Close
        </button>
      </div>

      <div style={{ marginBottom: 16 }}>
        <div style={{ fontSize: 25, fontWeight: 700 }}>
          {candidate.rank ? `${candidate.final_score}/100` : "Manual review"}
        </div>
        <div style={{ color: "var(--text-secondary)" }}>{candidate.evaluation?.verdict_line}</div>
        {candidate.error && (
          <div className="trace-error" style={{ marginTop: 8 }}>{candidate.error}</div>
        )}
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
          <strong>Advocate rescue</strong>
          <div style={{ fontSize: 14, marginTop: 4 }}>
            Score: {candidate.evaluation_before_rescore.score_0_100} → {candidate.final_score}
          </div>
          {previousRank && candidate.rank && (
            <div style={{ fontSize: 14, marginTop: 4 }}>
              Rank: #{previousRank} → #{candidate.rank}
            </div>
          )}
          {candidate.advocate && (
            <>
              <p style={{ fontSize: 14, marginTop: 8 }}>{candidate.advocate.case_for}</p>
              <ul style={{ fontSize: 13, paddingLeft: 20, marginTop: 8 }}>
                {candidate.advocate.overlooked_evidence.map((quote) => (
                  <li key={quote}>&ldquo;{quote}&rdquo;</li>
                ))}
              </ul>
            </>
          )}
        </div>
      )}

      <h3 style={{ fontSize: 16, fontWeight: 600, marginBottom: 8 }}>Requirement evidence</h3>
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
          <div
            className={
              evidenceIsGrounded(candidate, req.evidence_quote)
                ? "evidence-verified"
                : "evidence-missing"
            }
          >
            {evidenceIsGrounded(candidate, req.evidence_quote)
              ? "Verified in original resume"
              : req.evidence_quote.toLocaleLowerCase() === "not found"
                ? "No resume evidence supplied"
                : "Quote not found verbatim"}
          </div>
          <div style={{ fontSize: 13 }}>{req.note}</div>
        </div>
      ))}

      {candidate.evaluation?.red_flags && candidate.evaluation.red_flags.length > 0 && (
        <>
          <h3 style={{ fontSize: 16, fontWeight: 600, marginTop: 16, marginBottom: 8 }}>
            Red flags
          </h3>
          <ul style={{ fontSize: 14, color: "var(--destructive)", paddingLeft: 20 }}>
            {candidate.evaluation.red_flags.map((f, i) => (
              <li key={i}>{f}</li>
            ))}
          </ul>
        </>
      )}

      <details className="audit-details">
        <summary>Original resume</summary>
        <pre>{candidate.raw_text}</pre>
      </details>

      <h3 style={{ fontSize: 16, fontWeight: 600, marginTop: 16, marginBottom: 8 }}>
        Complete agent trace
      </h3>
      {candidate.traces.map((trace, index) => (
        <details className="audit-details" key={`${trace.agent}-${index}`}>
          <summary>
            {index + 1}. {trace.agent}{trace.error ? " — failed" : ""}
          </summary>
          {trace.error && <div className="trace-error">{trace.error}</div>}
          <h4>Prompt</h4>
          <pre>{trace.prompt || "No prompt captured."}</pre>
          <h4>Raw response</h4>
          <pre>{trace.response_raw || "No response captured."}</pre>
          <h4>Parsed output</h4>
          <pre>
            {trace.parsed ? JSON.stringify(trace.parsed, null, 2) : "No parsed output."}
          </pre>
        </details>
      ))}
    </div>
  );
}

function OutreachModal({ drafts, onClose }: { drafts: OutreachDraft[]; onClose: () => void }) {
  const closeRef = useRef<HTMLButtonElement>(null);
  const [copiedId, setCopiedId] = useState<string | null>(null);

  const copyDraft = async (draft: OutreachDraft) => {
    try {
      await navigator.clipboard.writeText(`Subject: ${draft.subject}\n\n${draft.body}`);
      setCopiedId(draft.candidate_id);
      setTimeout(() => setCopiedId(null), 2000);
    } catch {
      /* clipboard unavailable (http/permissions) — button simply stays unchanged */
    }
  };

  useEffect(() => {
    closeRef.current?.focus();
    const handleEscape = (event: KeyboardEvent) => {
      if (event.key === "Escape") onClose();
    };
    window.addEventListener("keydown", handleEscape);
    return () => window.removeEventListener("keydown", handleEscape);
  }, [onClose]);

  return (
    <div
      role="dialog"
      aria-modal="true"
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
          <h2 style={{ fontSize: 20, fontWeight: 600 }}>Outreach drafts</h2>
          <button ref={closeRef} className="btn-secondary" onClick={onClose} type="button">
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
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: 8 }}>
              <div style={{ fontWeight: 600 }}>{d.candidate_name}</div>
              <button
                className="btn-secondary"
                type="button"
                onClick={() => copyDraft(d)}
                aria-label={`Copy outreach email for ${d.candidate_name}`}
              >
                {copiedId === d.candidate_id ? "Copied ✓" : "Copy email"}
              </button>
            </div>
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
