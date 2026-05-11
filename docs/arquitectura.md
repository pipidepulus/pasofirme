# Arquitectura

Documento visual de la arquitectura vigente de Pasofirme, con foco en el flujo real implementado hoy y en diagramas Mermaid utiles para estudio.

## Alcance

- Este archivo resume el runtime actual del frontend y backend.
- Sirve como apoyo visual para estudiar el flujo operativo del expediente.
- Las fuentes canonicas siguen siendo `docs/IMPLEMENTATION_ARCHITECTURE.md`, `docs/FASTAPI_ROUTES.md` y `docs/NEXT_ROUTES.md`.

## Vista General del Sistema

```mermaid
flowchart LR
    U[Usuario] --> HOME[Frontend Next.js]

    subgraph FRONT[Frontend App Router]
        HOME --> WIZ[Wizard nuevo caso]
        HOME --> LIST[Consulta de casos]
        HOME --> DETAIL[Detalle de caso]
        DETAIL --> EVID[Detalle de anexo]
        HOME --> HELP[Ayuda]
    end

    subgraph BACK[Backend FastAPI]
        CASES[Router cases]
        KB[Router kb]
        ORCH[CaseWorkflowOrchestrator]
        CS[CaseService]
        KBS[KbService]
        KBI[KbIngestionService]
    end

    subgraph AGENTS[Agentes internos]
        EVI[EvidenceIntakeAgent]
        PROJ[CaseDataProjectionAgent]
        CHK[ChecklistAgent]
        DOS[DossierAgent]
    end

    subgraph DATA[Persistencia]
        DB[(PostgreSQL)]
        PGV[(pgvector extension)]
        KBLOCAL[KB local]
    end

    WIZ --> CASES
    WIZ --> KB
    LIST --> CASES
    DETAIL --> CASES
    EVID --> CASES

    CASES --> CS
    CASES --> ORCH
    KB --> KBS
    KB --> KBI

    ORCH --> EVI
    ORCH --> PROJ
    ORCH --> CHK
    ORCH --> DOS

    CS --> DB
    EVI --> DB
    CHK --> KBS
    DOS --> KBS
    KBS --> DB
    KBS --> PGV
    PGV --> DB
    KBI --> KBLOCAL
    KBI --> DB
```

## Flujo UX Vigente

```mermaid
flowchart LR
    HOME["/\nhome y shell"] --> P1["/casos/nuevo/paso-1<br/>rol, etapa y objetivo"]
    P1 --> P2["/casos/nuevo/paso-2<br/>relato y apertura del caso"]
    P2 --> P3["/casos/nuevo/paso-3<br/>demandado y pretension"]
    P3 --> P4["/casos/nuevo/paso-4<br/>carga de soportes"]
    P4 --> P5["/casos/nuevo/paso-5<br/>revision previa"]
    P5 --> RES["/casos/nuevo/resultado<br/>checklist, citas y dossier"]

    HOME --> CASES["/casos<br/>consulta"]
    CASES --> DETAIL["/casos/:case_id<br/>detalle del expediente"]
    DETAIL --> EVID["/casos/:case_id/evidencia/:evidence_id<br/>detalle del anexo"]

    HOME --> HELP["/ayuda"]
    RES --> DETAIL
```

Claves del flujo:

- El caso se abre realmente en `paso-2`, cuando ya existe relato suficiente y se crea `control_number`.
- `paso-3` ya no captura manualmente al menor ni al solicitante; esos datos se derivan preferentemente desde documentos en `paso-4`.
- `paso-5` dispara checklist, retrieval juridico y dossier.
- `resultado` expone tambien trazabilidad del orquestador para checklist, dossier y anexos procesados.

## Orquestacion Backend Vigente

