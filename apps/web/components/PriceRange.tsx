"use client";

import { usePathname, useRouter, useSearchParams } from "next/navigation";
import { useEffect, useState, useTransition } from "react";

type Props = {
  /** Límites: precio más bajo y más alto del listado (sin el filtro de precio). */
  min: number;
  max: number;
  /** Filtro actual, si hay. */
  from?: number;
  to?: number;
};

const STEPS = 1000;

/**
 * Slider de doble punta con escala logarítmica: en bebés los precios van de S/ 1 a S/ 4,000,
 * y con escala lineal casi todo el recorrido se iría en productos caros.
 */
export default function PriceRange({ min, max, from, to }: Props) {
  const lo = Math.max(1, Math.floor(min));
  const hi = Math.max(lo + 1, Math.ceil(max));
  const toPos = (v: number) => Math.round((Math.log(v / lo) / Math.log(hi / lo)) * STEPS);
  const toVal = (p: number) => {
    const v = lo * Math.pow(hi / lo, p / STEPS);
    // Redondeo "humano": 1 en 1 hasta 100, 5 en 5 hasta 500, luego de 10 en 10
    const step = v < 100 ? 1 : v < 500 ? 5 : 10;
    return Math.min(hi, Math.max(lo, Math.round(v / step) * step));
  };

  const [a, setA] = useState(from ?? lo);
  const [b, setB] = useState(to ?? hi);
  useEffect(() => { setA(from ?? lo); setB(to ?? hi); }, [from, to, lo, hi]);

  const router = useRouter();
  const pathname = usePathname();
  const params = useSearchParams();
  const [pending, start] = useTransition();

  const apply = (nextA: number, nextB: number) => {
    const [x, y] = nextA <= nextB ? [nextA, nextB] : [nextB, nextA];
    const qs = new URLSearchParams(params.toString());
    qs.delete("page");
    if (x > lo) qs.set("price_min", String(x)); else qs.delete("price_min");
    if (y < hi) qs.set("price_max", String(y)); else qs.delete("price_max");
    const s = qs.toString();
    start(() => router.push(s ? `${pathname}?${s}` : pathname, { scroll: false }));
  };

  const pa = toPos(a);
  const pb = toPos(b);
  const commit = () => apply(a, b);

  const numberInput = (value: number, set: (v: number) => void, label: string) => (
    <label className="price-box">
      <span>S/</span>
      <input
        type="number" inputMode="numeric" min={lo} max={hi} value={value} aria-label={label}
        onChange={(e) => set(Number(e.target.value))}
        onBlur={commit}
        onKeyDown={(e) => { if (e.key === "Enter") commit(); }}
      />
    </label>
  );

  return (
    <div className={`price-range${pending ? " is-pending" : ""}`}>
      <div className="range" style={{ "--a": `${(Math.min(pa, pb) / STEPS) * 100}%`, "--b": `${(Math.max(pa, pb) / STEPS) * 100}%` } as React.CSSProperties}>
        <div className="range-track" aria-hidden />
        <input
          type="range" min={0} max={STEPS} value={pa} aria-label="Precio mínimo"
          aria-valuetext={`S/ ${a}`}
          onChange={(e) => setA(Math.min(toVal(Number(e.target.value)), b))}
          onPointerUp={commit} onKeyUp={commit}
        />
        <input
          type="range" min={0} max={STEPS} value={pb} aria-label="Precio máximo"
          aria-valuetext={`S/ ${b}`}
          onChange={(e) => setB(Math.max(toVal(Number(e.target.value)), a))}
          onPointerUp={commit} onKeyUp={commit}
        />
      </div>
      <div className="price-boxes">
        {numberInput(a, setA, "Precio mínimo en soles")}
        <span className="muted" aria-hidden>—</span>
        {numberInput(b, setB, "Precio máximo en soles")}
      </div>
    </div>
  );
}
