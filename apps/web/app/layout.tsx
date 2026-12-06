import type { Metadata } from "next";
import Link from "next/link";
import "./globals.css";

export const metadata: Metadata = {
  title: { default: "Ahorro PE — Compara precios en Perú", template: "%s | Ahorro PE" },
  description: "Compara precios de supermercados, bebés, tecnología y más. Historial y alertas.",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="es-PE">
      <body>
        <header className="top">
          <Link href="/" className="logo">Ahorro PE</Link>
          <form action="/buscar" className="search">
            <input name="q" placeholder="Buscar productos…" aria-label="Buscar" />
          </form>
        </header>
        <main>{children}</main>
      </body>
    </html>
  );
}
