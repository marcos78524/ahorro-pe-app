import Link from "next/link";
import ProductCard from "@/components/ProductCard";
import { getRetailers, PER_PAGE, type SearchResult } from "@/lib/api";
import { offersOf } from "@/lib/offers";

type Params = Record<string, string | undefined>;
type Props = { result: SearchResult; basePath: string; params: Params };

const FACET_TITLE: Record<string, string> = { retailer: "Tienda", brand: "Marca", category: "Categoría" };
const FACET_ORDER = ["retailer", "category", "brand"];

const SORTS = [
  { value: "relevancia", label: "Relevancia" },
  { value: "precio", label: "Menor precio" },
  { value: "descuento", label: "Mayor descuento" },
  { value: "unidad", label: "Precio por unidad" },
];

const fmt = new Intl.NumberFormat("es-PE");

export default async function Results({ result, basePath, params }: Props) {
  const retailers = new Map((await getRetailers()).map((r) => [r.id, r.label]));
  const label = (id: string) => retailers.get(id) ?? id;

  const href = (changes: Params) => {
    const merged: Params = { ...params, page: undefined, ...changes };
    const qs = new URLSearchParams(
      Object.entries(merged).filter((e): e is [string, string] => Boolean(e[1])),
    );
    const s = qs.toString();
    return s ? `${basePath}?${s}` : basePath;
  };

  const groups = result.grouped_hits ?? [];
  const page = Number(params.page ?? 1);
  const pages = Math.ceil(result.found / PER_PAGE);
  const sort = params.sort ?? "relevancia";
  const active = (["retailer", "brand", "category"] as const).filter((f) => params[f]);
  const facets = result.facet_counts
    .filter((f) => f.field_name in FACET_TITLE && f.counts.length > 0)
    .sort((a, b) => FACET_ORDER.indexOf(a.field_name) - FACET_ORDER.indexOf(b.field_name));

  return (
    <div className="results">
      <aside className="filters" aria-label="Filtros">
        {facets.map((f) => (
          <details key={f.field_name} className="facet" open>
            <summary>{FACET_TITLE[f.field_name] ?? f.field_name}</summary>
            <ul>
              {f.counts.slice(0, 12).map((c) => {
                const on = params[f.field_name] === c.value;
                return (
                  <li key={c.value}>
                    <Link href={href({ [f.field_name]: on ? undefined : c.value })}
                          className={on ? "on" : undefined} aria-current={on ? "true" : undefined}>
                      <span className="check" aria-hidden />
                      <span className="facet-label">{f.field_name === "retailer" ? label(c.value) : c.value}</span>
                      <span className="facet-count">{fmt.format(c.count)}</span>
                    </Link>
                  </li>
                );
              })}
            </ul>
          </details>
        ))}
      </aside>

      <div className="results-main">
        <div className="toolbar">
          <p><strong>{fmt.format(result.found)}</strong> productos</p>
          <nav className="segmented" aria-label="Ordenar por">
            {SORTS.map((s) => (
              <Link key={s.value} href={href({ sort: s.value === "relevancia" ? undefined : s.value })}
                    className={sort === s.value ? "on" : undefined}
                    aria-current={sort === s.value ? "true" : undefined}>
                {s.label}
              </Link>
            ))}
          </nav>
        </div>

        {active.length > 0 && (
          <div className="chips">
            {active.map((f) => (
              <Link key={f} href={href({ [f]: undefined })} className="chip on" aria-label={`Quitar filtro ${params[f]}`}>
                {f === "retailer" ? label(params[f]!) : params[f]} <span aria-hidden>✕</span>
              </Link>
            ))}
            <Link href={href({ retailer: undefined, brand: undefined, category: undefined })} className="chip ghost">
              Quitar filtros
            </Link>
          </div>
        )}

        {groups.length === 0 ? (
          <div className="empty">
            <div className="empty-icon" aria-hidden>🔍</div>
            <h2>No encontramos productos</h2>
            <p className="muted">Prueba con otra palabra o quita algún filtro.</p>
          </div>
        ) : (
          <div className="pgrid">
            {groups.map((g, i) => (
              <ProductCard key={g.group_key.join()} group={g.group_key[0]} offers={offersOf(g)}
                           label={label} priority={i < 4} />
            ))}
          </div>
        )}

        {pages > 1 && (
          <nav className="pager" aria-label="Páginas">
            {page > 1 ? <Link className="btn btn-ghost" href={href({ page: String(page - 1) })}>← Anterior</Link> : <span />}
            <span className="muted">Página {page} de {fmt.format(pages)}</span>
            {page < pages ? <Link className="btn btn-ghost" href={href({ page: String(page + 1) })}>Siguiente →</Link> : <span />}
          </nav>
        )}
      </div>
    </div>
  );
}