```mermaid
flowchart TD
    subgraph ROUTES[Rutas de cases.py]
        C1[POST /cases]
        C2[GET /cases]
        C3["GET /cases/:case_id"]
        C4["POST /cases/:case_id/intake"]
        C5["POST /cases/:case_id/evidence"]
        C6["GET /cases/:case_id/evidence"]
        C7["POST /cases/:case_id/checklist/evaluate"]
        C8["POST /cases/:case_id/dossier/generate"]
        C9["GET /cases/:case_id/dossier/download"]
    end

    C1 --> CS[CaseService]
    C2 --> CS
    C3 --> CS
    C4 --> CS
    C5 --> ORCH[CaseWorkflowOrchestrator]
    C7 --> ORCH
    C8 --> ORCH
    C9 --> ORCH

    C6 --> CER[CaseEvidenceRepository]

    ORCH --> EVI[EvidenceIntakeAgent]
    ORCH --> PROJ[CaseDataProjectionAgent]
    ORCH --> CHK[ChecklistAgent]
    ORCH --> DOS[DossierAgent]

    EVI --> EAS[EvidenceAnalysisService]
    EVI --> MSS[MetadataSanitizationService]
    EVI --> CER

    PROJ --> CSU["CaseService.update_intake"]
    CSU --> CS
    CHK --> ECS[ExpedienteChecklistService]
    DOS --> DGS[DossierGenerationService]

    ECS --> KBS[KbService]
    DGS --> KBS

    CS --> CR[CaseRepository]
    ECS --> CR
    DGS --> CR

    CR --> DB[(PostgreSQL)]
    CER --> DB
    KBS --> KSR[KbSourceRepository]
    KBS --> KCR[KbChunkRepository]
    KSR --> DB
    KCR --> DB
```

Notas de estudio:

- `POST /cases`, `GET /cases`, `GET /cases/{id}` y `POST /cases/{id}/intake` pasan directo por `CaseService`.
- `CaseDataProjectionAgent` si tiene salida: usa `CaseService.update_intake` para proyectar `child_data` y `caregiver_data` derivados desde documentos.
- Evidencia, checklist y dossier ya no se coordinan como llamadas sueltas entre router y servicios: pasan por `CaseWorkflowOrchestrator`.
- La trazabilidad minimizada se persiste en `case_evidence.metadata.workflow_trace` y en `cases.metadata.last_checklist_trace` o `last_dossier_trace`.

## Pipeline de Evidencia Multimodal

```mermaid
flowchart TD
    U[Usuario sube anexo] --> F[Frontend wizard o detalle]
    F --> API["POST /cases/:case_id/evidence"]
    API --> ORCH[CaseWorkflowOrchestrator]
    ORCH --> EVI[EvidenceIntakeAgent]
    EVI --> ANALYZE[EvidenceAnalysisService]

    ANALYZE --> TYPE{Tipo de evidencia}

    TYPE -->|audio_case_narration o audio_whatsapp| NORMALIZE[AudioNormalizationService]
    NORMALIZE --> TRANSCRIBE[AudioTranscriptionService]

    TYPE -->|pdf_document o image_document| EXTRACT[ContentExtractionService]
    TYPE -->|chat_capture| EXTRACT
    TYPE -->|free_text| TEXT[Descripcion textual]

    EXTRACT --> CLASSIFY[EvidenceClassificationService]
    TRANSCRIBE --> CLASSIFY
    TEXT --> CLASSIFY

    EXTRACT --> MODERATE[EvidenceModerationService]
    TRANSCRIBE --> MODERATE
    TEXT --> MODERATE

    EXTRACT --> IDENTITY[DocumentIdentityExtractionService]

    CLASSIFY --> CHATQ{Es captura de chat}
    CHATQ -->|si| CHAT[ChatStructuringService]
    CHATQ -->|no| SANITIZE[MetadataSanitizationService]
    CHAT --> SANITIZE
    MODERATE --> SANITIZE

    SANITIZE --> SAVE[CaseEvidenceRepository.create_evidence]
    SAVE --> DB[(PostgreSQL)]

    IDENTITY --> PROJ[CaseDataProjectionAgent]
    PROJ --> CS[CaseService.update_intake]
    CS --> DB

    ORCH --> TRACE[Adjuntar workflow_trace]
    TRACE --> SAVE
```

Que recordar de este pipeline:

- El audio se normaliza a MP3 y se conserva tambien el binario original.
- PDF e imagen pasan por extraccion de texto; si el PDF no trae texto usable, cae a OCR.
- `chat_capture` puede producir `structured_chat`.
- La extraccion documental puede derivar `child_data` y `caregiver_data` hacia el caso.
- La moderacion vigente no bloquea evidencia probatoria solo por lenguaje fuerte si pertenece al caso.

## Pipeline de Revision y Resultado

