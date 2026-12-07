const API = process.env.API_URL ?? process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

export type ModuleInfo = { module: string; title: string; delivery: boolean };

export type Hit = {
  document: {
    kid: string;
    title: string;
    brand?: string;
    retailer: string;
    price: number;
    price_per_unit?: number;
    image?: string;
    url: string;
  };
};

export type Facet = { field_name: string; counts: { value: string; count: number }[] };

export type SearchResult = { found: number; hits: Hit[]; facet_counts: Facet[] };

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
  return getJson<SearchResult>(`${API}/search?${qs}`, { found: 0, hits: [], facet_counts: [] });
}

export const soles = (n: number) => `S/ ${n.toFixed(2)}`;
