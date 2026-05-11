Corpus Jurídico del Knowledge Base – Pasofirme

1. Propósito
Este documento gobierna el corpus local del knowledge base contenido en `KB/`.
Define clasificación jurídica, autoridad emisora o fuente jurídica principal de validación, valor documental, shape operativo de metadatos y uso esperado dentro del expediente.

2. Reglas de gobierno
- Un PDF del corpus no debe ingresar al knowledge base sin clasificación mínima.
- La autoridad emisora o fuente jurídica principal de validación debe quedar explícita.
- El uso en el expediente debe distinguir entre fundamento principal, apoyo procedimental, guía operativa o material auxiliar.
- Los documentos de baja jerarquía normativa no sustituyen ley ni constitución.

3. Niveles de uso en el expediente
- `fundamento_principal`: norma base o fuente interpretativa fuerte para sustento jurídico.
- `soporte_procedimental`: regula trámite, competencia o ejecución procesal.
- `guia_operativa`: orienta actuación administrativa o práctica institucional.
- `apoyo_contextual`: material doctrinal o pedagógico útil, pero no principal para sustento normativo.

3.1. Códigos operativos de `document_type`
- `constitucion`
- `codigo_sustantivo`
- `codigo_especial`
- `sentencia`
- `jurisprudencia`
- `providencia_judicial`
- `ley_procesal`
- `ley_especial`
- `ley_modificatoria`
- `concepto_juridico`
- `lineamiento_tecnico`
- `cartilla_institucional`
- `guia_pedagogica`
- `modulo_formacion_judicial`
- `documento_comparativo`
- `circular_administrativa`

3.2. Códigos operativos de `authority`
- `ESTADO_COLOMBIANO`
- `CONGRESO_REPUBLICA`
- `CORTE_CONSTITUCIONAL`
- `CORTE_SUPREMA_JUSTICIA`
- `CONSEJO_ESTADO`
- `ICBF`
- `MINJUSTICIA`
- `MINJUSTICIA_PNUD`
- `CONSEJO_SUPERIOR_JUDICATURA`
- `SUPER_SUBSIDIO_FAMILIAR`
- `MATERIAL_INSTITUCIONAL_NO_IDENTIFICADO`
- `AUTOR_DOCTRINAL_NO_OFICIAL`

3.3. Shape operativo mínimo por fuente
Cada registro del corpus local debe poder mapearse a:

```json
{
	"source_url": "kb://local/<slug>",
	"source_origin": "local_seed",
	"source_path": "KB/<archivo>.pdf",
	"authority": "AUTHORITY_CODE",
	"document_type": "DOCUMENT_TYPE_CODE",
	"uso_expediente": "fundamento_principal|soporte_procedimental|guia_operativa|apoyo_contextual",
	"priority_level": "alta|media|baja",
	"normative_weight": "maxima|alta|media|media_baja|baja",
	"jurisprudence_preference": "preferente|complementaria|null",
	"precedent_level": "alta_corte|tribunal|juzgado|analitica|null",
	"validation_basis": ["ley|codigo|constitucion|concepto|lineamiento|doctrina"],
	"publisher_name": "string|null",
	"co_authorities": ["..."]
}
```

3.4. Capa explícita de jurisprudencia preferente
- Cuando el corpus incluya providencias o sentencias, deben marcarse explícitamente con `document_type` judicial, `authority` judicial y `metadata.jurisprudence_preference`.
- `jurisprudence_preference=preferente` se reserva para precedentes que deben salir antes que conceptos, lineamientos o doctrina cuando sean semánticamente relevantes.
- `precedent_level` distingue si el precedente proviene de alta corte, tribunal, juzgado o si el artefacto es solo analítico sobre jurisprudencia.
- Si el corpus no contiene todavía jurisprudencia real indexada, estos campos pueden permanecer nulos; no deben usarse para disfrazar materiales doctrinales o administrativos como precedentes.

4. Inventario clasificado

