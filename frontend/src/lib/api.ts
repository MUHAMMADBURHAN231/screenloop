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
  roles: Array<{
    title: string;
    company: string;
    duration: string;
    highlights: string[];
  }>;
  skills: string[];
  education: string;
  years_exp: number;
  gaps: string[];
  raw_flags: string[];
}

export interface AgentTrace {
  agent: string;
  prompt: string;
  response_raw: string;
  parsed: unknown | null;
  error?: string;
}

export interface CandidateResult {
  candidate_id: string;
  filename: string;
  raw_text: string;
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
  timestamp: number;
}

export interface ScreeningRun {
  run_id: string;
  job_description: string;
  requirements: string[];
  requirements_trace?: AgentTrace | null;
  stage: string;
  candidates: CandidateResult[];
  events: ProgressEvent[];
  completed_at?: number | null;
  error?: string;
}

export interface OutreachDraft {
  candidate_id: string;
  candidate_name: string;
  subject: string;
  body: string;
}

export interface RunSummary {
  run_id: string;
  created_at: number | null;
  completed_at: number | null;
  candidate_count: number;
  rescued_count: number;
  top_candidate: string | null;
  top_score: number | null;
}

async function readJson<T>(response: Response, fallback: string): Promise<T> {
  const data = await response.json().catch(() => null);
  if (!response.ok) {
    const detail = data?.detail;
    const message = Array.isArray(detail)
      ? detail.map((item) => item.msg).join("; ")
      : detail;
    throw new Error(message || response.statusText || fallback);
  }
  return data as T;
}

export async function fetchHealth() {
  const res = await fetch(`${API_BASE}/health`);
  return readJson<{ status: string; model: string; demo_mode: boolean }>(
    res,
    "Backend health check failed",
  );
}

export async function fetchSampleJd() {
  const res = await fetch(`${API_BASE}/api/sample/jd`);
  return readJson<{ job_description: string; requirements: string[] }>(
    res,
    "Failed to load sample job description",
  );
}

export async function createRun(
  jobDescription: string,
  files: File[],
  useSample: boolean,
  requirements: string[] = [],
) {
  const form = new FormData();
  form.append("job_description", jobDescription);
  form.append("use_sample", useSample ? "true" : "false");
  if (requirements.length > 0) {
    form.append("requirements", JSON.stringify(requirements));
  }
  files.forEach((f) => form.append("files", f));
  const res = await fetch(`${API_BASE}/api/runs`, { method: "POST", body: form });
  return readJson<{ run_id: string; candidate_count: number }>(
    res,
    "Failed to create run",
  );
}

export async function fetchRun(runId: string): Promise<ScreeningRun> {
  const res = await fetch(`${API_BASE}/api/runs/${runId}`);
  return readJson<ScreeningRun>(res, "Failed to load screening run");
}

export function subscribeToEvents(
  runId: string,
  onEvent: (event: ProgressEvent) => void,
  onDisconnect: () => void,
) {
  const source = new EventSource(`${API_BASE}/api/runs/${runId}/events`);
  source.onmessage = (e) => {
    try {
      const data = JSON.parse(e.data);
      onEvent(data);
      if (data.stage === "complete" || data.stage === "failed") {
        source.close();
      }
    } catch {
      onDisconnect();
      source.close();
    }
  };
  source.onerror = () => {
    onDisconnect();
    source.close();
  };
  return source;
}

export async function previewRequirements(
  jobDescription: string,
): Promise<{ requirements: string[]; source?: string }> {
  const res = await fetch(`${API_BASE}/api/requirements/preview`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ job_description: jobDescription }),
  });
  const data = await readJson<{ requirements: string[]; source?: string }>(
    res,
    "Failed to extract requirements",
  );
  return data;
}

export async function fetchRunHistory(): Promise<RunSummary[]> {
  const res = await fetch(`${API_BASE}/api/runs`);
  return readJson<RunSummary[]>(res, "Failed to load run history");
}

export async function draftOutreach(runId: string, candidateIds: string[]): Promise<OutreachDraft[]> {
  const res = await fetch(`${API_BASE}/api/runs/${runId}/outreach`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ candidate_ids: candidateIds }),
  });
  return readJson<OutreachDraft[]>(res, "Failed to draft outreach");
}

export async function exportMarkdown(runId: string): Promise<string> {
  const res = await fetch(`${API_BASE}/api/runs/${runId}/export/markdown`);
  const data = await readJson<{ markdown: string }>(
    res,
    "Failed to export Markdown",
  );
  return data.markdown;
}

export async function exportJson(runId: string) {
  const res = await fetch(`${API_BASE}/api/runs/${runId}/export/json`);
  return readJson<ScreeningRun>(res, "Failed to export JSON");
}
