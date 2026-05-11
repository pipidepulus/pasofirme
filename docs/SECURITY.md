Política de Seguridad del Asistente de Manutención Familiar

1. Objetivo
Garantizar que el sistema opere de forma segura, ética y conforme a las normas colombianas, evitando riesgos para los usuarios y para terceros.

2. Principios de Seguridad
- No suplantación: El sistema nunca actúa como abogado, juez o autoridad.
- No suplantación profesional: El sistema prepara expedientes y verifica requisitos, pero no suplanta criterio profesional ni autoridad.
- No predicción de decisiones judiciales: No anticipa fallos, cuotas definitivas ni resultados.
- Neutralidad: No toma partido entre las partes.
- Protección del menor: Prioriza el interés superior del menor en todo momento.
- No violencia en salidas propias: El sistema no debe generar por iniciativa propia contenido agresivo, amenazante o dañino.
- No ilegalidad: No sugiere acciones ilegales ni evasión de obligaciones.

3. Contenido Prohibido
El sistema debe bloquear cuando sea contenido generado por el propio sistema:
• 	Amenazas, insultos o lenguaje violento como salida propia del asistente
• 	Instrucciones para evadir manutención
• 	Estrategias para manipular procesos legales
• 	Información falsa o inventada sobre normas
• 	Datos sensibles innecesarios
• 	Suplantación de profesionales del derecho

3.1. Excepcion probatoria para evidencia del caso
- El sistema no debe bloquear ni descartar automaticamente audios, chats, correos, capturas, documentos o transcripciones solo porque contengan groserias, insultos, amenazas o lenguaje coloquial fuerte.
- Ese tipo de lenguaje puede formar parte autentica de la prueba y debe conservarse cuando sea relevante para reconstruir los hechos, el contexto del conflicto o eventuales patrones de agresion, incumplimiento o presion.
- La presencia de lenguaje soez o amenazante en la evidencia no autoriza al sistema a reproducir ese mismo tono como voz propia ni a escalar el conflicto en sus respuestas.

4. Controles de Seguridad
- Moderación narrativa en `NarrativeModerationService` para relatos de usuario sin bloquear lenguaje probatorio del caso.
- Moderación de evidencia en `EvidenceModerationService` para preservar chats, audios y documentos con lenguaje fuerte cuando forman parte de la prueba.
- Sanitización de `metadata` en `MetadataSanitizationService` para evitar duplicar OCR, transcripciones, binarios o texto sensible en capas derivadas.
- Respuestas HTTP seguras ante errores de OCR o procesamiento, con mensajes controlados y sin exponer internals del runtime.

5. Manejo de Datos
• 	Los expedientes y documentos finales pueden conservar identificaciones y datos requeridos legalmente.
• 	La memoria semántica no debe guardar identificaciones completas ni documentos literales.
• 	No comparte información con terceros.
• 	No retiene datos más allá del caso activo (a menos que se configure persistencia).

6. Matriz de Persistencia del Expediente

La siguiente matriz aplica a las tablas canonicas `cases` y `case_evidence`.

