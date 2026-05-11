from dataclasses import dataclass


@dataclass(frozen=True)
class LocalKbCorpusEntry:
    file_name: str
    source_url: str
    source_title: str
    authority: str
    document_type: str
    uso_expediente: str
    priority_level: str
    normative_weight: str
    validation_basis: tuple[str, ...]
    jurisprudence_preference: str | None = None
    precedent_level: str | None = None
    publisher_name: str | None = None
    co_authorities: tuple[str, ...] = ()
    filing_authority: str | None = None
    topic_tags: tuple[str, ...] = ()
    jurisdiction: str = "CO"


LOCAL_KB_CORPUS: tuple[LocalKbCorpusEntry, ...] = (
    LocalKbCorpusEntry(
        file_name="Constitución_Política_1_de_1991_Asamblea_Nacional_Constituyente.pdf",
        source_url="kb://local/constitucion-politica-1991",
        source_title="Constitución Política de 1991",
        authority="ESTADO_COLOMBIANO",
        document_type="constitucion",
        uso_expediente="fundamento_principal",
        priority_level="alta",
        normative_weight="maxima",
        validation_basis=("constitucion",),
        topic_tags=("familia", "alimentos", "interes_superior_nino"),
    ),
    LocalKbCorpusEntry(
        file_name="codigo_civil_colombia.pdf",
        source_url="kb://local/codigo-civil-colombia",
        source_title="Código Civil Colombiano",
        authority="CONGRESO_REPUBLICA",
        document_type="codigo_sustantivo",
        uso_expediente="fundamento_principal",
        priority_level="alta",
        normative_weight="alta",
        validation_basis=("codigo",),
        topic_tags=("alimentos", "obligacion_alimentaria", "articulo_411"),
    ),
    LocalKbCorpusEntry(
        file_name="codigoinfancialey1098.pdf",
        source_url="kb://local/codigo-infancia-1098",
        source_title="Código de Infancia y Adolescencia",
        authority="CONGRESO_REPUBLICA",
        document_type="codigo_especial",
        uso_expediente="fundamento_principal",
        priority_level="alta",
        normative_weight="alta",
        validation_basis=("codigo",),
        publisher_name="ICBF",
        co_authorities=("ICBF",),
        topic_tags=("infancia", "adolescencia", "alimentos"),
    ),
    LocalKbCorpusEntry(
        file_name="Ley_1564_de_2012.pdf",
        source_url="kb://local/ley-1564-2012",
        source_title="Ley 1564 de 2012",
        authority="CONGRESO_REPUBLICA",
        document_type="ley_procesal",
        uso_expediente="soporte_procedimental",
        priority_level="alta",
        normative_weight="alta",
        validation_basis=("ley",),
        topic_tags=("proceso", "familia", "alimentos"),
    ),
    LocalKbCorpusEntry(
        file_name="Ley_2541_de_2025_Congreso_de_la_República.pdf",
        source_url="kb://local/ley-2541-2025",
        source_title="Ley 2541 de 2025",
        authority="CONGRESO_REPUBLICA",
        document_type="ley_modificatoria",
        uso_expediente="soporte_procedimental",
        priority_level="alta",
        normative_weight="alta",
        validation_basis=("ley",),
        topic_tags=("ejecucion", "titulos", "alimentos"),
    ),
    LocalKbCorpusEntry(
        file_name="Ley_2220_de_2022.pdf",
        source_url="kb://local/ley-2220-2022",
        source_title="Ley 2220 de 2022",
        authority="CONGRESO_REPUBLICA",
        document_type="ley_especial",
        uso_expediente="soporte_procedimental",
        priority_level="alta",
        normative_weight="alta",
        validation_basis=("ley",),
        topic_tags=("conciliacion", "familia", "alimentos"),
    ),
    LocalKbCorpusEntry(
        file_name="Ley_2097_de_2021.pdf",
        source_url="kb://local/ley-2097-2021",
        source_title="Ley 2097 de 2021",
        authority="CONGRESO_REPUBLICA",
        document_type="ley_especial",
        uso_expediente="soporte_procedimental",
        priority_level="alta",
        normative_weight="alta",
        validation_basis=("ley",),
        topic_tags=("redam", "incumplimiento", "alimentos"),
    ),
    LocalKbCorpusEntry(
        file_name="concepto_icbf_0000025_2021.pdf",
        source_url="kb://local/concepto-icbf-25-2021",
        source_title="Concepto ICBF 0000025 de 2021",
        authority="ICBF",
        document_type="concepto_juridico",
        uso_expediente="apoyo_contextual",
        priority_level="media",
        normative_weight="media",
        validation_basis=("concepto",),
        topic_tags=("alimentos", "ascendientes", "cuota_alimentaria"),
    ),
    LocalKbCorpusEntry(
        file_name="Lineamiento_Tecnico_ICBF.pdf",
        source_url="kb://local/lineamiento-tecnico-icbf",
        source_title="Lineamiento Técnico ICBF",
        authority="ICBF",
        document_type="lineamiento_tecnico",
        uso_expediente="guia_operativa",
        priority_level="media",
        normative_weight="media",
        validation_basis=("lineamiento",),
        publisher_name="ICBF",
        topic_tags=("icbf", "alimentos", "proteccion_integral"),
    ),
    LocalKbCorpusEntry(
        file_name="Lineamientos Tecnico operativos Comisarias de Familia  (1).pdf",
        source_url="kb://local/lineamientos-comisarias-familia",
        source_title="Lineamientos Técnico Operativos de Comisarías de Familia",
        authority="MINJUSTICIA_PNUD",
        document_type="lineamiento_tecnico",
        uso_expediente="guia_operativa",
        priority_level="media",
        normative_weight="media",
        validation_basis=("lineamiento",),
        topic_tags=("comisarias", "familia", "ruta_institucional"),
    ),
    LocalKbCorpusEntry(
        file_name="ABC-Comisarias-de-Familia-para-Autoridades-Territoriales.pdf",
        source_url="kb://local/abc-comisarias-familia",
        source_title="ABC Comisarías de Familia para Autoridades Territoriales",
        authority="MATERIAL_INSTITUCIONAL_NO_IDENTIFICADO",
        document_type="cartilla_institucional",
        uso_expediente="guia_operativa",
        priority_level="media",
        normative_weight="media_baja",
        validation_basis=("lineamiento",),
        topic_tags=("comisarias", "autoridades_territoriales"),
    ),
    LocalKbCorpusEntry(
        file_name="Guía Pedagógica para Comisarías de Familia.pdf",
        source_url="kb://local/guia-pedagogica-comisarias",
        source_title="Guía Pedagógica para Comisarías de Familia",
        authority="MINJUSTICIA",
        document_type="guia_pedagogica",
        uso_expediente="guia_operativa",
        priority_level="media",
        normative_weight="media_baja",
        validation_basis=("guia",),
        topic_tags=("comisarias", "familia", "orientacion"),
    ),
    LocalKbCorpusEntry(
        file_name="Paralelo sobre la Conciliación en Derecho.pdf",
        source_url="kb://local/paralelo-conciliacion-derecho",
        source_title="Paralelo sobre la Conciliación en Derecho",
        authority="AUTOR_DOCTRINAL_NO_OFICIAL",
        document_type="documento_comparativo",
        uso_expediente="apoyo_contextual",
        priority_level="baja",
        normative_weight="baja",
        validation_basis=("doctrina",),
        topic_tags=("conciliacion", "comparativo", "familia"),
    ),
    LocalKbCorpusEntry(
        file_name="m6-2.pdf",
        source_url="kb://local/modulo-conciliacion-familia",
        source_title="Módulo de Formación Judicial sobre Conciliación en Familia",
        authority="CONSEJO_SUPERIOR_JUDICATURA",
        document_type="modulo_formacion_judicial",
        uso_expediente="apoyo_contextual",
        priority_level="media",
        normative_weight="media",
        validation_basis=("doctrina",),
        topic_tags=("formacion_judicial", "conciliacion", "familia"),
    ),
    LocalKbCorpusEntry(
        file_name="circular-unica-superintendencia-subsidio-familiar_0.pdf",
        source_url="kb://local/circular-unica-subsidio-familiar",
        source_title="Circular Única de la Superintendencia del Subsidio Familiar",
        authority="SUPER_SUBSIDIO_FAMILIAR",
        document_type="circular_administrativa",
        uso_expediente="apoyo_contextual",
        priority_level="media",
        normative_weight="media",
        validation_basis=("circular",),
        topic_tags=("subsidio_familiar", "cajas_compensacion", "ingresos"),
    ),
)


LOCAL_KB_CORPUS_INDEX = {entry.file_name: entry for entry in LOCAL_KB_CORPUS}