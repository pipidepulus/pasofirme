import Link from "next/link";

export default function HomePage() {
  return (
    <div className="home-screen">
      <section className="hero-panel">
        <h1>Abre un caso nuevo o retoma uno existente.</h1>
        <p className="hero-copy-text">Primero elije que quieres hacer; el sistema te guiará.</p>
        <div className="cta-row">
          <Link className="btn-primary" href="/casos/nuevo/paso-1">
            Iniciar caso
          </Link>
          <Link className="btn-secondary" href="/casos">
            Consultar caso
          </Link>
        </div>
      </section>

      <section className="home-grid">
        <article className="content-panel">
          <p className="eyebrow">Qué puedes hacer aquí</p>
          <div className="card-grid card-grid-2">
            <div className="feature-card">
              <strong>Iniciar caso</strong>
              <p>Empiezas un expediente nuevo con un flujo secuencial: un paso por pantalla y una decisión clara por momento.</p>
            </div>
            <div className="feature-card">
              <strong>Consultar caso</strong>
              <p>Buscas por número de control, abres tarjetas existentes y retomas el trabajo sin reiniciar el proceso.</p>
            </div>
            <div className="feature-card">
              <strong>Qué hace la IA</strong>
              <p>Ayuda con checklist, recuperación jurídica y armado guiado del borrador usando el caso y sus soportes.</p>
            </div>
            <div className="feature-card">
              <strong>Qué no hace</strong>
              <p>No reemplaza a un abogado ni toma decisiones autónomas sobre la estrategia judicial del caso.</p>
            </div>
          </div>
        </article>
      </section>
    </div>
  );
}
