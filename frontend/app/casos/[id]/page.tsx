"use client";

import Link from "next/link";
import { useEffect, useState } from "react";

import { downloadBinary, fetchCase, fetchCaseEvidence } from "../../shared/case-api";
import type { CaseEvidenceResponse, CaseRecord } from "../../shared/case-types";
import { WorkflowTraceDetails } from "../../shared/workflow-trace-details";

type PageProps = {
  params: Promise<{ id: string }>;
};

function formatStatus(value: string): string {
  const labels: Record<string, string> = {
    draft: "Borrador",
    needs_evidence: "Necesita evidencia",
    ready_for_review: "Listo para revisión",
    ready_for_filing: "Listo para radicación",
    filed: "Radicado",
    closed: "Cerrado",
  };
  return labels[value] ?? value;
}

function formatPartyLine(label: string, value: CaseRecord["child_data"] | undefined | null, fallback: string) {
  if (!value?.full_name) {
    return `${label}: ${fallback}`;
  }

  const details = [value.full_name];
  if (value.document_type && value.document_number) {
    details.push(`${value.document_type}: ${value.document_number}`);
  } else if (value.document_number) {
    details.push(`documento: ${value.document_number}`);
  }
  if (value.relationship_to_child) {
    details.push(value.relationship_to_child);
  }
  if (value.address) {
    details.push(value.address);
  }

  return `${label}: ${details.join(" · ")}`;
}

export default function CaseDetailPage({ params }: PageProps) {
  const [caseId, setCaseId] = useState("");
  const [caseRecord, setCaseRecord] = useState<CaseRecord | null>(null);
  const [evidenceItems, setEvidenceItems] = useState<CaseEvidenceResponse[]>([]);
  const [message, setMessage] = useState("Cargando caso...");

  useEffect(() => {
    void params.then(({ id }) => setCaseId(id));
  }, [params]);

  useEffect(() => {
    if (!caseId) {
      return;
    }

    void (async () => {
      try {
        const [detail, evidence] = await Promise.all([fetchCase(caseId), fetchCaseEvidence(caseId)]);
        setCaseRecord(detail);
        setEvidenceItems(evidence);
        setMessage("Caso cargado correctamente.");
      } catch (error) {
        setMessage(error instanceof Error ? error.message : "No se pudo abrir el caso.");
      }
    })();
  }, [caseId]);

  if (!caseRecord) {
    return (
      <section className="empty-state">
        <strong>No pudimos abrir el caso</strong>
        <p>{message}</p>
      </section>
    );
  }

  const evidenceTraceItems = evidenceItems.filter((item) => item.workflow_trace);

  return (
    <div className="case-detail-screen">
      <section className="hero-panel detail-header">
        <div>
          <p className="eyebrow">Detalle del caso</p>
          <h1>{caseRecord.control_number}</h1>
          <p className="hero-copy-text">{formatStatus(caseRecord.status)} · {caseRecord.evidence_count ?? evidenceItems.length} anexos registrados</p>
        </div>
        <div className="detail-meta">
          <span className="state-pill">{caseRecord.claimant_role?.replaceAll("_", " ") ?? "Solicitante"}</span>
          <span className="state-pill">{caseRecord.goal?.replaceAll("_", " ") ?? "Objetivo"}</span>
        </div>
      </section>

      <section className="detail-grid">
        <article className="detail-card">
          <strong>Resumen del caso</strong>
          <p>{caseRecord.narrative_text ?? "No hay relato visible todavía."}</p>
          <ul className="detail-list">
            <li>{formatPartyLine("Menor", caseRecord.child_data, caseRecord.child_summary ?? "Pendiente")}</li>
            <li>{formatPartyLine("Cuidador", caseRecord.caregiver_data, caseRecord.caregiver_summary ?? "Pendiente")}</li>
            <li>{formatPartyLine("Obligado", caseRecord.respondent_data, caseRecord.respondent_summary ?? "Pendiente")}</li>
            <li><b>Reclamo:</b> {caseRecord.claim_summary ?? "Pendiente"}</li>
          </ul>
        </article>

        <article className="detail-card">
          <strong>Acciones del caso</strong>
          <div className="button-row">
            <Link className="btn-primary" href="/casos/nuevo/paso-4">Seguir cargando soportes</Link>
            <Link className="btn-secondary" href="/casos/nuevo/paso-5">Volver a revisar</Link>
            <Link className="btn-ghost" href="/casos">Volver al listado</Link>
          </div>
        </article>
      </section>

      <section className="detail-grid">
        <article className="detail-card">
          <strong>Última traza de checklist</strong>
          <WorkflowTraceDetails
            trace={caseRecord.last_checklist_trace}
            emptyMessage="El checklist del expediente todavía no deja una corrida persistida."
          />
        </article>

        <article className="detail-card">
          <strong>Última traza de dossier</strong>
          <WorkflowTraceDetails
            trace={caseRecord.last_dossier_trace}
            emptyMessage="El dossier del expediente todavía no deja una corrida persistida."
          />
        </article>
      </section>

      <section className="content-panel">
        <p className="eyebrow">Anexos visibles</p>
        {evidenceItems.length === 0 ? (
          <div className="empty-state">
            <strong>Aún no hay evidencia registrada</strong>
            <p>Cuando el caso tenga soportes cargados, aparecerán aquí.</p>
          </div>
        ) : (
          <div className="evidence-grid">
            {evidenceItems.map((item) => (
              <article key={item.evidence_id} className="evidence-card">
                <div className="evidence-card-header">
                  <strong>{item.annex_title ?? item.file_name ?? item.evidence_type}</strong>
                  <span className="summary-pill">{item.classification_label ?? item.evidence_type}</span>
                </div>
                <p>{item.classification_rationale ?? "Sin detalle adicional."}</p>
                <p>{item.transcription_text ?? item.extracted_text ?? "Sin texto recuperado todavía."}</p>
                <div className="button-row">
                  <Link className="btn-secondary" href={`/casos/${caseId}/evidencia/${item.evidence_id}`}>
                    Ver detalle
                  </Link>
                  {item.original_download_path ? (
                    <button className="btn-ghost" onClick={() => void downloadBinary(item.original_download_path!, item.file_name ?? "evidence.bin")}>
                      Descargar original
                    </button>
                  ) : null}
                  {item.normalized_download_path ? (
                    <button className="btn-ghost" onClick={() => void downloadBinary(item.normalized_download_path!, item.normalized_file_name ?? "evidence.bin")}>
                      Descargar normalizado
                    </button>
                  ) : null}
                </div>
              </article>
            ))}
          </div>
        )}
      </section>

      <section className="content-panel">
        <p className="eyebrow">Trazas por anexo</p>
        {evidenceTraceItems.length === 0 ? (
          <div className="empty-state">
            <strong>Aún no hay trazas de anexos visibles</strong>
            <p>La traza aparece cuando el orquestador procesa el anexo y registra sus pasos internos.</p>
          </div>
        ) : (
          <div className="evidence-grid">
            {evidenceTraceItems.map((item) => (
              <article key={`${item.evidence_id}-workflow`} className="evidence-card">
                <div className="evidence-card-header">
                  <strong>{item.annex_title ?? item.file_name ?? item.evidence_type}</strong>
                  <span className="summary-pill">{item.classification_label ?? item.evidence_type}</span>
                </div>
                <WorkflowTraceDetails
                  trace={item.workflow_trace}
                  emptyMessage="Este anexo todavía no tiene traza visible."
                />
              </article>
            ))}
          </div>
        )}
      </section>

      <p className="hero-copy-text">{message}</p>
    </div>
  );
}