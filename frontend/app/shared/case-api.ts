import type {
  CaseEvidenceResponse,
  CaseListResponse,
  CaseRecord,
  ChecklistResult,
  Citation,
  DossierGenerateResponse,
  LocalCorpusItem,
  SearchResult,
  SourceDetail,
} from "./case-types";

async function readErrorDetail(response: Response): Promise<string> {
  const contentType = response.headers.get("content-type") ?? "";

  if (contentType.includes("application/json")) {
    const payload = await response.json().catch(() => null) as { detail?: unknown } | null;
    if (typeof payload?.detail === "string" && payload.detail.trim()) {
      return payload.detail.trim();
    }
  }

  const detail = await response.text();
  return detail || `Request failed with status ${response.status}`;
}

export function getApiBaseUrl(): string {
  if (process.env.NEXT_PUBLIC_API_BASE_URL) {
    return process.env.NEXT_PUBLIC_API_BASE_URL;
  }

  if (typeof window !== "undefined") {
    return `${window.location.protocol}//${window.location.hostname}:8000`;
  }

  return "http://127.0.0.1:8000";
}

export async function apiFetch<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${getApiBaseUrl()}${path}`, {
    ...init,
    headers: {
      "Content-Type": "application/json",
      ...(init?.headers ?? {}),
    },
    cache: "no-store",
  });

  if (!response.ok) {
    throw new Error(await readErrorDetail(response));
  }

  return response.json() as Promise<T>;
}

export async function uploadCaseEvidence(
  caseId: string,
  params: { file: File; description: string; evidenceType: string },
): Promise<CaseEvidenceResponse> {
  const body = new FormData();
  body.append("evidence_type", params.evidenceType);
  if (params.description.trim()) {
    body.append("description", params.description.trim());
  }
  body.append("file", params.file);

  const response = await fetch(`${getApiBaseUrl()}/cases/${caseId}/evidence`, {
    method: "POST",
    body,
  });

  if (!response.ok) {
    throw new Error(await readErrorDetail(response));
  }

  return response.json() as Promise<CaseEvidenceResponse>;
}

export async function downloadBinary(path: string, fallbackFileName: string) {
  const response = await fetch(`${getApiBaseUrl()}${path}`);
  if (!response.ok) {
    throw new Error(await readErrorDetail(response));
  }
  const blob = await response.blob();
  const objectUrl = URL.createObjectURL(blob);
  const anchor = document.createElement("a");
  anchor.href = objectUrl;
  anchor.download = fallbackFileName;
  document.body.appendChild(anchor);
  anchor.click();
  anchor.remove();
  URL.revokeObjectURL(objectUrl);
}

export async function prepareKnowledgeBase(): Promise<{ localCorpus: LocalCorpusItem[]; sources: SourceDetail[] }> {
  const [localCorpus, sources] = await Promise.all([
    apiFetch<LocalCorpusItem[]>("/kb/local-corpus"),
    apiFetch<SourceDetail[]>("/kb/sources"),
  ]);

  if (sources.length > 0 || localCorpus.length === 0) {
    return { localCorpus, sources };
  }

  await apiFetch<{ scheduled: number; processed: number; skipped: number; failed: number }>("/kb/import-local", {
    method: "POST",
    body: JSON.stringify({
      directory: "KB/",
      files: localCorpus.map((item) => item.file_name),
      reindex_existing: false,
      authority_filter: null,
      document_type_filter: null,
    }),
  });

  return {
    localCorpus,
    sources: await apiFetch<SourceDetail[]>("/kb/sources"),
  };
}

export async function fetchCase(caseId: string): Promise<CaseRecord> {
  return apiFetch<CaseRecord>(`/cases/${caseId}`);
}

export async function fetchCases(query: string, status: string): Promise<CaseListResponse> {
  const params = new URLSearchParams();
  if (query.trim()) {
    params.set("q", query.trim());
  }
  if (status.trim()) {
    params.set("status", status.trim());
  }
  return apiFetch<CaseListResponse>(`/cases${params.size ? `?${params.toString()}` : ""}`);
}

export async function fetchCaseEvidence(caseId: string): Promise<CaseEvidenceResponse[]> {
  return apiFetch<CaseEvidenceResponse[]>(`/cases/${caseId}/evidence`);
}

export async function evaluateChecklist(caseId: string): Promise<ChecklistResult> {
  return apiFetch<ChecklistResult>(`/cases/${caseId}/checklist/evaluate`, { method: "POST" });
}

export async function searchLegalSupport(payload: {
  query: string;
  top_k: number;
  authority: string | null;
  document_type: string | null;
  stage: string | null;
  required_for: string | null;
}): Promise<{ results: SearchResult[]; citations: Citation[] }> {
  const [results, citations] = await Promise.all([
    apiFetch<SearchResult[]>("/search-kb", { method: "POST", body: JSON.stringify(payload) }),
    apiFetch<Citation[]>("/cite-kb", { method: "POST", body: JSON.stringify(payload) }),
  ]);
  return { results, citations };
}

export async function generateDossier(caseId: string): Promise<DossierGenerateResponse> {
  return apiFetch<DossierGenerateResponse>(`/cases/${caseId}/dossier/generate`, { method: "POST" });
}