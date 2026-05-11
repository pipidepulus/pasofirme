Spec-Driven Development – Pasofirme

1. Propósito
Este repositorio usa Spec-Driven Development estricto.
La especificación gobierna el desarrollo.
El código no redefine la spec.

2. Principios
- Una sola capa canónica por tema.
- No se documenta como vigente lo que aún es aspiracional.
- Cada contrato vigente debe poder mapearse a implementación real.
- El siguiente slice aprobado se documenta fuera de la capa contractual vigente.
- Las capacidades `planned` solo pueden vivir en trazabilidad o en documentos explícitos de roadmap.
- Se prohíben documentos duplicados que repitan el mismo contrato con distinto nivel de detalle.
- Se prohíben documentos de futuro lejano si no tienen valor operativo inmediato.

3. Estados permitidos
- `implemented`: existe en código y pruebas relevantes.
- `approved`: es el siguiente slice permitido para construir.
- `planned`: forma parte del objetivo del producto pero no es contrato vigente.
- `legacy`: existe solo como compatibilidad o referencia histórica.

4. Jerarquía canónica
4.1. Dirección
- `README.md`
- `SPEC_DRIVEN_DEVELOPMENT.md`

4.2. Producto y alcance vigente
- `AGENTS.md`
- `KB_CORPUS.md`
- `ENGRAM_DEV_MEMORY.md`

4.3. Roadmap y slices futuros
- `FLOWS.md`
- `APPLICATION_MEMORY.md`

4.4. Contratos vigentes
- `SCHEMAS.md`
- `FASTAPI_ROUTES.md`
- `NEXT_ROUTES.md`
- `DB_SCHEMA.sql`

4.5. Operación vigente
- `SYSTEM_CONFIG.md`
- `IMPLEMENTATION_ARCHITECTURE.md`
- `DEPLOYMENT.md`
- `MODEL_TASK_MATRIX.md`

4.6. Validación y control
- `TESTS.md`
- `TRACEABILITY_MATRIX.md`
- `SECURITY.md`
- `ETHICS.md`

5. Reglas de cambio
1. Cambiar primero `AGENTS.md` si cambia el objetivo o el alcance vigente.
2. Cambiar `FLOWS.md` si cambia el siguiente slice aprobado o `APPLICATION_MEMORY.md` si cambia esa capacidad futura.
3. Cambiar `SCHEMAS.md`, `FASTAPI_ROUTES.md`, `NEXT_ROUTES.md` y `DB_SCHEMA.sql` si cambia un contrato vigente.
4. Cambiar `SYSTEM_CONFIG.md`, `IMPLEMENTATION_ARCHITECTURE.md`, `DEPLOYMENT.md`, `MODEL_TASK_MATRIX.md` y `SECURITY.md` si cambia la operación vigente.
5. Cambiar `TESTS.md` y `TRACEABILITY_MATRIX.md` al final de cada modificación.

6. Regla de recorte
Si un documento contractual u operativo vigente describe una capacidad no implementada, debe recortarse o moverse a `FLOWS.md`, `APPLICATION_MEMORY.md` o `TRACEABILITY_MATRIX.md`.

7. Criterio de aceptación de la spec
La especificación es consistente solo si:
- el objetivo del sistema es claro,
- el slice vigente está acotado,
- los documentos contractuales vigentes no mezclan runtime actual con slices futuros,
- backend y frontend tienen contratos explícitos,
- la persistencia coincide con la migración vigente,
- la trazabilidad refleja estado real,
- no hay secretos ni instrucciones operativas contradictorias.
