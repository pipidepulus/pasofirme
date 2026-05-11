"use client";

import Link from "next/link";
import { useEffect, useState } from "react";

import { fetchCases } from "../shared/case-api";
import type { CaseListItem } from "../shared/case-types";

const STATUS_OPTIONS = [
  { value: "", label: "Todos los estados" },
  { value: "draft", label: "Borrador" },
  { value: "needs_evidence", label: "Necesita evidencia" },
  { value: "ready_for_review", label: "Listo para revisión" },
  { value: "ready_for_filing", label: "Listo para radicación" },
];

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

export default function CasesPage() {
  const [query, setQuery] = useState("");
  const [status, setStatus] = useState("");
  const [items, setItems] = useState<CaseListItem[]>([]);
  const [total, setTotal] = useState(0);
  const [message, setMessage] = useState("Buscando casos...");
  const [isLoading, setIsLoading] = useState(true);

  useEffect(() => {
    void loadCases(query, status);
  }, []);

  async function loadCases(nextQuery: string, nextStatus: string) {
    setIsLoading(true);
    try {
      const response = await fetchCases(nextQuery, nextStatus);
      setItems(response.items);
      setTotal(response.total);
      setMessage(response.total > 0 ? `${response.total} caso(s) encontrados.` : "Todavía no hay casos que coincidan con la búsqueda.");
    } catch (error) {
      setMessage(error instanceof Error ? error.message : "No se pudieron cargar los casos.");
    } finally {
      setIsLoading(false);
    }
  }

  return (
    <div className="cases-screen">
      <section className="screen-header hero-panel">
        <p className="eyebrow">Consultar caso</p>
        <h1>Busca expedientes existentes y retoma el trabajo sin volver al inicio.</h1>
        <p className="hero-copy-text">Esta vista queda separada del wizard. Aquí solo consultas, filtras y abres casos persistidos.</p>
      </section>

      <section className="content-panel">
        <div className="toolbar">
          <label className="field-stack">
            <span className="field-label">Número de caso o texto</span>
            <input value={query} onChange={(event) => setQuery(event.target.value)} placeholder="Ejemplo: PF-000001" />
          </label>
          <label className="field-stack">
            <span className="field-label">Estado</span>
            <select value={status} onChange={(event) => setStatus(event.target.value)}>
              {STATUS_OPTIONS.map((option) => (
                <option key={option.value} value={option.value}>{option.label}</option>
              ))}
            </select>
          </label>
          <button className="btn-primary" onClick={() => void loadCases(query, status)} disabled={isLoading}>
            {isLoading ? "Buscando..." : "Buscar"}
          </button>
        </div>
      </section>

      {items.length === 0 ? (
        <section className="empty-state">
          <strong>No hay tarjetas para mostrar</strong>
          <p>{message}</p>
          <Link className="btn-secondary" href="/casos/nuevo/paso-1">Crear un caso nuevo</Link>
        </section>
      ) : (
        <section className="case-grid">
          {items.map((item) => (
            <article key={item.case_id} className="case-card">
              <div className="case-card-header">
                <div>
                  <p className="eyebrow">{item.control_number}</p>
                  <strong>{formatStatus(item.status)}</strong>
                </div>
                <span className="summary-pill">{item.evidence_count} anexos</span>
              </div>
              <p>{item.narrative_preview}</p>
              <div className="case-card-meta">
                <span className="state-pill">{item.claimant_role.replaceAll("_", " ")}</span>
                <span className="state-pill">Actualizado {new Date(item.updated_at).toLocaleDateString("es-CO")}</span>
              </div>
              <Link className="btn-primary" href={`/casos/${item.case_id}`}>
                Abrir caso
              </Link>
            </article>
          ))}
        </section>
      )}

      <p className="hero-copy-text">{message}</p>
      <p className="hero-copy-text">Total visible: {total}</p>
    </div>
  );
}