```mermaid
sequenceDiagram
    participant U as Usuario
    participant F as Paso 5 y resultado
    participant KB as Router kb
    participant C as Router cases
    participant O as Orquestador
    participant DB as PostgreSQL

    U->>F: Confirma que el caso esta listo para analizar
    F->>KB: GET /kb/local-corpus
    F->>KB: GET /kb/sources

    alt Aun no hay fuentes importadas
        F->>KB: POST /kb/import-local
    end

    F->>C: POST /cases/:case_id/checklist/evaluate
    C->>O: ChecklistAgent
    O->>DB: Persistir last_checklist_trace en cases.metadata
    C-->>F: Checklist de suficiencia

    F->>KB: POST /search-kb
    F->>KB: POST /cite-kb
    KB-->>F: Resultados y citas

    F->>C: POST /cases/:case_id/dossier/generate
    C->>O: DossierAgent
    O->>DB: Persistir last_dossier_trace en cases.metadata
    C-->>F: file_name, annex_count, citations_count y download_path

    F-->>U: Pantalla resultado con checklist, citas, trazas y descarga Word
```

Claves del resultado:

- El retrieval juridico del wizard se hace desde frontend con `POST /search-kb` y `POST /cite-kb`.
- El checklist y el dossier si pasan por la orquestacion del backend.
- La descarga real del Word usa `GET /cases/{id}/dossier/download` a partir del `download_path` devuelto.

## Ciclo del Knowledge Base

```mermaid
flowchart LR
    KBLOCAL[KB local] --> LIST[GET /kb/local-corpus]
    LIST --> CHECK{Hay fuentes activas}
    CHECK -->|no| IMPORT[POST /kb/import-local]
    IMPORT --> KBI[KbIngestionService]

    KBI --> EXTRACT[ContentExtractionService]
    KBI --> KBS[KbService]
    KBS --> EMB[EmbeddingService]
    KBS --> PGV[(pgvector extension en PostgreSQL)]

    KBI --> SRC[(kb_sources)]
    KBS --> CHUNK[(kb_chunks)]
    PGV --> CHUNK

    QUERY[POST /search-kb y POST /cite-kb] --> KBS
    KBS --> SRC
    KBS --> CHUNK
```

Notas KB:

- La app local importa el corpus automaticamente si todavia no existen fuentes en `kb_sources`.
- `POST /kb/sources/{source_id}/ingest` y `POST /kb/refresh` siguen existiendo para flujos mas operativos del KB y usan workers.
- El retrieval actual consulta `kb_sources` y `kb_chunks`; `pgvector` forma parte de PostgreSQL, no de una base aparte.

## Vista de Datos

```mermaid
erDiagram
    CASES ||--o{ CASE_EVIDENCE : contains
    KB_SOURCES ||--o{ KB_CHUNKS : produces

    CASES {
        uuid id
        string control_number
        string status
        string claimant_role
        string goal
        text narrative_text
        jsonb child_data
        jsonb caregiver_data
        jsonb respondent_data
        jsonb metadata
    }

    CASE_EVIDENCE {
        uuid id
        uuid case_id
        string evidence_type
        string file_name
        string mime_type
        bytes binary_content
        bytes normalized_binary_content
        text extracted_text
        text transcription_text
        jsonb metadata
    }

    KB_SOURCES {
        uuid id
        string source_url
        string source_title
        string authority
        string document_type
        jsonb metadata
    }

    KB_CHUNKS {
        uuid id
        uuid source_id
        text chunk_text
        vector embedding
        jsonb metadata
    }
```

## Archivos Clave Para Estudiar El Flujo

### Frontend

- `frontend/app/shared/app-shell.tsx`
- `frontend/app/shared/case-flow-client.tsx`
- `frontend/app/shared/case-api.ts`
- `frontend/app/casos/page.tsx`
- `frontend/app/casos/[id]/page.tsx`
- `frontend/app/casos/[id]/evidencia/[evidenceId]/page.tsx`

### Backend

- `backend/src/api/routers/cases.py`
- `backend/src/api/routers/kb.py`
- `backend/src/orchestrator/case_workflow_orchestrator.py`
- `backend/src/agents/evidence_intake_agent.py`
- `backend/src/agents/case_data_projection_agent.py`
- `backend/src/agents/checklist_agent.py`
- `backend/src/agents/dossier_agent.py`
- `backend/src/services/evidence_analysis_service.py`
- `backend/src/services/dossier_generation_service.py`
- `backend/src/services/expediente_checklist_service.py`
- `backend/src/services/kb_service.py`

## Observaciones

- Este documento ya refleja la capa de agentes y orquestacion determinista vigente.
- Si cambia el runtime, primero debe actualizarse la capa canonica y despues este apoyo visual.
- Para estudiar contratos exactos de rutas y pantallas, revisar `docs/FASTAPI_ROUTES.md` y `docs/NEXT_ROUTES.md`.
