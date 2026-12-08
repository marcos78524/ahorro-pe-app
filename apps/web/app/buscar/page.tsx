import Results from "@/components/Results";
import { searchListings } from "@/lib/api";

type Search = Promise<Record<string, string | undefined>>;

export const metadata = { title: "Buscar", robots: { index: false } };

export default async function SearchPage({ searchParams }: { searchParams: Search }) {
  const sp = await searchParams;
  const query = {
    q: sp.q, retailer: sp.retailer, brand: sp.brand, category: sp.category,
    sort: sp.sort, page: sp.page,
  };
  const result = await searchListings(query);
  return (
    <section>
      <h1>Resultados para “{sp.q ?? ""}”</h1>
      <Results result={result} basePath="/buscar" params={query} />
    </section>
  );
}
