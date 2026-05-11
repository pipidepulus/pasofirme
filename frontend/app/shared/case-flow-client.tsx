"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useMemo, useState } from "react";

import {
  apiFetch,
  downloadBinary,
  evaluateChecklist,
  fetchCase,
  fetchCaseEvidence,
  generateDossier,
  prepareKnowledgeBase,
  searchLegalSupport,
  uploadCaseEvidence,
} from "./case-api";
import { clearDraftState, defaultDraftState, loadDraftState, saveDraftState } from "./case-draft-store";
import type { CaseEvidenceResponse, CaseRecord, ChecklistResult, ClaimantRole, DraftState, PartyIdentity, PartyDocumentType } from "./case-types";
import { WorkflowTraceDetails } from "./workflow-trace-details";

const STEP_PATHS = ["paso-1", "paso-2", "paso-3", "paso-4", "paso-5", "resultado"] as const;

const CLAIMANT_ROLE_OPTIONS: Array<{ value: ClaimantRole; label: string }> = [
  { value: "madre_cuidadora", label: "Madre cuidadora" },
  { value: "padre_cuidador", label: "Padre cuidador" },
  { value: "familiar_cuidador", label: "Familiar cuidador" },
];

const STAGE_OPTIONS = [
  { value: "pre_demanda", label: "Aún no he presentado la demanda" },
  { value: "demanda", label: "Ya estoy preparando la demanda judicial" },
];

const REQUIRED_FOR_OPTIONS = [
  { value: "verificacion", label: "Revisar si mi caso ya tiene lo básico para avanzar" },
  { value: "demanda", label: "Preparar un borrador de demanda judicial" },
  { value: "medida_provisional", label: "Revisar si debo pedir una medida provisional" },
];

const DOCUMENT_TYPE_OPTIONS: Array<{ value: PartyDocumentType; label: string }> = [
  { value: "registro_civil", label: "Registro civil" },
  { value: "tarjeta_identidad", label: "Tarjeta de identidad" },
  { value: "cedula_ciudadania", label: "Cédula de ciudadanía" },
  { value: "cedula_extranjeria", label: "Cédula de extranjería" },
  { value: "pasaporte", label: "Pasaporte" },
  { value: "otro", label: "Otro" },
];

const EVIDENCE_LABELS: Record<string, string> = {
  civil_registry: "Registro civil",
  identity_document: "Documento de identidad",
  respondent_reference: "Soporte del demandado",
  expense_support: "Soporte de gasto",
  income_support: "Soporte de ingreso",
  pdf_document: "PDF documental",
  image_document: "Imagen documental",
  audio_whatsapp: "Audio de mensajería",
  audio_case_narration: "Audio del caso",
  chat_capture: "Captura de chat",
  free_text: "Texto libre",
};

function mapGoal(requiredFor: string): "judicial_demand" | "draft_review" | "provisional_measure" {
  if (requiredFor === "demanda") {
    return "judicial_demand";
  }
  if (requiredFor === "medida_provisional") {
    return "provisional_measure";
  }
  return "draft_review";
}

function normalizePreview(value: string | null | undefined, fallback: string): string {
  const text = value?.trim();
  if (!text) {
    return fallback;
  }
  return text.length > 240 ? `${text.slice(0, 240).trim()}...` : text;
}

function trimPartyData(value: PartyIdentity): Omit<PartyIdentity, "document_type"> & { document_type: PartyDocumentType | null } {
  return {
    full_name: value.full_name.trim(),
    document_type: value.document_type || null,
    document_number: value.document_number.trim(),
    relationship_to_child: value.relationship_to_child.trim(),
    contact_phone: value.contact_phone.trim(),
    contact_email: value.contact_email.trim(),
    address: value.address.trim(),
    notes: value.notes.trim(),
  };
}

function buildPartySummary(value: PartyIdentity, fallback: string): string {
  const parts = [value.full_name.trim(), value.document_number.trim(), value.relationship_to_child.trim(), value.notes.trim()].filter(Boolean);
  if (parts.length === 0) {
    return fallback;
  }
  return parts.join(" · ");
}

function validatePasoTres(draft: DraftState) {
  if (!draft.respondentData.full_name.trim()) {
    throw new Error("Escribe al menos el nombre de la parte obligada antes de seguir.");
  }
  if (!draft.claimSummary.trim()) {
    throw new Error("Resume qué se reclama antes de seguir.");
  }
}

function formatEvidenceLabel(value: string): string {
  return EVIDENCE_LABELS[value] ?? value.replaceAll("_", " ");
}

function toDraftParty(value: CaseRecord["child_data"] | CaseRecord["caregiver_data"] | CaseRecord["respondent_data"]): PartyIdentity {
  return {
    full_name: value?.full_name ?? "",
    document_type: value?.document_type ?? "",
    document_number: value?.document_number ?? "",
    relationship_to_child: value?.relationship_to_child ?? "",
    contact_phone: value?.contact_phone ?? "",
    contact_email: value?.contact_email ?? "",
    address: value?.address ?? "",
    notes: value?.notes ?? "",
  };
}

