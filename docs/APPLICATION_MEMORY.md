Memoria de Aplicacion – Pasofirme

1. Proposito
Este documento define la spec minima de la memoria de aplicacion como capacidad futura del backend.

No define Engram de desarrollo.
Engram de desarrollo sirve solo para conservar contexto del asistente cuando la conversacion se compacta.
La memoria de aplicacion sirve al producto en runtime y debe implementarse como subsistema persistente propio.

2. Estado
- Estado actual: `planned`
- No es parte del slice vigente del knowledge base legal.
- No constituye contrato HTTP ni contrato de persistencia vigente todavia.

3. Objetivo minimo
La memoria de aplicacion futura debe permitir, como minimo:
- persistir contexto util del producto durante ejecucion real
- recuperar memoria por caso, proceso o contexto operativo
- registrar procedencia y trazabilidad de lo almacenado
- aplicar reglas de retencion, actualizacion y lectura

4. Tipos minimos de memoria de aplicacion
4.1. Case memory
- estado persistente del caso
- datos derivados del expediente que deban reutilizarse

4.2. Operational memory
- contexto operativo reutilizable del backend
- resultados o decisiones intermedias que deban conservarse con trazabilidad

4.3. Learned retrieval artifacts
- artefactos persistentes derivados de recuperacion o evaluacion
- nunca deben confundirse con la fuente juridica canonica del KB

4.4. Audit trace
- registro explicable de que se guardo, por que, y desde que proceso

5. Reglas de separacion
- No usar `/memories/repo/` como almacenamiento de runtime.
- No copiar historial de chat como memoria de aplicacion.
- No copiar Engram de desarrollo dentro de la memoria de aplicacion.
- No mezclar memoria de aplicacion con las tablas canonicas del KB sin contrato explicito.

6. Requisitos minimos de backend para activarla
Cuando esta capacidad pase de `planned` a `approved`, debe definirse explicitamente:
- contratos JSON en `SCHEMAS.md`
- rutas backend en `FASTAPI_ROUTES.md`
- persistencia en `DB_SCHEMA.sql`
- arquitectura operativa en `IMPLEMENTATION_ARCHITECTURE.md`
- pruebas en `TESTS.md`
- estado real en `TRACEABILITY_MATRIX.md`

7. Criterio de aceptacion de la spec futura
La memoria de aplicacion solo podra considerarse especificada de forma operativa cuando exista una separacion clara entre:
- memoria de desarrollo del asistente
- memoria persistente del producto en backend
- knowledge base legal como fuente juridica recuperable