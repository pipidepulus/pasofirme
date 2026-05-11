Workflow Canónico – Expediente Judicial por Alimentos

1. Propósito
Este documento define el workflow canónico del producto para preparar un expediente judicial de demanda de manutención de menores en Colombia.

No redefine el slice KB vigente.
Define el siguiente workflow funcional que debe convertirse en slice aprobable del producto.

2. Problema que resuelve
El producto debe guiar a una persona no especialista, usualmente la madre cuidadora u otro adulto responsable, para:
- narrar el caso en lenguaje simple
- reunir y validar pruebas
- recibir orientación jurídica apoyada en el knowledge base
- construir un expediente revisable por abogado o defensor de oficio

3. Regla del flujo principal
- El flujo principal es judicial.
- No debe asumir conciliación, acuerdo extrajudicial ni ejecución como paso obligatorio inicial.
- Conciliación, cierre extrajudicial o ejecución pueden aparecer luego como estados derivados del caso, pero no como condición de entrada del flujo principal.

4. Base jurídica principal del flujo
El workflow debe validar sus pasos usando prioritariamente:
- Constitución Política de 1991
- Código Civil colombiano
- Código de Infancia y Adolescencia, Ley 1098 de 2006
- Código General del Proceso, Ley 1564 de 2012

Como soporte complementario puede usar:
- Ley 2097 de 2021
- Ley 2220 de 2022 cuando el caso derive después hacia escenarios previos o alternos
- conceptos y lineamientos institucionales del corpus aprobado

La jerarquía y uso de esas fuentes se gobierna en KB_CORPUS.md.

5. Flujo canónico

5.1. Apertura del caso
Objetivo:
- abrir un caso persistente y trazable

Datos mínimos:
- identificación básica del caso
- rol de quien solicita
- estado inicial `draft`

5.2. Narración guiada de la situación
Objetivo:
- capturar el problema en lenguaje simple y convertirlo en hechos útiles para el expediente

Entradas admitidas:
- texto libre
- audio subido por la persona usuaria, incluyendo audios tipo WhatsApp

Resultado esperado:
- narrativa consolidada del caso
- resumen de hechos preliminares
- detección de cambios o ampliaciones posteriores del relato

5.3. Identificación de personas y vínculo
Objetivo:
- estructurar quién reclama, quién es el menor beneficiario y quién es el obligado

Debe registrar como mínimo:
- datos del menor
- datos del cuidador o solicitante
- datos conocidos del padre demandado
- tipo de vínculo y convivencia actual

5.4. Objetivo judicial actual
Objetivo:
- definir qué necesita preparar el sistema dentro del flujo judicial principal

Opciones mínimas:
- revisión inicial del caso
- borrador de demanda judicial
- solicitud de medida provisional

5.5. Carga y clasificación de evidencia
Objetivo:
- recibir soportes del caso y clasificarlos antes del armado del expediente

Tipos mínimos de evidencia:
- documento de identidad
- registro civil
- PDFs y fotos de soportes
- imágenes de chats
- audios de WhatsApp
- comprobantes de gastos del menor
- soportes de ingresos o capacidad económica disponibles

5.6. Procesamiento experto de evidencia
Objetivo:
- transformar evidencia cruda en información usable por el expediente

Capacidades mínimas:
- extracción de texto en PDF e imagen
- transcripción de audio
- resumen estructurado de evidencia
- clasificación por tipo de prueba
- detección de duplicados o baja calidad

5.7. Checklist de suficiencia del expediente
Objetivo:
- validar si el caso tiene soporte mínimo para avanzar

Debe evaluar al menos:
- prueba de parentesco o vínculo con el menor
- hechos básicos del incumplimiento o ausencia de aporte
- soporte mínimo de necesidad del menor
- soporte disponible sobre capacidad económica del obligado o sus indicios
- coherencia entre relato, pruebas y objetivo judicial

Resultado:
- faltantes críticos
- faltantes recomendados
- riesgos o inconsistencias
- siguiente mejor paso guiado

