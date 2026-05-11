"use client";

import Image from "next/image";
import Link from "next/link";
import { usePathname } from "next/navigation";
import type { ReactNode } from "react";

import pasofirmeLogo from "../../assets/pasofirme_logo.png";

const NAV_ITEMS = [
  {
    href: "/casos/nuevo/paso-1",
    title: "Iniciar caso",
    description: "Expediente nuevo.",
  },
  {
    href: "/casos",
    title: "Consultar caso",
    description: "Por número o estado.",
  },
  {
    href: "/ayuda",
    title: "Ayuda",
    description: "",
  },
];

function isActive(pathname: string, href: string): boolean {
  if (href === "/casos") {
    return pathname === "/casos" || (pathname.startsWith("/casos/") && !pathname.startsWith("/casos/nuevo"));
  }
  return pathname === href || pathname.startsWith(`${href}/`);
}

export function AppShell({ children }: { children: ReactNode }) {
  const pathname = usePathname();

  return (
    <div className="app-shell">
      <aside className="shell-sidebar">
        <div className="shell-brand" aria-label="Pasofirme">
          <div className="shell-brand-badge">
            <div className="shell-brand-mark shell-brand-mark-large">
              <Image src={pasofirmeLogo} alt="Paso Firme" priority width={136} height={136} />
            </div>
          </div>
        </div>

        <nav className="shell-nav" aria-label="Navegación principal">
          {NAV_ITEMS.map((item) => (
            <Link
              key={item.href}
              href={item.href}
              className={`shell-nav-link${isActive(pathname, item.href) ? " shell-nav-link-active" : ""}`}
            >
              <strong>{item.title}</strong>
              {item.description ? <span>{item.description}</span> : null}
            </Link>
          ))}
        </nav>
      </aside>

      <div className="shell-content">{children}</div>
    </div>
  );
}