| Archivo | `source_url` canónica | `document_type` | `authority` | Jerarquía práctica | `uso_expediente` | Observación |
|---|---|---|---|---|---|---|
| `Constitución_Política_1_de_1991_Asamblea_Nacional_Constituyente.pdf` | `kb://local/constitucion-politica-1991` | `constitucion` | `ESTADO_COLOMBIANO` | máxima | `fundamento_principal` | Fuente primaria de validación constitucional; la Asamblea Nacional Constituyente queda solo como contexto histórico del documento |
| `codigo_civil_colombia.pdf` | `kb://local/codigo-civil-colombia` | `codigo_sustantivo` | `CONGRESO_REPUBLICA` | alta | `fundamento_principal` | Fuente primaria de validación legal sobre obligación alimentaria y personas obligadas |
| `codigoinfancialey1098.pdf` | `kb://local/codigo-infancia-1098` | `codigo_especial` | `CONGRESO_REPUBLICA` | alta | `fundamento_principal` | Marco central de protección integral; el editor divulgativo puede quedar en `publisher_name=ICBF` |
| `Ley_1564_de_2012.pdf` | `kb://local/ley-1564-2012` | `ley_procesal` | `CONGRESO_REPUBLICA` | alta | `soporte_procedimental` | Código General del Proceso; fuente primaria de validación procesal |
| `Ley_2541_de_2025_Congreso_de_la_República.pdf` | `kb://local/ley-2541-2025` | `ley_modificatoria` | `CONGRESO_REPUBLICA` | alta | `soporte_procedimental` | Ajusta ejecución y entrega anticipada de títulos en procesos ejecutivos por alimentos |
| `Ley_2220_de_2022.pdf` | `kb://local/ley-2220-2022` | `ley_especial` | `CONGRESO_REPUBLICA` | alta | `soporte_procedimental` | Estatuto de conciliación; fuente legal primaria para escenarios previos o alternos al litigio |
| `Ley_2097_de_2021.pdf` | `kb://local/ley-2097-2021` | `ley_especial` | `CONGRESO_REPUBLICA` | alta | `soporte_procedimental` | REDAM; útil para incumplimiento y coerción posterior en obligaciones alimentarias |
| `concepto_icbf_0000025_2021.pdf` | `kb://local/concepto-icbf-25-2021` | `concepto_juridico` | `ICBF` | media | `apoyo_contextual` | Soporte normativo secundario e interpretación administrativa útil sobre fijación y aumento de cuota alimentaria y obligación de ascendientes |
| `Lineamiento_Tecnico_ICBF.pdf` | `kb://local/lineamiento-tecnico-icbf` | `lineamiento_tecnico` | `ICBF` | media | `guia_operativa` | Lineamiento institucional adicional de ICBF; útil para criterios operativos y protección integral, no sustituye ley ni código |
| `Lineamientos Tecnico operativos Comisarias de Familia  (1).pdf` | `kb://local/lineamientos-comisarias-familia` | `lineamiento_tecnico` | `MINJUSTICIA_PNUD` | media | `guia_operativa` | Orienta funcionamiento de comisarías de familia y ruta institucional |
| `ABC-Comisarias-de-Familia-para-Autoridades-Territoriales.pdf` | `kb://local/abc-comisarias-familia` | `cartilla_institucional` | `MATERIAL_INSTITUCIONAL_NO_IDENTIFICADO` | media-baja | `guia_operativa` | Material institucional divulgativo sobre comisarías, pero sin emisor formal suficientemente identificado en el artefacto disponible |
| `Guía Pedagógica para Comisarías de Familia.pdf` | `kb://local/guia-pedagogica-comisarias` | `guia_pedagogica` | `MINJUSTICIA` | media-baja | `guia_operativa` | Relevante para actuación en comisarías; más fuerte para violencia intrafamiliar que para alimentos en sentido estricto |
| `Paralelo sobre la Conciliación en Derecho.pdf` | `kb://local/paralelo-conciliacion-derecho` | `documento_comparativo` | `AUTOR_DOCTRINAL_NO_OFICIAL` | baja | `apoyo_contextual` | Documento comparativo con comentarios; útil como apoyo interpretativo, no reemplaza fuente legal oficial |
| `m6-2.pdf` | `kb://local/modulo-conciliacion-familia` | `modulo_formacion_judicial` | `CONSEJO_SUPERIOR_JUDICATURA` | media | `apoyo_contextual` | Material formativo sobre conciliación en derecho de familia; útil para criterios prácticos, no como fuente normativa primaria |
| `circular-unica-superintendencia-subsidio-familiar_0.pdf` | `kb://local/circular-unica-subsidio-familiar` | `circular_administrativa` | `SUPER_SUBSIDIO_FAMILIAR` | media | `apoyo_contextual` | Útil cuando el expediente requiera interpretar subsidio familiar, cajas de compensación o ingresos relacionados |

