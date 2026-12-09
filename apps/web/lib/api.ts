const API = process.env.API_URL ?? process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

export type ModuleInfo = { module: string; title: string; delivery: boolean };

export type Listing = {
  kid: string;
  group?: string;
  title: string;
  brand?: string;
  retailer: string;
  retailer_label?: string;
  price: number;
  list_price?: number;
  discount?: number;
  module?: string;
  price_per_unit?: number;
  unit?: "un" | "kg" | "l";
  image?: string;
  url: string;
  updated_at?: number;
};

export type Hit = { document: Listing };

export type Group = { group_key: string[]; found?: number; hits: Hit[] };

export type Facet = { field_name: string; counts: { value: string; count: number }[] };

// found = productos (grupos); found_docs = ofertas de todas las tiendas
export type SearchResult = {
  found: number;
  found_docs?: number;
  page?: number;
  grouped_hits?: Group[];
  hits?: Hit[];
  facet_counts: Facet[];
  /** Precio mínimo y máximo sin el filtro de precio (límites del slider). */
  price_range?: { min: number; max: number } | null;
};

export const PER_PAGE = 24;

// ISR: las páginas se regeneran cada 10 minutos (barato y bueno para SEO)
const REVALIDATE = 600;

// Si la API no responde (p. ej. durante `npm run build` en Docker), se devuelve vacío
// y la página se regenera sola en el siguiente ciclo de ISR.
async function getJson<T>(url: string, fallback: T): Promise<T> {
  try {
    const r = await fetch(url, { next: { revalidate: REVALIDATE } });
    return r.ok ? ((await r.json()) as T) : fallback;
  } catch {
    return fallback;
  }
}

export async function getModules(): Promise<ModuleInfo[]> {
  return getJson<ModuleInfo[]>(`${API}/modules`, []);
}

export async function searchListings(params: Record<string, string | undefined>): Promise<SearchResult> {
  const qs = new URLSearchParams(
    Object.entries(params).filter(([, v]) => v) as [string, string][],
  );
  return getJson<SearchResult>(`${API}/search?${qs}`, { found: 0, grouped_hits: [], facet_counts: [] });
}

export type Product = { group: string; offers: Listing[] };

export async function getProduct(group: string): Promise<Product | null> {
  return getJson<Product | null>(`${API}/products/${encodeURIComponent(group)}`, null);
}

export type Retailer = { id: string; label: string };

export async function getRetailers(): Promise<Retailer[]> {
  return getJson<Retailer[]>(`${API}/retailers`, []);
}

export const soles = (n: number) => `S/ ${n.toFixed(2)}`;

const UNIT_LABEL = { un: "c/u", kg: "por kg", l: "por litro" } as const;

/** "S/ 0.13 c/u", "S/ 25.00 por kg". Por unidad se muestran más decimales. */
export function perUnit(price: number, unit: Listing["unit"]): string | null {
  if (!unit) return null;
  const value = unit === "un" && price < 1 ? `S/ ${price.toFixed(3).replace(/0$/, "")}` : soles(price);
  return `${value} ${UNIT_LABEL[unit]}`;
}

export function timeAgo(epochSeconds: number, now = Date.now()): string {
  const min = Math.max(0, Math.round((now / 1000 - epochSeconds) / 60));
  if (min < 60) return `hace ${min} min`;
  const h = Math.round(min / 60);
  if (h < 48) return `hace ${h} h`;
  return `hace ${Math.round(h / 24)} días`;
}
