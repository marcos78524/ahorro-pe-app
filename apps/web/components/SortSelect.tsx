"use client";

import { useRouter } from "next/navigation";
import { useTransition } from "react";

type Option = { value: string; label: string; href: string };

/** Menú "Ordenar por": cambia de página al elegir (los enlaces ya vienen armados del servidor). */
export default function SortSelect({ options, value }: { options: Option[]; value: string }) {
  const router = useRouter();
  const [pending, start] = useTransition();

  return (
    <label className={`sort${pending ? " is-pending" : ""}`}>
      <span className="sort-label">Ordenar por</span>
      <select
        value={value}
        onChange={(e) => {
          const opt = options.find((o) => o.value === e.target.value);
          if (opt) start(() => router.push(opt.href, { scroll: false }));
        }}
      >
        {options.map((o) => <option key={o.value} value={o.value}>{o.label}</option>)}
      </select>
      <svg viewBox="0 0 16 16" aria-hidden><path d="M4 6l4 4 4-4" /></svg>
    </label>
  );
}