5. Uso recomendado por capa jurídica

5.1. Base normativa principal
- Constitución Política
- Código Civil
- Código de Infancia y Adolescencia
- Ley 1564 de 2012
- Ley 2541 de 2025
- Ley 2220 de 2022
- Ley 2097 de 2021

5.2. Interpretación institucional relevante
- Concepto ICBF 25 de 2021
- Lineamiento Técnico ICBF

5.3. Ruta administrativa y operativa
- Lineamientos técnico-operativos de comisarías
- ABC de comisarías
- Guía pedagógica para comisarías

5.4. Apoyo doctrinal o contextual
- Paralelo sobre conciliación en derecho
- Modelo de demanda ejecutiva
- m6-2
- Circular única de subsidio familiar

6. Reglas de indexación sugeridas
- Prioridad alta de recuperación: base normativa principal.
- Prioridad media-alta: interpretación institucional relevante como soporte normativo secundario.
- Prioridad media: ruta administrativa y operativa.
- Prioridad baja: apoyo doctrinal o contextual.
- El ranking semántico futuro debe poder filtrar por `document_type`, `authority` y `uso_expediente`.
- El ranking implementado debe poder aplicar una preferencia explícita por jurisprudencia real mediante `jurisprudence_preference` y `precedent_level` cuando esos metadatos existan.
- `authority` debe representar la autoridad emisora o la fuente jurídica principal de validación del documento.
- Las leyes, códigos y constitución son la base primaria de validación jurídica del knowledge base.
- Los conceptos y materiales ICBF actúan como soporte normativo secundario y no desplazan la ley como validación primaria.
- La edición, compilación o publicación secundaria debe viajar en `metadata.publisher_name`.
- No debe usarse una categoría comodín si el documento permite una clasificación más precisa.

7. Pendientes del slice KB
- Incorporar estos PDFs locales a `kb_sources` y `kb_chunks` con metadatos homogéneos.
- Añadir `uso_expediente` y nivel de prioridad al metadata indexado.
- Diferenciar explícitamente autoridad formal y editor o repositorio de origen cuando no coincidan.

8. Ajuste implementado del slice KB
La importación formal del corpus local `KB/` hacia `kb_sources` y `kb_chunks` ya forma parte del slice KB implementado.

Debe respetar estas reglas:
- `source_url` canónica con esquema `kb://local/<slug>`
- `metadata.source_origin=local_seed`
- `metadata.source_path=KB/<archivo>.pdf`
- `metadata.stage` y `metadata.required_for` pueden quedar nulos en fuentes jurídicas generales del corpus local; el retrieval debe seguir pudiendo recuperarlas aun cuando la consulta sí venga filtrada por etapa u objetivo
- `authority` según la autoridad o fuente jurídica principal de esta tabla
- `document_type` según esta tabla
- `metadata.co_authorities` opcional cuando exista coautoría, editor institucional o autoridad secundaria relevante
- `metadata.uso_expediente` obligatorio
- `metadata.priority_level` obligatorio
- `metadata.jurisprudence_preference` y `metadata.precedent_level` opcionales, pero obligatorios cuando la fuente sea jurisprudencial