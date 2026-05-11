import { notFound } from "next/navigation";

import { CaseFlowClient } from "../../../shared/case-flow-client";

type PageProps = {
  params: Promise<{ step: string }>;
};

const ALLOWED_STEPS = new Set(["paso-1", "paso-2", "paso-3", "paso-4", "paso-5", "resultado"]);

export default async function NewCaseStepPage({ params }: PageProps) {
  const resolved = await params;
  if (!ALLOWED_STEPS.has(resolved.step)) {
    notFound();
  }

  return <CaseFlowClient step={resolved.step as "paso-1" | "paso-2" | "paso-3" | "paso-4" | "paso-5" | "resultado"} />;
}