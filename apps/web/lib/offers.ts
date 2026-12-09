import type { Group, Listing } from "@/lib/api";

/** Enlace de salida a la tienda (pasa por /ir para medir clics). */
export const goTo = (d: Listing) => `/ir/${encodeURIComponent(d.kid)}?u=${encodeURIComponent(d.url)}`;

/** Ficha del producto en Ahorro PE. */
export const productHref = (group: string) => `/p/${encodeURIComponent(group)}`;

/** Una oferta por tienda (la más barata), de menor a mayor precio. */
export function bestPerStore(listings: Listing[]): Listing[] {
  const best = new Map<string, Listing>();
  for (const d of listings) {
    const cur = best.get(d.retailer);
    if (!cur || d.price < cur.price) best.set(d.retailer, d);
  }
  return [...best.values()].sort((a, b) => a.price - b.price);
}

export const offersOf = (group: Group) => bestPerStore(group.hits.map((h) => h.document));

/** Los títulos más cortos suelen ser los más limpios ("Toallitas Huggies 80un"). */
export const cleanestTitle = (offers: Listing[]) =>
  offers.reduce((a, b) => (b.title.length < a.title.length ? b : a)).title;

/** Descuento sobre el precio de lista, solo si vale la pena mostrarlo. */
export function discountOf(d: Listing): number {
  if (!d.list_price || d.list_price <= d.price) return 0;
  const pct = Math.round((1 - d.price / d.list_price) * 100);
  return pct >= 5 ? pct : 0;
}

/** Color estable por tienda para su distintivo (sin usar logos de terceros). */
const STORE_HUES: Record<string, number> = { plazavea: 354, wong: 14, metro: 42, tottus: 140 };

export function storeHue(id: string): number {
  if (id in STORE_HUES) return STORE_HUES[id];
  let h = 0;
  for (const c of id) h = (h * 31 + c.charCodeAt(0)) % 360;
  return h;
}
