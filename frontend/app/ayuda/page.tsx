export default function HelpPage() {
  return (
    <div className="help-screen">
      <section className="hero-panel screen-header">
        <p className="eyebrow">Ayuda</p>
        <h1>Manual breve para usar Pasofirme sin perderte dentro del flujo.</h1>
        <p className="hero-copy-text">Esta pantalla existe aparte para que la ayuda no compita con el trabajo principal del caso.</p>
      </section>

      <section className="card-grid card-grid-2">
        <article className="help-card">
          <strong>Cómo empezar</strong>
          <ul className="help-list">
            <li>Usa “Iniciar caso” cuando vas a abrir un expediente nuevo.</li>
            <li>Avanza un paso por pantalla.</li>
            <li>No necesitas escribir todo de una vez.</li>
          </ul>
        </article>
        <article className="help-card">
          <strong>Cómo consultar un caso</strong>
          <ul className="help-list">
            <li>Entra por “Consultar caso”.</li>
            <li>Busca por número de control o por texto del relato.</li>
            <li>Abre la tarjeta para retomar el expediente.</li>
          </ul>
        </article>
        <article className="help-card">
          <strong>Qué hace la IA</strong>
          <ul className="help-list">
            <li>Ayuda a revisar faltantes.</li>
            <li>Recupera citas jurídicas útiles del KB.</li>
            <li>Arma un borrador inicial del expediente.</li>
          </ul>
        </article>
        <article className="help-card">
          <strong>Qué no hace</strong>
          <ul className="help-list">
            <li>No reemplaza a un abogado.</li>
            <li>No decide sola la estrategia judicial.</li>
            <li>No convierte automáticamente cualquier evidencia en prueba suficiente.</li>
          </ul>
        </article>
      </section>
    </div>
  );
}