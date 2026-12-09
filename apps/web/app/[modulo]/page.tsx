import type { Metadata } from "next";
import { notFound } from "next/navigation";
import Results from "@/components/Results";
import { getModules, searchListings } from "@/lib/api";

type Params = Promise<{ modulo: string }>;
type Search = Promise<Record<string, string | undefined>>;

export async function generateMetadata({ params }: { params: Params }): Promise<Metadata> {
  const { modulo } = await params;
  const m = (await getModules()).find((x) => x.module === modulo);
  return m ? { title: `${m.title}: compara precios en Perú` } : {};
}

export default async function ModulePage({ params, searchParams }: { params: Params; searchParams: Search }) {
  const { modulo } = await params;
  const sp = await searchParams;
  const m = (await getModules()).find((x) => x.module === modulo);
  if (!m) notFound();

  const query = {
    q: sp.q, retailer: sp.retailer, brand: sp.brand, category: sp.category,
    sort: sp.sort, page: sp.page, price_min: sp.price_min, price_max: sp.price_max,
  };
  const result = await searchListings({ ...query, module: modulo });
  return (
    <section>
      <nav className="crumbs" aria-label="Ruta"><a href="/">Inicio</a><span>{m.title}</span></nav>
      <h1 className="page-title">{m.title}</h1>
      <Results result={result} basePath={`/${modulo}`} params={query} />
    </section>
  );
}
