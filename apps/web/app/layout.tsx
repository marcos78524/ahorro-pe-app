import type { Metadata, Viewport } from "next";
import Link from "next/link";
import SearchBox from "@/components/SearchBox";
import "./globals.css";

export const metadata: Metadata = {
  title: { default: "Ahorro PE — Compara precios en Perú", template: "%s | Ahorro PE" },
  description: "Compara precios entre Plaza Vea, Wong, Metro y más. Encuentra dónde está más barato.",
};

export const viewport: Viewport = {
  themeColor: [
    { media: "(prefers-color-scheme: light)", color: "#ffffff" },
    { media: "(prefers-color-scheme: dark)", color: "#0f1513" },
  ],
};

function Logo() {
  return (
    <Link href="/" className="logo" aria-label="Ahorro PE, inicio">
      <svg viewBox="0 0 32 32" className="logo-mark" aria-hidden>
        <rect width="32" height="32" rx="9" fill="var(--brand)" />
        <path d="M9 19.5c0 2.2 2.9 3.5 7 3.5s7-1.3 7-3.5-2.9-3-7-3.5-7-1.3-7-3.5S11.9 9 16 9s7 1.3 7 3.5"
              fill="none" stroke="#fff" strokeWidth="2.6" strokeLinecap="round" />
        <path d="M16 6v3M16 23v3" stroke="#fff" strokeWidth="2.6" strokeLinecap="round" />
      </svg>
      <span className="logo-text">Ahorro<b>PE</b></span>
    </Link>
  );
}

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="es-PE">
      <body>
        <a href="#contenido" className="skip">Saltar al contenido</a>
        <header className="site-header">
          <div className="container header-row">
            <Logo />
            <SearchBox />
          </div>
        </header>
        <main id="contenido" className="container">{children}</main>
        <footer className="site-footer">
          <div className="container footer-row">
            <span>© {new Date().getFullYear()} Ahorro PE</span>
            <span className="muted">
              Precios tomados de las webs de cada tienda; pueden variar. Confirma en la tienda antes de comprar.
            </span>
          </div>
        </footer>
      </body>
    </html>
  );
}
