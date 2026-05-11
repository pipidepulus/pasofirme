"use client";

import Link from "next/link";
import { useEffect, useState } from "react";

import { downloadBinary, fetchCaseEvidence } from "../../../../shared/case-api";
import type { CaseEvidenceResponse } from "../../../../shared/case-types";
import { WorkflowTraceDetails } from "../../../../shared/workflow-trace-details";

type PageProps = {
  params: Promise<{ id: string; evidenceId: string }>;
};

function formatEvidenceType(value: string): string {
  return value.replaceAll("_", " ");
}

export default function CaseEvidenceDetailPage({ params }: PageProps) {
  const [caseId, setCaseId] = useState("");
  const [evidenceId, setEvidenceId] = useState("");
  const [evidence, setEvidence] = useState<CaseEvidenceResponse | null>(null);
  const [message, setMessage] = useState("Cargando anexo...");

  useEffect(() => {
    void params.then(({ id, evidenceId: resolvedEvidenceId }) => {
      setCaseId(id);
      setEvidenceId(resolvedEvidenceId);
    });
  }, [params]);

  useEffect(() => {
    if (!caseId || !evidenceId) {
      return;
    }

    void (async () => {
      try {
        const evidenceItems = await fetchCaseEvidence(caseId);
        const found = evidenceItems.find((item) => item.evidence_id === evidenceId) ?? null;
        setEvidence(found);
        setMessage(found ? "Anexo cargado correctamente." : "No se encontró el anexo solicitado.");
      } catch (error) {
        setMessage(error instanceof Error ? error.message : "No se pudo abrir el anexo.");
      }
    })();
  }, [caseId, evidenceId]);

  if (!evidence) {
    return (
      <section className="empty-state">
        <strong>No pudimos abrir el anexo</strong>
        <p>{message}</p>
        <Link className="btn-ghost" href={caseId ? `/casos/${caseId}` : "/casos"}>Volver</Link>
      </section>
    );
  }

  return (
    <div className="case-detail-screen">
      <section className="hero-panel detail-header">
        <div>
          <p className="eyebrow">Detalle del anexo</p>
          <h1>{evidence.annex_title ?? evidence.file_name ?? formatEvidenceType(evidence.evidence_type)}</h1>
          <p className="hero-copy-text">{evidence.classification_rationale ?? "Sin explicación adicional de clasificación."}</p>
        </div>
        <div className="detail-meta">
          <span className="state-pill">{formatEvidenceType(evidence.evidence_type)}</span>
          <span className="state-pill">{evidence.classification_label ?? "sin clasificar"}</span>
        </div>
      </section>

      <section className="detail-grid">
        <article className="detail-card">
          <strong>Descargas del anexo</strong>
          <ul className="detail-list">
            <li><b>Archivo original:</b> {evidence.file_name ?? "Sin nombre"}</li>
            <li><b>MIME original:</b> {evidence.mime_type ?? "No identificado"}</li>
            <li><b>Archivo normalizado:</b> {evidence.normalized_file_name ?? "No aplica"}</li>
          </ul>
          <div className="button-row">
            {evidence.original_download_path ? (
              <button className="btn-primary" onClick={() => void downloadBinary(evidence.original_download_path!, evidence.file_name ?? "evidence.bin")}>
                Descargar original
              </button>
            ) : null}
            {evidence.normalized_download_path ? (
              <button className="btn-secondary" onClick={() => void downloadBinary(evidence.normalized_download_path!, evidence.normalized_file_name ?? "evidence.bin")}>
                Descargar normalizado
              </button>
            ) : null}
            <Link className="btn-ghost" href={`/casos/${caseId}`}>
              Volver al caso
            </Link>
          </div>
        </article>

        <article className="detail-card">
          <strong>Traza del orquestador</strong>
          <WorkflowTraceDetails
            trace={evidence.workflow_trace}
            emptyMessage="Este anexo todavía no tiene una traza visible del orquestador."
          />
        </article>

        <article className="detail-card">
          <strong>Estructura detectada</strong>
          {evidence.structured_chat ? (
            <ul className="detail-list">
              <li><b>Interlocutores:</b> {evidence.structured_chat.interlocutors.join(", ") || "Sin detectar"}</li>
              <li><b>Fechas:</b> {evidence.structured_chat.dates.join(", ") || "Sin detectar"}</li>
              <li><b>Horas:</b> {evidence.structured_chat.times.join(", ") || "Sin detectar"}</li>
              <li><b>Mensajes clave:</b> {evidence.structured_chat.key_messages.join(" | ") || "Sin detectar"}</li>
              <li><b>Promesas de pago:</b> {evidence.structured_chat.payment_promises.join(" | ") || "Sin detectar"}</li>
            </ul>
          ) : (
            <p>Este anexo no tiene estructura conversacional derivada.</p>
          )}
        </article>
      </section>

      <section className="content-panel">
        <p className="eyebrow">Texto recuperado</p>
        <div className="detail-card">
          <strong>OCR o transcripción completa</strong>
          <pre style={{ whiteSpace: "pre-wrap", wordBreak: "break-word", fontFamily: "inherit" }}>
            {evidence.transcription_text ?? evidence.extracted_text ?? "No se recuperó texto útil de este anexo."}
          </pre>
        </div>
      </section>

      <p className="hero-copy-text">{message}</p>
    </div>
  );
}