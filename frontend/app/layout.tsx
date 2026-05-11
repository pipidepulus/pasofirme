import type { Metadata } from "next";
import type { ReactNode } from "react";

import { AppShell } from "./shared/app-shell";
import "./globals.css";

export const metadata: Metadata = {
  title: "Pasofirme",
  description: "Asistente para preparar soporte juridico inicial en demandas de alimentos",
  icons: {
    icon: [
      { url: "/icon.svg", type: "image/svg+xml" },
      { url: "/favicon.ico" },
    ],
    shortcut: "/favicon.ico",
  },
};

export default function RootLayout({ children }: { children: ReactNode }) {
  return (
    <html lang="es">
      <body>
        <AppShell>{children}</AppShell>
      </body>
    </html>
  );
}