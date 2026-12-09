import { storeHue } from "@/lib/offers";

/** Distintivo de tienda: inicial sobre un color propio de cada tienda + nombre. */
export default function StoreBadge({ id, label, size = "md" }: { id: string; label: string; size?: "sm" | "md" }) {
  return (
    <span className={`store store-${size}`} style={{ "--h": storeHue(id) } as React.CSSProperties}>
      <span className="store-dot" aria-hidden>{label.charAt(0)}</span>
      <span className="store-name">{label}</span>
    </span>
  );
}
