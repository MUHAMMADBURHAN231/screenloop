const API_BASE = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

export interface RequirementScore {
  requirement: string;
  met: "yes" | "partial" | "no";
  evidence_quote: string;
  weight: number;
  note: string;
}

export interface EvaluationResult {
  requirements: RequirementScore[];
  score_0_100: number;
  verdict_line: string;
  red_flags: string[];
}

export interface AdvocateResult {
  case_for: string;
  strength: "weak" | "moderate" | "strong";
  overlooked_evidence: string[];
  recommend_second_look: boolean;
}

export interface ParsedProfile {
  name: string;
  skills: string[];
  years_exp: number;
}

export interface AgentTrace {
  agent: string;
  prompt: string;
  response_raw: string;
  error?: string;
}

export interface CandidateResult {
  candidate_id: string;
  filename: string;
  status: string;
  parsed: ParsedProfile | null;
  evaluation: EvaluationResult | null;
  evaluation_before_rescore: EvaluationResult | null;
  advocate: AdvocateResult | null;
  final_score: number;
  rank: number | null;
  second_look: boolean;
  traces: AgentTrace[];
  error?: string;
}

export interface ProgressEvent {
  stage: string;
  message: string;
  candidate_id?: string;
  progress: number;
}

export interface ScreeningRun {
  run_id: string;
  job_description: string;
  requirements: string[];
  stage: string;
  candidates: CandidateResult[];
  events: ProgressEvent[];
  completed_at?: string;
  error?: string;
}

export interface OutreachDraft {
  candidate_id: string;
  candidate_name: string;
  subject: string;
  body: string;
}

export async function fetchHealth() {
  const res = await fetch(`${API_BASE}/health`);
  return res.json();
}

export async function fetchSampleJd() {
  const res = await fetch(`${API_BASE}/api/sample/jd`);
  return res.json();
}

export async function createRun(jobDescription: string, files: File[], useSample: boolean) {
  const form = new FormData();
  form.append("job_description", jobDescription);
  form.append("use_sample", useSample ? "true" : "false");
  files.forEach((f) => form.append("files", f));
  const res = await fetch(`${API_BASE}/api/runs`, { method: "POST", body: form });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(err.detail || "Failed to create run");
  }
  return res.json();
}

export async function fetchRun(runId: string): Promise<ScreeningRun> {
  const res = await fetch(`${API_BASE}/api/runs/${runId}`);
  if (!res.ok) throw new Error("Run not found");
  return res.json();
}

export function subscribeToEvents(runId: string, onEvent: (event: ProgressEvent) => void) {
  const source = new EventSource(`${API_BASE}/api/runs/${runId}/events`);
  source.onmessage = (e) => {
    try {
      const data = JSON.parse(e.data);
      onEvent(data);
      if (data.stage === "complete" || data.message === "done") {
        source.close();
      }
    } catch {
      /* heartbeat */
    }
  };
  source.onerror = () => source.close();
  return source;
}

export async function draftOutreach(runId: string, candidateIds: string[]): Promise<OutreachDraft[]> {
  const res = await fetch(`${API_BASE}/api/runs/${runId}/outreach`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ candidate_ids: candidateIds }),
  });
  return res.json();
}

export async function exportMarkdown(runId: string): Promise<string> {
  const res = await fetch(`${API_BASE}/api/runs/${runId}/export/markdown`);
  const data = await res.json();
  return data.markdown;
}

export async function exportJson(runId: string) {
  const res = await fetch(`${API_BASE}/api/runs/${runId}/export/json`);
  return res.json();
}
