Especificación Funcional Vigente – Pasofirme

1. Objetivo del producto
Pasofirme es un sistema para asistir la preparación de expedientes de demanda de manutención de menores en Colombia.

2. Objetivo del slice vigente
El slice vigente no automatiza aún el ciclo completo del expediente extremo a extremo.
El slice vigente combina:
- base jurídica recuperable del knowledge base
- intake persistente mínimo del expediente
- evidencia inicial y checklist básico
- generación inicial de expediente Word descargable

3. Alcance vigente
La capacidad funcional aprobada hoy incluye la fundación del knowledge base legal y el primer slice operativo del expediente.

El corpus local aprobado del knowledge base se gobierna en `KB_CORPUS.md`.

Incluye:
- reconocer el corpus local `KB/` como base jurídica aprobada del repositorio
- registrar fuentes públicas curadas
- validar que una fuente pertenezca a la allowlist aprobada
- descargar HTML o PDF desde fuentes permitidas
- extraer texto normalizado
- calcular `content_hash`
- reindexar contenido en `kb_chunks`
- buscar por semántica con filtros
- devolver citas reutilizables
- abrir un caso persistente con número de control
- actualizar intake básico del caso
- registrar evidencia inicial, incluyendo audio
- transcribir audio como soporte del expediente
- evaluar checklist básico de suficiencia
- generar una primera versión descargable del expediente Word con anexos y citas del KB

4. Componentes funcionales vigentes
4.1. SourceRegistry
Responsabilidad:
- registrar o actualizar una fuente permitida
- conservar autoridad, URL, tipo documental y metadatos mínimos

4.2. SourceIngestion
Responsabilidad:
- descargar contenido de la fuente
- limpiar ruido institucional
- calcular hash de contenido
- decidir si el contenido cambió

4.3. KbIndexing
Responsabilidad:
- segmentar texto útil
- generar embeddings
- persistir chunks y metadatos

4.4. KbSearch
Responsabilidad:
- recuperar fragmentos relevantes
- aplicar filtros por autoridad, etapa y uso requerido

4.5. CitationBuilder
Responsabilidad:
- transformar resultados de búsqueda en citas estructuradas

4.6. CaseIntake
Responsabilidad:
- abrir y actualizar el caso persistente
- conservar un número de control interno del expediente

4.7. EvidenceIntake
Responsabilidad:
- registrar evidencia inicial documental o de audio
- extraer texto o transcribir cuando aplique

4.8. ExpedienteChecklist
Responsabilidad:
- validar faltantes críticos y recomendados antes del borrador

4.9. DossierGeneration
Responsabilidad:
- componer una versión descargable del expediente Word usando intake, evidencia y citas del KB
- numerar anexos y referencias cruzadas básicas para revisión humana

5. Entradas y salidas vigentes
Entradas principales:
- archivos PDF del corpus local `KB/`
- URL de fuente curada
- metadatos jurídicos básicos
- consulta de búsqueda

Salidas principales:
- estado de ingestión
- detalle de fuente
- resultados de búsqueda
- citas estructuradas
- número de control del expediente
- evidencia procesada
- checklist de suficiencia
- expediente Word descargable

6. Restricciones vigentes
- Solo se admiten dominios aprobados.
- Solo se admite contenido necesario para el knowledge base jurídico.
- El corpus del knowledge base puede provenir de dos orígenes aprobados: `KB/` como corpus local y fuentes web curadas.
- Las rutas vigentes del slice inicial de expediente sí están documentadas; el pipeline experto completo y la automatización integral siguen fuera del contrato actual.
- Clerk sigue siendo una decisión de producto, pero no es parte del runtime vigente.
- La memoria de aplicación persistente completa no es parte del slice vigente.

7. Regla de separación
- Este archivo describe únicamente el alcance implementado hoy.
- El siguiente slice aprobado se documenta en `FLOWS.md`.
- Las capacidades `planned` del producto no deben declararse aquí como contrato vigente.
