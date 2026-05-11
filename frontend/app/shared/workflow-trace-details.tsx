import type { WorkflowTrace } from "./case-types";

type WorkflowTraceDetailsProps = {
  trace: WorkflowTrace | null | undefined;
  emptyMessage: string;
};

function formatLabel(value: string): string {
  return value.replaceAll("_", " ");
}

function formatTraceDate(value: string): string {
  const parsed = new Date(value);
  if (Number.isNaN(parsed.getTime())) {
    return value;
  }

  return parsed.toLocaleString("es-CO", {
    dateStyle: "short",
    timeStyle: "short",
  });
}

export function WorkflowTraceDetails({ trace, emptyMessage }: WorkflowTraceDetailsProps) {
  if (!trace) {
    return <p>{emptyMessage}</p>;
  }

  return (
    <>
      <p><b>Corrida:</b> {trace.trace_id}</p>
      <p><b>Workflow:</b> {formatLabel(trace.workflow)}</p>
      <p><b>Activador:</b> {formatLabel(trace.trigger)}</p>
      <p><b>Ventana:</b> {formatTraceDate(trace.started_at)} a {formatTraceDate(trace.completed_at)}</p>
      <ul className="detail-list">
        {trace.steps.map((step) => (
          <li key={`${trace.trace_id}-${step.step_key}`}>
            <b>{formatLabel(step.agent)}:</b> {step.summary}
            {step.output_fields.length > 0 ? ` Salidas: ${step.output_fields.join(", ")}.` : ""}
            {step.status === "skipped" ? " Paso omitido por falta de nuevos datos." : ""}
          </li>
        ))}
      </ul>
    </>
  );
}