5.8. Recuperación jurídica tipo RAG
Objetivo:
- usar IA y retrieval para recuperar normas, criterios y citas relevantes sin pedir filtros expertos al usuario

Reglas:
- la persona usuaria no elige `authority` ni `document_type`
- el sistema decide la recuperación según hechos, objetivo judicial y checklist
- el KB se usa como fuente jurídica canónica recuperable

5.9. Armado guiado del expediente
Objetivo:
- ensamblar un borrador jurídicamente estructurado y revisable

Salidas mínimas:
- resumen del caso
- hechos
- pretensiones
- fundamentos jurídicos con citas
- lista de anexos
- observaciones sobre faltantes

5.10. Revisión y cierre operativo
Objetivo:
- conservar trazabilidad y permitir evolución del caso

Estados mínimos futuros:
- `draft`
- `needs_evidence`
- `ready_for_review`
- `ready_for_filing`
- `filed`
- `closed`

6. Reglas UX del workflow
- El lenguaje visible debe ser para personas no especialistas.
- La UI no debe pedir clasificación jurídica experta.
- La UI debe explicar qué hace la IA y qué no hace todavía.
- El sistema debe pedir evidencia faltante con lenguaje concreto y accionable.

7. Relación con memoria de aplicación
- Cada caso debe conservar memoria persistente propia.
- La memoria del caso no es el KB jurídico.
- La memoria del caso puede registrar ampliaciones del relato, nuevas pruebas y versiones del expediente.

8. Slice aprobado inmediato
Nombre del slice:
- `expediente_guiado_con_orquestacion_determinista`

Objetivo:
- introducir una capa explícita de agentes internos y orquestación desde el inicio del expediente guiado
- dejar el flujo actual del caso apoyado por una secuencia determinista de agentes reutilizables antes de ampliar autonomía o multiagente

Regla de este slice:
- los agentes iniciales no usan tool use autónomo ni planificación abierta
- la orquestación inicial es determinista y vive dentro del backend actual
- los contratos HTTP públicos pueden mantenerse estables mientras se reorganiza la ejecución interna

Alcance obligatorio de la primera fase:
- `backend/src/agents` con agentes internos para ingestión de evidencia, proyección de datos del caso, checklist y dossier
- `backend/src/orchestrator/case_workflow_orchestrator.py` integrado al runtime vigente
- rutas del expediente apoyadas en la orquestación interna para `evidence`, `checklist` y `dossier`
- pruebas unitarias específicas de la capa de orquestación

Capacidades mínimas de agentes iniciales:
- `EvidenceIntakeAgent`: ejecuta análisis, clasificación, moderación, sanitización y persistencia de anexos
- `CaseDataProjectionAgent`: consolida identidades o datos del caso derivados desde documentos
- `ChecklistAgent`: encapsula la evaluación de suficiencia del expediente
- `DossierAgent`: encapsula la generación y descarga del expediente Word

Resultado esperado de esta fase:
- el proyecto deja de hablar de agentes solo como intención futura y pasa a tener una fundación implementada de agentes y orquestación
- la ampliación posterior a intake guiado profundo, evidencia expandida o memoria del caso parte sobre esa base

Criterio de aceptación:
- la arquitectura vigente lista los módulos de agentes y orquestación realmente existentes
- la suite backend cubre la capa nueva sin romper contratos actuales
- `TRACEABILITY_MATRIX.md` refleja la implementación de esa fundación

Expansión aprobada después de esta fase:
- intake guiado más profundo
- evidencia multimodal ampliada
- recuperación jurídica más contextual sin filtros expertos en UI
- evolución posterior hacia colas específicas de expediente o memoria persistente del caso

9. Fuera de alcance del flujo principal inicial
- conciliación obligatoria como puerta de entrada
- arreglos extrajudiciales como supuesto por defecto
- ejecución como flujo inicial
- aprendizaje implícito no auditado a partir de casos reales
- agentes autónomos con decisiones jurídicas propias
- multiagente con herramientas externas no auditadas