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

export async function getModules(): Promise<ModuleInfo[]> {
  const r = await fetch(`${API}/modules`, { next: { revalidate: REVALIDATE } });
  return r.ok ? r.json() : [];
}

export async function searchListings(params: Record<string, string | undefined>): Promise<SearchResult> {
  const qs = new URLSearchParams(
    Object.entries(params).filter(([, v]) => v) as [string, string][],
  );
  const r = await fetch(`${API}/search?${qs}`, { next: { revalidate: REVALIDATE } });
  return r.ok ? r.json() : { found: 0, hits: [], facet_counts: [] };
}

export const soles = (n: number) => `S/ ${n.toFixed(2)}`;