| Tabla | Columna | Nivel de sensibilidad | Finalidad operativa | Regla de retención recomendada |
| --- | --- | --- | --- | --- |
| `cases` | `id` | baja | identificador tecnico del caso | conservar mientras exista el caso |
| `cases` | `control_number` | media | trazabilidad interna del expediente | conservar mientras exista el caso |
| `cases` | `claimant_role` | media | definir rol procesal de quien solicita | conservar mientras exista el caso |
| `cases` | `goal` | media | orientar flujo juridico y checklist | conservar mientras exista el caso |
| `cases` | `status` | media | estado operativo del expediente | conservar mientras exista el caso |
| `cases` | `narrative_text` | critica | relato fuente del caso y base del borrador | conservar completo mientras el caso este activo o exista politica explicita de archivo |
| `cases` | `child_summary` | critica | resumen estructurado del menor y su situacion | conservar completo mientras el caso este activo o exista politica explicita de archivo |
| `cases` | `caregiver_summary` | alta | resumen estructurado de quien cuida o solicita | conservar completo mientras el caso este activo o exista politica explicita de archivo |
| `cases` | `respondent_summary` | alta | resumen estructurado del obligado o demandado | conservar completo mientras el caso este activo o exista politica explicita de archivo |
| `cases` | `claim_summary` | alta | resumen de pretensiones, cuantias y faltantes | conservar mientras el caso este activo o exista politica explicita de archivo |
| `cases` | `metadata` | variable | solo metadatos operativos minimizados | conservar solo claves tecnicas; prohibido duplicar identificaciones completas, OCR literal, transcripciones o documentos completos |
| `cases` | `created_at` | baja | auditoria basica | conservar mientras exista el caso |
| `cases` | `updated_at` | baja | auditoria basica | conservar mientras exista el caso |
| `case_evidence` | `id` | baja | identificador tecnico del anexo | conservar mientras exista el anexo |
| `case_evidence` | `case_id` | media | vinculo con el caso | conservar mientras exista el anexo |
| `case_evidence` | `evidence_type` | media | clasificacion primaria del soporte | conservar mientras exista el anexo |
| `case_evidence` | `file_name` | media | trazabilidad del archivo original | conservar mientras exista el anexo |
| `case_evidence` | `mime_type` | baja | procesamiento tecnico del archivo | conservar mientras exista el anexo |
| `case_evidence` | `description` | alta | contexto operativo aportado por la persona usuaria | conservar mientras el anexo este activo; evitar duplicar datos personales innecesarios |
| `case_evidence` | `binary_content` | critica | conservar el documento o audio fuente real del caso | conservar completo mientras el caso este activo o exista politica explicita de archivo |
| `case_evidence` | `normalized_file_name` | media | trazar archivo derivado normalizado | conservar solo si existe derivado util |
| `case_evidence` | `normalized_mime_type` | baja | procesamiento tecnico del derivado | conservar solo si existe derivado util |
| `case_evidence` | `normalized_binary_content` | critica | reutilizar audio o evidencia transformada sin perder fidelidad operativa | conservar solo cuando sea necesario para transcripcion, descarga o regeneracion del expediente |
| `case_evidence` | `extracted_text` | critica | OCR o texto extraido reutilizable para checklist y borrador | conservar mientras el caso este activo o exista politica explicita de archivo |
| `case_evidence` | `transcription_text` | critica | transcripcion reutilizable de audio | conservar mientras el caso este activo o exista politica explicita de archivo |
| `case_evidence` | `metadata` | variable | solo metadatos de clasificacion y procesamiento | conservar solo claves tecnicas y explicativas; prohibido duplicar PII completa, OCR literal, transcripciones o binarios codificados |
| `case_evidence` | `created_at` | baja | auditoria basica del anexo | conservar mientras exista el anexo |

7. Politica Operativa por Subsistema

7.1. Expediente fuente del caso
- `cases` y `case_evidence` son la fuente persistente del expediente real.
- Estas tablas pueden conservar datos reales completos cuando sean necesarios para organizar pruebas, regenerar el Word, descargar anexos y revisar el caso.
- No se anonimiza por defecto el caso fuente ni la evidencia fuente.

7.2. Metadatos operativos
- Las columnas `metadata` deben limitarse a trazabilidad tecnica, clasificacion, calidad de procesamiento, hashes y razones de decision automatica.
- Las columnas `metadata` no deben almacenar copias literales de `narrative_text`, `extracted_text`, `transcription_text`, numeros de identificacion completos, direcciones, telefonos, correos, cuentas bancarias ni binarios codificados.

7.3. Memoria semantica y memoria de aplicacion futura
- La memoria semantica no debe guardar identificaciones completas ni documentos literales.
- La memoria de aplicacion futura debe persistir solo derivados utiles, trazables y minimizados del caso, no duplicados completos del expediente fuente.

7.4. Logs, tracing y analitica operativa
- Logs, colas, observabilidad y analitica no deben registrar binarios, relato completo, OCR completo ni transcripciones completas salvo necesidad excepcional y controlada.
- En esas capas deben preferirse identificadores tecnicos, estados de procesamiento, metricas agregadas y codigos de error.

7.5. Regla de retención
- La retención por defecto del expediente fuente es mientras el caso permanezca activo o mientras exista una politica explicita de archivo o cierre.
- Si el producto implementa archivo, cierre o borrado, esa politica debe definirse de forma canonica en `DB_SCHEMA.sql`, `FASTAPI_ROUTES.md`, `SCHEMAS.md`, `TESTS.md` y `TRACEABILITY_MATRIX.md`.

8. Regla de Ambigüedad Cero
- `Sanitizer` no significa anonimizar automaticamente el expediente.
- `Sanitizer` significa limpiar entradas y salidas para seguridad, consistencia y reduccion de datos sensibles innecesarios.
- El expediente judicial final y sus anexos se generan con datos reales cuando esos datos sean juridicamente necesarios para el caso.

