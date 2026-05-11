"use client";

import type { DraftState } from "./case-types";

const STORAGE_KEY = "pasofirme.caseDraft.v2";

function emptyPartyDraft() {
  return {
    full_name: "",
    document_type: "",
    document_number: "",
    relationship_to_child: "",
    contact_phone: "",
    contact_email: "",
    address: "",
    notes: "",
  };
}

export const defaultDraftState: DraftState = {
  claimantRole: "madre_cuidadora",
  stage: "pre_demanda",
  requiredFor: "verificacion",
  narrative: "",
  childData: emptyPartyDraft(),
  caregiverData: emptyPartyDraft(),
  respondentData: emptyPartyDraft(),
  childSummary: "",
  caregiverSummary: "",
  respondentSummary: "",
  claimSummary: "",
  caseRecord: null,
  checklist: null,
  citations: [],
  searchResults: [],
  evidenceItems: [],
  generatedDossier: null,
  audioTranscript: "",
};

export function loadDraftState(): DraftState {
  if (typeof window === "undefined") {
    return defaultDraftState;
  }

  try {
    const raw = window.sessionStorage.getItem(STORAGE_KEY);
    if (!raw) {
      return defaultDraftState;
    }
    return { ...defaultDraftState, ...(JSON.parse(raw) as Partial<DraftState>) };
  } catch {
    return defaultDraftState;
  }
}

export function saveDraftState(value: DraftState) {
  if (typeof window === "undefined") {
    return;
  }
  window.sessionStorage.setItem(STORAGE_KEY, JSON.stringify(value));
}

export function clearDraftState() {
  if (typeof window === "undefined") {
    return;
  }
  window.sessionStorage.removeItem(STORAGE_KEY);
}