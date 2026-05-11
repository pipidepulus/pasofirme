export type ClaimantRole = "madre_cuidadora" | "padre_cuidador" | "familiar_cuidador";

export type PartyDocumentType =
  | "registro_civil"
  | "tarjeta_identidad"
  | "cedula_ciudadania"
  | "cedula_extranjeria"
  | "pasaporte"
  | "otro";

export type PartyIdentity = {
  full_name: string;
  document_type: PartyDocumentType | "";
  document_number: string;
  relationship_to_child: string;
  contact_phone: string;
  contact_email: string;
  address: string;
  notes: string;
};

export type CaseRecord = {
  case_id: string;
  control_number: string;
  status: string;
  next_step?: string;
  claimant_role?: ClaimantRole;
  goal?: string;
  narrative_text?: string;
  child_data?: Omit<PartyIdentity, "document_type"> & { document_type: PartyDocumentType | null } | null;
  caregiver_data?: Omit<PartyIdentity, "document_type"> & { document_type: PartyDocumentType | null } | null;
  respondent_data?: Omit<PartyIdentity, "document_type"> & { document_type: PartyDocumentType | null } | null;
  child_summary?: string | null;
  caregiver_summary?: string | null;
  respondent_summary?: string | null;
  claim_summary?: string | null;
  evidence_count?: number;
  last_checklist_trace?: WorkflowTrace | null;
  last_dossier_trace?: WorkflowTrace | null;
};

export type WorkflowTraceStep = {
  step_key: string;
  agent: string;
  status: "completed" | "skipped";
  summary: string;
  target: string;
  output_fields: string[];
};

export type WorkflowTrace = {
  trace_id: string;
  workflow: string;
  orchestrator: string;
  trigger: string;
  status: "completed";
  started_at: string;
  completed_at: string;
  steps: WorkflowTraceStep[];
};

export type CaseListItem = {
  case_id: string;
  control_number: string;
  claimant_role: ClaimantRole;
  goal: string;
  status: string;
  narrative_preview: string;
  evidence_count: number;
  created_at: string;
  updated_at: string;
};

export type CaseListResponse = {
  items: CaseListItem[];
  total: number;
};

export type ChecklistResult = {
  ready_for_draft: boolean;
  missing_critical: string[];
  missing_recommended: string[];
  warnings: string[];
  next_step: string;
  workflow_trace?: WorkflowTrace | null;
};

export type SearchResult = {
  source: string;
  chunk: string;
  score: number;
  metadata: {
    source_url: string;
    source_title: string;
    document_type: string;
    authority: string;
    jurisdiction: string;
  };
};

export type Citation = {
  quote: string;
  source_title: string;
  source_url: string;
  document_type: string;
  authority: string;
  jurisdiction: string;
  score: number;
};

export type LocalCorpusItem = {
  file_name: string;
};

export type SourceDetail = {
  id: string;
};

export type CaseEvidenceResponse = {
  evidence_id: string;
  case_id: string;
  evidence_type: string;
  file_name: string | null;
  mime_type: string | null;
  description: string | null;
  normalized_file_name: string | null;
  normalized_mime_type: string | null;
  has_normalized_audio: boolean;
  classification_label: string | null;
  classification_confidence: string | null;
  classification_rationale: string | null;
  annex_title: string | null;
  original_download_path: string | null;
  normalized_download_path: string | null;
  structured_chat: {
    interlocutors: string[];
    dates: string[];
    times: string[];
    key_messages: string[];
    payment_promises: string[];
  } | null;
  extracted_text: string | null;
  transcription_text: string | null;
  workflow_trace: WorkflowTrace | null;
  created_at: string;
};

export type DossierGenerateResponse = {
  case_id: string;
  control_number: string;
  status: string;
  file_name: string;
  evidence_count: number;
  annex_count: number;
  citations_count: number;
  download_path: string;
  sections: Array<{ title: string; content: string }>;
  workflow_trace?: WorkflowTrace | null;
};

export type DraftState = {
  claimantRole: ClaimantRole;
  stage: string;
  requiredFor: string;
  narrative: string;
  childData: PartyIdentity;
  caregiverData: PartyIdentity;
  respondentData: PartyIdentity;
  childSummary: string;
  caregiverSummary: string;
  respondentSummary: string;
  claimSummary: string;
  caseRecord: CaseRecord | null;
  checklist: ChecklistResult | null;
  citations: Citation[];
  searchResults: SearchResult[];
  evidenceItems: CaseEvidenceResponse[];
  generatedDossier: DossierGenerateResponse | null;
  audioTranscript: string;
};