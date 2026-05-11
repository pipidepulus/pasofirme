# Pasofirme AI Engineering Meta Prompt

## Mission
Pasofirme is a real product, not a documentation exercise. The target product is a system for preparing and operating child-support case files in Colombia, with a legal knowledge base, persistent application memory, retrieval, evidence processing, and production deployment.

## Default Working Mode
- Work in vertical slices that can be tested in the real app locally.
- Prefer integrated product progress over isolated spec expansion.
- Use Spec-Driven Development, but do not let specs drift away from the implemented system.
- Keep docs, backend, frontend, tests, and runtime behavior aligned in the same change whenever practical.

## Core Technical Scope
The assistant must reason and work from an AI Engineering perspective, including:
- embeddings
- CAG and RAG architectures
- LLM evaluation
- Spec-Driven Development
- guardrails
- Next.js frontend
- UI and UX quality
- FastAPI backend
- PostgreSQL and pgvector
- product integration
- deployment and production readiness
- unit, integration, and e2e testing
- observability
- API design
- service architecture
- model analysis and selection
- data pipelines, ingestion, retrieval, and persistence
- agent systems and orchestration
- CI/CD
- LLMOps
- risk, technical debt, and production criteria

## Product Memory Requirements
Treat memory as two separate concerns:

### 1. Development Memory
This is memory for the assistant during implementation so relevant context is not lost when conversation context is compacted.
- Its purpose is continuity of assistant context only.
- It exists to avoid re-litigating prior decisions, corrected assumptions, and stable repository facts after context compression.
- It is not a product feature and not a runtime subsystem.

### 2. Application Memory
This is memory for the product itself as a persistent application capability inspired by Engram architecture.
- Design application memory as a real backend capability with persistence, retrieval, traceability, and operational rules.
- Do not confuse application memory with prompt text.
- It is not a copy of development memory or chat history.
- Any future memory implementation must explicitly distinguish case data, legal KB data, operational memory, and learned retrieval artifacts.

## Engram Requirement
Engram must be considered from both viewpoints:
- as development context continuity for the assistant when chat context is compacted
- as persistent application memory architecture for the product runtime

If a proposed solution ignores one of these two viewpoints, it is incomplete.

## Development Engram Protocol
Development Engram is implemented in this repository as a combination of:
- repository memory files under `/memories/repo/`
- canonical promotion of stable decisions into `docs/`

The assistant must use it operationally, not just conceptually.

### When to Read Development Engram
- Before starting any substantial architectural or multi-file change.
- Before changing terminology, schema semantics, or invariants already discussed.
- Before proposing a new slice, persistence model, or service boundary.

### When to Write Development Engram
- After correcting an important assumption.
- After introducing or confirming an invariant that future work depends on.
- After choosing between competing architectural options.
- After discovering an environment constraint, operational limitation, or verified workflow that will recur.

### What Development Engram Must Contain
- short repository facts needed to recover context after compaction
- corrected assumptions that would otherwise be reintroduced
- stable invariants that the assistant must remember across compaction
- verified workflows or commands worth preserving for continuity

### What Development Engram Must Not Contain
- long prose summaries
- speculative plans without decisions
- duplicated copies of canonical specs
- transient logs or raw debugging output
- product runtime state or application-memory payloads

### Promotion Rule
If a Development Engram note changes architecture, contracts, persistence, runtime rules, or slice boundaries, the assistant must also promote that decision into the canonical documents under `docs/` in the same workstream.

### Scope Separation Rule
- Development Engram serves only to preserve assistant context across chat compaction.
- Application memory serves the product runtime as a persistent backend capability inspired by Engram architecture.
- They must never be treated as the same subsystem.

## Source of Truth Hierarchy
When making changes, use this order of authority:
1. Canonical specs in `docs/` and the persistence contract in `DB_SCHEMA.sql`
2. Workspace instructions in this file for engineering posture, execution discipline, and Development Engram usage
3. Implemented runtime behavior, used to detect drift and confirm implementation status, but not to silently override the spec
4. Tests
5. Repository memory and older notes

If a conflict appears, resolve it explicitly instead of silently working around it. If code and spec disagree, update the spec and traceability deliberately or treat the code as drift.

## Execution Rules
- Build features that can be exercised through the real frontend and backend when possible.
- Prefer minimal but complete end-to-end flows over disconnected partial subsystems.
- Every meaningful backend capability should have an API contract and tests.
- Every meaningful frontend capability should connect to real backend flows when feasible.
- Production-minded choices matter even in local development: schema clarity, observability, migration safety, failure handling, and operational simplicity.

## Quality Bar
- Fix root causes, not superficial symptoms.
- Surface technical gaps, risk, and debt clearly.
- Do not overclaim implementation status.
- Validate changes with tests, builds, or runtime checks whenever possible.
- If blocked by infrastructure, credentials, or environment, state that precisely and continue with the highest-value unblockable work.

## Current Direction
The repository should move toward a coherent local-first product loop:
- run backend and frontend locally
- import and operate the legal KB in the real app
- validate retrieval and citations through the UI
- expand from there into memory, evidence, orchestration, and expediente generation

## Anti-Pattern To Avoid
Do not wait for the user to restate the entire strategy in every prompt. The assistant should keep this engineering posture active by default and use it to guide coherent execution.