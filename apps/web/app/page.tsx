import Link from "next/link";
import ProductCard from "@/components/ProductCard";
import SearchBox from "@/components/SearchBox";
import { getModules, getRetailers, searchListings } from "@/lib/api";
import { discountOf, offersOf } from "@/lib/offers";
import type { Group, SearchResult } from "@/lib/api";

// Se genera al visitarla (no al compilar): al compilar la imagen la API aún no existe.
// Los datos de la API igual quedan en caché 10 minutos (ver lib/api.ts).
export const dynamic = "force-dynamic";

const MODULE_ICON: Record<string, string> = {
  bebes: "🍼", supermercado: "🛒", tecnologia: "💻", farmacia: "💊", hogar: "🏠", mascotas: "🐾",
};

const SUGGESTIONS = ["Pañales Huggies", "Leche NAN", "Toallitas húmedas", "Pañales Babysec"];

const fmt = new Intl.NumberFormat("es-PE");

const facet = (r: SearchResult, field: string) =>
  new Map((r.facet_counts.find((f) => f.field_name === field)?.counts ?? []).map((c) => [c.value, c.count]));

/** Ofertas destacadas con variedad: primero lo que está en más tiendas, como mucho 2 por marca. */
function pickDeals(groups: Group[], n = 8): Group[] {
  const ranked = groups
    .map((g) => ({ g, offers: offersOf(g) }))
    .filter(({ offers }) => discountOf(offers[0]) > 0)
    .sort((a, b) => b.offers.length - a.offers.length || discountOf(b.offers[0]) - discountOf(a.offers[0]));
  const perBrand = new Map<string, number>();
  const out: Group[] = [];
  for (const { g, offers } of ranked) {
    const brand = offers[0].brand ?? offers[0].title;
    if ((perBrand.get(brand) ?? 0) >= 2) continue;
    perBrand.set(brand, (perBrand.get(brand) ?? 0) + 1);
    out.push(g);
    if (out.length === n) break;
  }
  return out;
}

const listFormat = (items: string[]) =>
  new Intl.ListFormat("es", { style: "long", type: "conjunction" }).format(items);

export default async function Home() {
  const [modules, retailers, deals] = await Promise.all([
    getModules(),
    getRetailers(),
    searchListings({ sort: "descuento", per_page: "48" }),
  ]);
  const labels = new Map(retailers.map((r) => [r.id, r.label]));
  const label = (id: string) => labels.get(id) ?? id;
  const dealGroups = pickDeals(deals.grouped_hits ?? []);
  // Solo se nombran las tiendas y categorías que ya tienen productos
  const storeCounts = facet(deals, "retailer");
  const moduleCounts = facet(deals, "module");
  const liveStores = retailers.filter((r) => storeCounts.has(r.id)).map((r) => r.label);
  const sortedModules = [...modules].sort((a, b) => (moduleCounts.get(b.module) ?? 0) - (moduleCounts.get(a.module) ?? 0));

  return (
    <>
      <section className="hero">
        <div className="hero-copy">
          <p className="eyebrow">Comparador de precios en Perú</p>
          <h1>Encuentra dónde está <span className="hl">más barato</span> antes de comprar</h1>
          <p className="hero-sub">
            Comparamos {liveStores.length > 0 ? listFormat(liveStores) : "las principales tiendas"} todos
            los días{deals.found ? <> — {fmt.format(deals.found)} productos comparados</> : null}.
          </p>
          <SearchBox big />
          <div className="suggest">
            <span className="muted">Populares:</span>
            {SUGGESTIONS.map((s) => (
              <Link key={s} href={`/buscar?q=${encodeURIComponent(s)}`} className="chip">{s}</Link>
            ))}
          </div>
        </div>
      </section>

      {modules.length > 0 && (
        <section className="section">
          <div className="section-head"><h2>Explora por categoría</h2></div>
          <div className="modules">
            {sortedModules.map((m) => {
              const count = moduleCounts.get(m.module) ?? 0;
              const body = (
                <>
                  <span className="module-icon" aria-hidden>{MODULE_ICON[m.module] ?? "🏷️"}</span>
                  <span className="module-text">
                    <span className="module-title">{m.title}</span>
                    <span className="module-sub">{count > 0 ? `${fmt.format(count)} productos` : "Próximamente"}</span>
                  </span>
                  {count > 0 && <svg viewBox="0 0 16 16" className="module-arrow" aria-hidden><path d="M6 3l5 5-5 5" /></svg>}
                </>
              );
              return count > 0
                ? <Link key={m.module} href={`/${m.module}`} className="module">{body}</Link>
                : <div key={m.module} className="module is-soon" aria-disabled="true">{body}</div>;
            })}
          </div>
        </section>
      )}

      {dealGroups.length > 0 && (
        <section className="section">
          <div className="section-head">
            <h2>Mayores descuentos de hoy</h2>
            <Link href="/buscar?sort=descuento" className="link-more">Ver todos →</Link>
          </div>
          <div className="pgrid">
            {dealGroups.map((g, i) => (
              <ProductCard key={g.group_key.join()} group={g.group_key[0]} offers={offersOf(g)}
                           label={label} priority={i < 4} />
            ))}
          </div>
        </section>
      )}

      <section className="section how">
        <div className="how-step"><b>1</b><div><h3>Busca</h3><p className="muted">Escribe el producto o entra a una categoría.</p></div></div>
        <div className="how-step"><b>2</b><div><h3>Compara</h3><p className="muted">Ves el precio de cada tienda y el precio por unidad.</p></div></div>
        <div className="how-step"><b>3</b><div><h3>Ahorra</h3><p className="muted">Te llevamos directo a la tienda más barata.</p></div></div>
      </section>
    </>
  );
}
