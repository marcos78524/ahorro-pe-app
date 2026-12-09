import Results from "@/components/Results";
import { searchListings } from "@/lib/api";

type Search = Promise<Record<string, string | undefined>>;

export const metadata = { title: "Buscar", robots: { index: false } };

export default async function SearchPage({ searchParams }: { searchParams: Search }) {
  const sp = await searchParams;
  const query = {
    q: sp.q, retailer: sp.retailer, brand: sp.brand, category: sp.category,
    sort: sp.sort, page: sp.page, price_min: sp.price_min, price_max: sp.price_max,
  };
  const result = await searchListings(query);
  return (
    <section>
      <nav className="crumbs" aria-label="Ruta"><a href="/">Inicio</a><span>Buscar</span></nav>
      <h1 className="page-title">{sp.q?.trim() ? <>Resultados para “{sp.q}”</> : "Todos los productos"}</h1>
      <Results result={result} basePath="/buscar" params={query} />
    </section>
  );
}