function syncDraftWithCase(current: DraftState, caseRecord: CaseRecord): DraftState {
  return {
    ...current,
    caseRecord,
    childData: caseRecord.child_data ? toDraftParty(caseRecord.child_data) : current.childData,
    caregiverData: caseRecord.caregiver_data ? toDraftParty(caseRecord.caregiver_data) : current.caregiverData,
    respondentData: caseRecord.respondent_data ? toDraftParty(caseRecord.respondent_data) : current.respondentData,
    childSummary: caseRecord.child_summary ?? current.childSummary,
    caregiverSummary: caseRecord.caregiver_summary ?? current.caregiverSummary,
    respondentSummary: caseRecord.respondent_summary ?? current.respondentSummary,
    claimSummary: caseRecord.claim_summary ?? current.claimSummary,
  };
}

export function CaseFlowClient({ step }: { step: (typeof STEP_PATHS)[number] }) {
  const router = useRouter();
  const [draft, setDraft] = useState<DraftState>(() => loadDraftState());
  const [audioFile, setAudioFile] = useState<File | null>(null);
  const [civilRegistryFile, setCivilRegistryFile] = useState<File | null>(null);
  const [claimantIdentityFile, setClaimantIdentityFile] = useState<File | null>(null);
  const [respondentIdentityFile, setRespondentIdentityFile] = useState<File | null>(null);
  const [expenseSupportFile, setExpenseSupportFile] = useState<File | null>(null);
  const [incomeSupportFile, setIncomeSupportFile] = useState<File | null>(null);
  const [chatCaptureFile, setChatCaptureFile] = useState<File | null>(null);
  const [documentFile, setDocumentFile] = useState<File | null>(null);
  const [statusMessage, setStatusMessage] = useState("Listo para continuar con el caso.");
  const [isBusy, setIsBusy] = useState(false);
  const stepIndex = STEP_PATHS.indexOf(step);

  useEffect(() => {
    saveDraftState(draft);
  }, [draft]);

  useEffect(() => {
    if ((step !== "paso-4" && step !== "paso-5") || !draft.caseRecord?.case_id) {
      return;
    }

    void (async () => {
      try {
        const [evidenceItems, caseRecord] = await Promise.all([
          fetchCaseEvidence(draft.caseRecord!.case_id),
          fetchCase(draft.caseRecord!.case_id),
        ]);
        setDraft((current) => ({
          ...syncDraftWithCase(current, caseRecord),
          evidenceItems,
        }));
      } catch {
        // El wizard sigue siendo usable aunque esta recarga falle.
      }
    })();
  }, [step, draft.caseRecord?.case_id]);

  useEffect(() => {
    if (step !== "paso-5" || !draft.caseRecord?.case_id) {
      return;
    }

    void (async () => {
      try {
        const checklist = await evaluateChecklist(draft.caseRecord!.case_id);
        setDraft((current) => ({ ...current, checklist }));
      } catch {
        // La revisión sigue visible aunque el checklist no se refresque todavía.
      }
    })();
  }, [step, draft.caseRecord?.case_id]);

  const claimantRoleLabel = useMemo(
    () => CLAIMANT_ROLE_OPTIONS.find((item) => item.value === draft.claimantRole)?.label ?? "Solicitante",
    [draft.claimantRole],
  );

  const stageLabel = useMemo(
    () => STAGE_OPTIONS.find((item) => item.value === draft.stage)?.label ?? "Sin etapa",
    [draft.stage],
  );

  const goalLabel = useMemo(
    () => REQUIRED_FOR_OPTIONS.find((item) => item.value === draft.requiredFor)?.label ?? "Sin objetivo",
    [draft.requiredFor],
  );
  const evidenceTraceItems = useMemo(
    () => draft.evidenceItems.filter((item) => item.workflow_trace),
    [draft.evidenceItems],
  );

  function updatePartyField(key: "childData" | "caregiverData" | "respondentData", field: keyof PartyIdentity, value: string) {
    setDraft((current) => ({
      ...current,
      [key]: {
        ...current[key],
        [field]: value,
      },
    }));
  }

  async function ensureCaseForNarrative(): Promise<CaseRecord> {
    if (!draft.narrative.trim()) {
      throw new Error("Antes de seguir, escribe el relato principal del caso.");
    }

    if (draft.caseRecord) {
      const updatedCase = await apiFetch<CaseRecord>(`/cases/${draft.caseRecord.case_id}/intake`, {
        method: "POST",
        body: JSON.stringify({
          narrative_text: draft.narrative.trim(),
          claim_summary: draft.claimSummary.trim() || draft.narrative.trim(),
          goal: mapGoal(draft.requiredFor),
        }),
      });
      const nextDraft = { ...draft, caseRecord: updatedCase };
      saveDraftState(nextDraft);
      setDraft(nextDraft);
      return updatedCase;
    }

    const createdCase = await apiFetch<CaseRecord>("/cases", {
      method: "POST",
      body: JSON.stringify({
        claimant_role: draft.claimantRole,
        narrative_text: draft.narrative.trim(),
        goal: mapGoal(draft.requiredFor),
      }),
    });
    const nextDraft = { ...draft, caseRecord: createdCase };
    saveDraftState(nextDraft);
    setDraft(nextDraft);
    return createdCase;
  }

  async function goNext() {
    setIsBusy(true);
    try {
      if (step === "paso-1") {
        router.push("/casos/nuevo/paso-2");
        return;
      }

      if (step === "paso-2") {
        await ensureCaseForNarrative();
        router.push("/casos/nuevo/paso-3");
        return;
      }

      if (step === "paso-3") {
        validatePasoTres(draft);
        const persistedCase = draft.caseRecord ?? (await ensureCaseForNarrative());

        const updatedCase = await apiFetch<CaseRecord>(`/cases/${persistedCase.case_id}/intake`, {
          method: "POST",
          body: JSON.stringify({
            respondent_data: trimPartyData(draft.respondentData),
            respondent_summary: draft.respondentSummary.trim(),
            claim_summary: draft.claimSummary.trim() || draft.narrative.trim(),
            goal: mapGoal(draft.requiredFor),
          }),
        });

        const nextDraft = syncDraftWithCase(draft, updatedCase);
        saveDraftState(nextDraft);
        setDraft(nextDraft);
        router.push("/casos/nuevo/paso-4");
        return;
      }

      if (step === "paso-4") {
        if (!draft.caseRecord) {
          throw new Error("Primero debes abrir el caso con el relato principal.");
        }

        const uploads: Array<Promise<CaseEvidenceResponse>> = [];

        if (civilRegistryFile) {
          uploads.push(
            uploadCaseEvidence(draft.caseRecord.case_id, {
              file: civilRegistryFile,
              description: "Registro civil del menor",
              evidenceType: "civil_registry",
            }),
          );
        }

        if (claimantIdentityFile) {
          uploads.push(
            uploadCaseEvidence(draft.caseRecord.case_id, {
              file: claimantIdentityFile,
              description: "Documento de identidad de quien solicita",
              evidenceType: "identity_document",
            }),
          );
        }

        if (respondentIdentityFile) {
          uploads.push(
            uploadCaseEvidence(draft.caseRecord.case_id, {
              file: respondentIdentityFile,
              description: "Soporte para individualizar o ubicar a la parte obligada",
              evidenceType: "respondent_reference",
            }),
          );
        }

        if (expenseSupportFile) {
          uploads.push(
            uploadCaseEvidence(draft.caseRecord.case_id, {
              file: expenseSupportFile,
              description: "Soporte de gasto del menor",
              evidenceType: "expense_support",
            }),
          );
        }

        if (incomeSupportFile) {
          uploads.push(
            uploadCaseEvidence(draft.caseRecord.case_id, {
              file: incomeSupportFile,
              description: "Soporte de ingreso o capacidad económica del obligado",
              evidenceType: "income_support",
            }),
          );
        }

        if (audioFile) {
          uploads.push(
            uploadCaseEvidence(draft.caseRecord.case_id, {
              file: audioFile,
              description: "Relato o soporte de audio del caso",
              evidenceType: "audio_case_narration",
            }),
          );
        }

        if (chatCaptureFile) {
          uploads.push(
            uploadCaseEvidence(draft.caseRecord.case_id, {
              file: chatCaptureFile,
              description: "Captura de chat relevante para el caso",
              evidenceType: "chat_capture",
            }),
          );
        }

        if (documentFile) {
          uploads.push(
            uploadCaseEvidence(draft.caseRecord.case_id, {
              file: documentFile,
              description: "Documento o imagen de soporte",
              evidenceType: documentFile.type === "application/pdf" ? "pdf_document" : "image_document",
            }),
          );
        }

        const uploaded = uploads.length > 0 ? await Promise.all(uploads) : [];
        const [evidenceItems, refreshedCase] = await Promise.all([
          fetchCaseEvidence(draft.caseRecord.case_id),
          fetchCase(draft.caseRecord.case_id),
        ]);
        const audioTranscript = uploaded.find((item) => item.transcription_text)?.transcription_text ?? draft.audioTranscript;

        setDraft((current) => ({
          ...syncDraftWithCase(current, refreshedCase),
          audioTranscript,
          evidenceItems,
        }));
        setCivilRegistryFile(null);
        setClaimantIdentityFile(null);
        setRespondentIdentityFile(null);
        setExpenseSupportFile(null);
        setIncomeSupportFile(null);
        setAudioFile(null);
        setChatCaptureFile(null);
        setDocumentFile(null);
        router.push("/casos/nuevo/paso-5");
        return;
      }

      if (step === "paso-5") {
        if (!draft.caseRecord) {
          throw new Error("Primero debes crear el caso antes de generar el resultado.");
        }

        setStatusMessage("Estamos preparando checklist, citas jurídicas y borrador inicial del caso...");
        const effectiveNarrative = [draft.narrative.trim(), draft.audioTranscript.trim()]
          .filter(Boolean)
          .join("\n\nTranscripción de audio:\n");

        await prepareKnowledgeBase();
        const checklist = await evaluateChecklist(draft.caseRecord.case_id);
        const support = await searchLegalSupport({
          query: effectiveNarrative,
          top_k: 5,
          authority: null,
          document_type: null,
          stage: draft.stage,
          required_for: draft.requiredFor === "verificacion" ? null : draft.requiredFor,
        });
        const dossier = await generateDossier(draft.caseRecord.case_id);

        setDraft((current) => ({
          ...current,
          checklist,
          citations: support.citations,
          searchResults: support.results,
          generatedDossier: dossier,
        }));
        router.push("/casos/nuevo/resultado");
      }
    } catch (error) {
      setStatusMessage(error instanceof Error ? error.message : "No se pudo continuar con este paso.");
    } finally {
      setIsBusy(false);
    }
  }

  function goBack() {
    if (stepIndex <= 0) {
      router.push("/");
      return;
    }
    router.push(`/casos/nuevo/${STEP_PATHS[stepIndex - 1]}`);
  }

  async function downloadWord() {
    if (!draft.generatedDossier) {
      return;
    }
    setIsBusy(true);
    try {
      await downloadBinary(draft.generatedDossier.download_path, draft.generatedDossier.file_name);
      setStatusMessage(`Se descargó ${draft.generatedDossier.file_name}.`);
    } catch (error) {
      setStatusMessage(error instanceof Error ? error.message : "No se pudo descargar el Word.");
    } finally {
      setIsBusy(false);
    }
  }

  const headerText = {
    "paso-1": {
      title: "Paso 1 · Inicia el caso",
      description: "Ubica el punto de partida. Aquí solo decides quién presenta la solicitud, en qué etapa estás y qué necesitas resolver.",
    },
    "paso-2": {
      title: "Paso 2 · Cuéntanos qué pasó",
      description: "Escribe el relato del caso en lenguaje simple. Este paso abre el expediente cuando el texto ya está listo.",
    },
    "paso-3": {
      title: "Paso 3 · Declara al demandado y la pretensión",
      description: "La identificación del menor y de quien solicita se extrae de los documentos del siguiente paso. Aquí solo declaras al demandado y qué reclamas.",
    },
    "paso-4": {
      title: "Paso 4 · Sube tus soportes",
      description: "Carga los documentos fuente. Desde aquí se deriva la identificación del menor y de quien solicita, además de los soportes del expediente.",
    },
    "paso-5": {
      title: "Paso 5 · Revisa antes de generar",
      description: "Confirma el caso, mira lo ya cargado y lanza el análisis solo cuando todo tenga sentido para ti.",
    },
    resultado: {
      title: "Resultado del caso",
      description: "Aquí quedan el checklist, las citas jurídicas y el borrador inicial del expediente.",
    },
  }[step];

  if (step === "resultado") {
    return (
      <div className="result-screen">
        <section className="step-hero">
          <div>
            <p className="eyebrow">Resultado del caso</p>
            <strong>{draft.caseRecord?.control_number ?? "Caso sin control visible"}</strong>
            <p>{headerText.description}</p>
          </div>
          <span className="status-pill">{draft.generatedDossier ? "Informe listo" : "Pendiente"}</span>
        </section>

        <section className="summary-bar">
          <div className="result-header">
            <h1>{headerText.title}</h1>
            <p className="hero-copy-text">{statusMessage}</p>
          </div>
          <div className="summary-grid">
            <div className="summary-item">
              <strong>{claimantRoleLabel}</strong>
              <span>Solicitante</span>
            </div>
            <div className="summary-item">
              <strong>{stageLabel}</strong>
              <span>Etapa</span>
            </div>
            <div className="summary-item">
              <strong>{goalLabel}</strong>
              <span>Objetivo</span>
            </div>
            <div className="summary-item">
              <strong>{draft.evidenceItems.length}</strong>
              <span>Anexos procesados</span>
            </div>
          </div>
        </section>

        <section className="result-grid">
          <article className="report-card">
            <div className="result-card-header">
              <strong>Checklist de suficiencia</strong>
              <span className="state-pill">{draft.checklist?.ready_for_draft ? "Listo" : "Con faltantes"}</span>
            </div>
            {draft.checklist ? (
              <ul className="detail-list">
                {(draft.checklist.missing_critical.length > 0
                  ? draft.checklist.missing_critical
                  : ["No aparecieron faltantes críticos en esta revisión."]).map((item) => (
                  <li key={item}>{item}</li>
                ))}
              </ul>
            ) : (
              <p>No hay evaluación disponible todavía.</p>
            )}
          </article>

          <article className="report-card">
            <div className="result-card-header">
              <strong>Borrador y descargas</strong>
              <span className="state-pill">{draft.generatedDossier?.file_name ?? "Pendiente"}</span>
            </div>
            <p>{draft.generatedDossier ? `${draft.generatedDossier.annex_count} anexos y ${draft.generatedDossier.citations_count} citas en el Word.` : "Todavía no se generó el Word."}</p>
            <div className="result-actions">
              <button className="btn-primary" onClick={() => void downloadWord()} disabled={!draft.generatedDossier || isBusy}>
                {isBusy ? "Preparando descarga..." : "Descargar borrador Word"}
              </button>
              {draft.caseRecord ? (
                <Link className="btn-secondary" href={`/casos/${draft.caseRecord.case_id}`}>
                  Abrir detalle del caso
                </Link>
              ) : null}
            </div>
          </article>
        </section>

        <section className="result-grid">
          <article className="report-card">
            <strong>Trazabilidad del checklist</strong>
            <WorkflowTraceDetails
              trace={draft.checklist?.workflow_trace ?? draft.caseRecord?.last_checklist_trace}
              emptyMessage="Aun no hay una corrida de checklist trazable en esta sesion."
            />
          </article>

          <article className="report-card">
            <strong>Trazabilidad del dossier</strong>
            <WorkflowTraceDetails
              trace={draft.generatedDossier?.workflow_trace ?? draft.caseRecord?.last_dossier_trace}
              emptyMessage="Aun no hay una corrida de dossier trazable en esta sesion."
            />
          </article>
        </section>

        <section className="result-grid">
          <article className="report-card">
            <strong>Resumen ejecutivo</strong>
            <p>{normalizePreview(draft.claimSummary || draft.narrative, "Aún no hay resumen del caso.")}</p>
            {draft.audioTranscript ? <p><b>Transcripción útil:</b> {normalizePreview(draft.audioTranscript, draft.audioTranscript)}</p> : null}
          </article>

          <article className="report-card">
            <strong>Citas jurídicas recuperadas</strong>
            {draft.citations.length > 0 ? (
              <div className="card-grid">
                {draft.citations.slice(0, 3).map((citation, index) => (
                  <div key={`${citation.source_url}-${index}`} className="feature-card">
                    <strong>{citation.source_title}</strong>
                    <p className="report-quote">{citation.quote}</p>
                  </div>
                ))}
              </div>
            ) : (
              <p>No quedaron citas guardadas en esta sesión.</p>
            )}
          </article>
        </section>

        <section className="content-panel">
          <p className="eyebrow">Trazabilidad de anexos</p>
          {evidenceTraceItems.length > 0 ? (
            <div className="evidence-grid">
              {evidenceTraceItems.map((item) => (
                <article key={`${item.evidence_id}-trace`} className="evidence-card">
                  <div className="evidence-card-header">
                    <strong>{item.annex_title ?? item.file_name ?? formatEvidenceLabel(item.evidence_type)}</strong>
                    <span className="summary-pill">{formatEvidenceLabel(item.evidence_type)}</span>
                  </div>
                  <WorkflowTraceDetails
                    trace={item.workflow_trace}
                    emptyMessage="Este anexo todavia no tiene una traza visible."
                  />
                </article>
              ))}
            </div>
          ) : (
            <div className="empty-state">
              <strong>No hay trazas de anexos visibles todavia</strong>
              <p>Las trazas aparecen cuando el orquestador procesa un anexo dentro del expediente.</p>
            </div>
          )}
        </section>

        <div className="result-actions">
          <button className="btn-ghost" onClick={() => router.push("/casos/nuevo/paso-5")}>Volver a revisar</button>
          <button
            className="btn-secondary"
            onClick={() => {
              clearDraftState();
              router.push("/casos/nuevo/paso-1");
            }}
          >
            Empezar otro caso
          </button>
        </div>
      </div>
    );
  }

  return (
    <div className="wizard-screen step-shell">
      <section className="step-hero">
        <div>
          <p className="eyebrow">Flujo secuencial real</p>
          <strong>{headerText.title}</strong>
          <p>{headerText.description}</p>
        </div>
        <span className="status-pill">Paso {stepIndex + 1} de 5</span>
      </section>

      {step === "paso-1" ? (
        <section className="step-card step-card-accent step-card-intake">
          <div className="step-header">
            <h1>Ubica el caso antes de seguir</h1>
            <p className="hero-copy-text">No necesitas completar todo aún. Solo define el punto de partida y lo que esperas resolver.</p>
          </div>
          <div className="button-row step-intake-summary">
            <span className="summary-pill">{claimantRoleLabel}</span>
            <span className="summary-pill">{stageLabel}</span>
            <span className="summary-pill">{goalLabel}</span>
          </div>
          <div className="step-intake-grid">
            <div className="step-intake-grid-top">
              <label className="field-stack">
                <span className="field-label">¿Quién presenta la solicitud?</span>
                <select value={draft.claimantRole} onChange={(event) => setDraft((current) => ({ ...current, claimantRole: event.target.value as ClaimantRole }))}>
                  {CLAIMANT_ROLE_OPTIONS.map((option) => (
                    <option key={option.value} value={option.value}>{option.label}</option>
                  ))}
                </select>
              </label>
              <label className="field-stack">
                <span className="field-label">¿En qué momento del proceso estás?</span>
                <select value={draft.stage} onChange={(event) => setDraft((current) => ({ ...current, stage: event.target.value }))}>
                  {STAGE_OPTIONS.map((option) => (
                    <option key={option.value} value={option.value}>{option.label}</option>
                  ))}
                </select>
              </label>
            </div>
            <div className="step-intake-grid-bottom">
              <label className="field-stack">
                <span className="field-label">¿Qué necesitas resolver ahora?</span>
                <select value={draft.requiredFor} onChange={(event) => setDraft((current) => ({ ...current, requiredFor: event.target.value }))}>
                  {REQUIRED_FOR_OPTIONS.map((option) => (
                    <option key={option.value} value={option.value}>{option.label}</option>
                  ))}
                </select>
              </label>
            </div>
          </div>
        </section>
      ) : null}

      {step === "paso-2" ? (
        <section className="step-card">
          <div className="step-header">
            <h1>Relata el caso con tus palabras</h1>
            <p className="hero-copy-text">Cuando este texto esté claro, este paso abre el expediente y te da número de control.</p>
          </div>
          <div className="button-row">
            <span className="summary-pill">{draft.caseRecord?.control_number ?? "El control aparece al guardar este paso"}</span>
          </div>
          <label className="field-stack">
            <span className="field-label">¿Qué pasó, desde cuándo falta el aporte y qué necesita el menor?</span>
            <textarea value={draft.narrative} onChange={(event) => setDraft((current) => ({ ...current, narrative: event.target.value }))} />
            <span className="field-help">No necesitas lenguaje jurídico. Solo claridad y hechos útiles.</span>
          </label>
        </section>
      ) : null}

      {step === "paso-3" ? (
        <section className="step-card">
          <div className="step-header">
            <h1>Declara al demandado y resume lo que reclamas</h1>
            <p className="hero-copy-text">La identificación del menor y de quien solicita ya no se escribe aquí: se infiere del registro civil y del documento de identidad cuando los subes en el paso 4.</p>
          </div>
          <div className="button-row">
            <span className="summary-pill">Control {draft.caseRecord?.control_number ?? "pendiente"}</span>
          </div>
          <div className="card-grid card-grid-2">
            <article className="feature-card">
              <strong>Identidad documental del caso</strong>
              <p>En el siguiente paso el sistema intentará extraer estos datos directamente de los documentos.</p>
              <p>{buildPartySummary(draft.childData, "Menor aún sin extraer de registro civil.")}</p>
              <p>{buildPartySummary(draft.caregiverData, "Solicitante aún sin extraer de documento de identidad.")}</p>
            </article>
            <article className="feature-card">
              <strong>Obligado o demandado</strong>
              <label className="field-stack">
                <span className="field-label">Nombre completo</span>
                <input value={draft.respondentData.full_name} onChange={(event) => updatePartyField("respondentData", "full_name", event.target.value)} />
              </label>
              <label className="field-stack">
                <span className="field-label">Tipo de documento</span>
                <select value={draft.respondentData.document_type} onChange={(event) => updatePartyField("respondentData", "document_type", event.target.value)}>
                  <option value="">Selecciona uno</option>
                  {DOCUMENT_TYPE_OPTIONS.map((option) => (
                    <option key={option.value} value={option.value}>{option.label}</option>
                  ))}
                </select>
              </label>
              <label className="field-stack">
                <span className="field-label">Número de identificación</span>
                <input value={draft.respondentData.document_number} onChange={(event) => updatePartyField("respondentData", "document_number", event.target.value)} />
              </label>
              <label className="field-stack">
                <span className="field-label">Dirección o ubicación conocida</span>
                <input value={draft.respondentData.address} onChange={(event) => updatePartyField("respondentData", "address", event.target.value)} />
              </label>
              <label className="field-stack">
                <span className="field-label">Notas sobre trabajo o capacidad económica</span>
                <textarea value={draft.respondentSummary} onChange={(event) => setDraft((current) => ({ ...current, respondentSummary: event.target.value }))} />
              </label>
            </article>
            <article className="feature-card">
              <strong>Pretensión del expediente</strong>
              <label className="field-stack">
                <span className="field-label">Qué se reclama</span>
                <textarea value={draft.claimSummary} onChange={(event) => setDraft((current) => ({ ...current, claimSummary: event.target.value }))} />
              </label>
              <p>{buildPartySummary(draft.respondentData, "Falta declarar la parte obligada.")}</p>
              <p>El expediente se consolida con documentos fuente; el relato y el audio solo complementan los hechos del caso.</p>
            </article>
          </div>
        </section>
      ) : null}

      {step === "paso-4" ? (
        <section className="step-card">
          <div className="step-header">
            <h1>Sube los soportes en bloques separados</h1>
            <p className="hero-copy-text">Carga primero los documentos críticos y luego los soportes complementarios. Así el checklist puede distinguir faltantes reales.</p>
          </div>
          <div className="button-row">
            <span className="summary-pill">{draft.evidenceItems.length} anexos ya procesados</span>
          </div>
          <div className="evidence-grid">
            <article className="evidence-card">
              <div className="evidence-card-header">
                <strong>Registro civil del menor</strong>
                <span className="summary-pill">Crítico</span>
              </div>
              <p>Sube el registro civil o equivalente. De aquí se intentará extraer automáticamente el nombre e identificación del menor.</p>
              <input type="file" accept="image/*,application/pdf" onChange={(event) => setCivilRegistryFile(event.target.files?.[0] ?? null)} />
            </article>
            <article className="evidence-card">
              <div className="evidence-card-header">
                <strong>Documento de identidad del solicitante</strong>
                <span className="summary-pill">Crítico</span>
              </div>
              <p>Cédula o documento equivalente. El sistema intentará derivar de aquí la identidad de quien solicita.</p>
              <input type="file" accept="image/*,application/pdf" onChange={(event) => setClaimantIdentityFile(event.target.files?.[0] ?? null)} />
            </article>
            <article className="evidence-card">
              <div className="evidence-card-header">
                <strong>Documento del obligado</strong>
                <span className="summary-pill">Útil</span>
              </div>
              <p>Si tienes cédula, certificado laboral, recibo o dato que ayude a individualizarlo, súbelo aquí.</p>
              <input type="file" accept="image/*,application/pdf" onChange={(event) => setRespondentIdentityFile(event.target.files?.[0] ?? null)} />
            </article>
            <article className="evidence-card">
              <div className="evidence-card-header">
                <strong>Soportes de gastos del menor</strong>
                <span className="summary-pill">Recomendado</span>
              </div>
              <p>Recibos, fórmulas, matrículas, transporte, alimentación o salud.</p>
              <input type="file" accept="image/*,application/pdf" onChange={(event) => setExpenseSupportFile(event.target.files?.[0] ?? null)} />
            </article>
            <article className="evidence-card">
              <div className="evidence-card-header">
                <strong>Ingresos o capacidad económica del obligado</strong>
                <span className="summary-pill">Recomendado</span>
              </div>
              <p>Desprendibles, certificados, contratos, extractos o cualquier soporte económico.</p>
              <input type="file" accept="image/*,application/pdf" onChange={(event) => setIncomeSupportFile(event.target.files?.[0] ?? null)} />
            </article>
            <article className="evidence-card">
              <div className="evidence-card-header">
                <strong>Chats y mensajes</strong>
                <span className="summary-pill">Clave</span>
              </div>
              <p>Promesas de pago, excusas, reconocimiento de incumplimiento o discusiones sobre la cuota.</p>
              <input type="file" accept="image/*" onChange={(event) => setChatCaptureFile(event.target.files?.[0] ?? null)} />
            </article>
            <article className="evidence-card">
              <div className="evidence-card-header">
                <strong>Audio o nota de voz</strong>
                <span className="summary-pill">Opcional</span>
              </div>
              <p>Úsalo si te resulta más fácil explicar el caso hablando o si hay mensajes de voz relevantes.</p>
              <input type="file" accept="audio/*" onChange={(event) => setAudioFile(event.target.files?.[0] ?? null)} />
            </article>
            <article className="evidence-card">
              <div className="evidence-card-header">
                <strong>Otros documentos</strong>
                <span className="summary-pill">Complemento</span>
              </div>
              <p>PDF, fotos, historia clínica, constancias, respuestas institucionales u otros soportes.</p>
              <input type="file" accept="image/*,application/pdf" onChange={(event) => setDocumentFile(event.target.files?.[0] ?? null)} />
            </article>
            <article className="evidence-card">
              <div className="evidence-card-header">
                <strong>Ya procesado</strong>
                <span className="summary-pill">{draft.evidenceItems.length}</span>
              </div>
              <p>{draft.evidenceItems.length > 0 ? `${draft.evidenceItems.length} anexo(s) ya quedaron guardados en el caso.` : "Aún no hay anexos procesados para este expediente."}</p>
            </article>
          </div>
        </section>
      ) : null}

      {step === "paso-5" ? (
        <section className="step-card">
          <div className="step-header">
            <h1>Confirma todo antes de generar el informe</h1>
            <p className="hero-copy-text">Aquí revisas personas, faltantes y anexos recuperables antes de generar un borrador que tenga trazabilidad.</p>
          </div>
          <div className="button-row">
            <span className="summary-pill">{claimantRoleLabel}</span>
            <span className="summary-pill">{draft.evidenceItems.length} anexos</span>
            <span className="summary-pill">{draft.caseRecord?.control_number ?? "Sin control visible"}</span>
          </div>
          <div className="card-grid card-grid-2">
            <div className="feature-card">
              <strong>Relato principal</strong>
              <p>{normalizePreview(draft.narrative, "Todavía no hay relato guardado.")}</p>
            </div>
            <div className="feature-card">
              <strong>Resumen del reclamo</strong>
              <p>{normalizePreview(draft.claimSummary, "Todavía no has resumido qué se reclama.")}</p>
            </div>
            <div className="feature-card">
              <strong>Menor y solicitante</strong>
              <p>{normalizePreview(`${buildPartySummary(draft.childData, "")} ${buildPartySummary(draft.caregiverData, "")}`.trim(), "Falta cargar el registro civil y el documento del solicitante para derivar la identificación básica del caso.")}</p>
            </div>
            <div className="feature-card">
              <strong>Anexos disponibles</strong>
              <p>{draft.evidenceItems.length > 0 ? `${draft.evidenceItems.length} soporte(s) ya procesados.` : "No hay anexos procesados todavía."}</p>
            </div>
          </div>
          <div className="card-grid card-grid-2">
            <div className="feature-card">
              <strong>Checklist previo</strong>
              <p>{draft.checklist?.ready_for_draft ? "El expediente ya pasa el mínimo de control." : "Todavía hay faltantes críticos antes del borrador."}</p>
              <p>{draft.checklist?.missing_critical.length ? `Críticos: ${draft.checklist.missing_critical.join(", ")}` : "Críticos: ninguno."}</p>
              <p>{draft.checklist?.missing_recommended.length ? `Recomendados: ${draft.checklist.missing_recommended.join(", ")}` : "Recomendados: ninguno."}</p>
            </div>
            <div className="feature-card">
              <strong>Alertas de consistencia</strong>
              <p>{draft.checklist?.warnings.length ? draft.checklist.warnings.join(" ") : "Sin alertas nuevas en esta revisión."}</p>
            </div>
          </div>
          <div className="evidence-grid">
            {draft.evidenceItems.length > 0 ? draft.evidenceItems.map((item) => (
              <article key={item.evidence_id} className="evidence-card">
                <div className="evidence-card-header">
                  <strong>{item.annex_title ?? item.file_name ?? formatEvidenceLabel(item.evidence_type)}</strong>
                  <span className="summary-pill">{formatEvidenceLabel(item.evidence_type)}</span>
                </div>
                <p>{item.classification_rationale ?? "Sin detalle adicional."}</p>
                <p>{normalizePreview(item.transcription_text ?? item.extracted_text, "Sin texto recuperable visible todavía.")}</p>
                <div className="button-row">
                  {draft.caseRecord ? (
                    <Link className="btn-secondary" href={`/casos/${draft.caseRecord.case_id}/evidencia/${item.evidence_id}`}>
                      Ver detalle
                    </Link>
                  ) : null}
                  {item.original_download_path ? (
                    <button className="btn-ghost" onClick={() => void downloadBinary(item.original_download_path!, item.file_name ?? "evidence.bin")}>
                      Descargar original
                    </button>
                  ) : null}
                  {item.normalized_download_path ? (
                    <button className="btn-ghost" onClick={() => void downloadBinary(item.normalized_download_path!, item.normalized_file_name ?? "audio-normalizado.bin")}>
                      Descargar normalizado
                    </button>
                  ) : null}
                </div>
              </article>
            )) : (
              <div className="empty-state">
                <strong>No hay anexos recuperables todavía</strong>
                <p>Vuelve al paso anterior y carga al menos los soportes críticos para poder auditarlos aquí.</p>
              </div>
            )}
          </div>
        </section>
      ) : null}

      <section className="step-actions">
        <button className="btn-ghost" onClick={goBack} disabled={isBusy}>Anterior</button>
        <button className="btn-primary" onClick={() => void goNext()} disabled={isBusy || (step === "paso-2" && !draft.narrative.trim())}>
          {isBusy ? "Guardando..." : step === "paso-5" ? "Generar resultado" : "Siguiente"}
        </button>
      </section>

      <p className="hero-copy-text">{statusMessage}</p>
    </div>
  );
}