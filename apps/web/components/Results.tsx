import Link from "next/link";
import {
  getRetailers, perUnit, PER_PAGE, soles, timeAgo,
  type Group, type Listing, type SearchResult,
} from "@/lib/api";

type Params = Record<string, string | undefined>;
type Props = { result: SearchResult; basePath: string; params: Params };

const FACET_TITLE: Record<string, string> = { retailer: "Tienda", brand: "Marca", category: "Categoría" };

const SORTS = [
  { value: "relevancia", label: "Relevancia" },
  { value: "precio", label: "Menor precio" },
  { value: "unidad", label: "Precio por unidad" },
];

const goTo = (d: Listing) => `/ir/${encodeURIComponent(d.kid)}?u=${encodeURIComponent(d.url)}`;

/** Ofertas de un grupo: una por tienda (la más barata), de menor a mayor precio. */
function offersOf(group: Group): Listing[] {
  const best = new Map<string, Listing>();
  for (const { document: d } of group.hits) {
    const cur = best.get(d.retailer);
    if (!cur || d.price < cur.price) best.set(d.retailer, d);
  }
  return [...best.values()].sort((a, b) => a.price - b.price);
}

/** Los títulos más cortos suelen ser los más limpios ("Toallitas Huggies 80un"). */
const cleanestTitle = (offers: Listing[]) =>
  offers.reduce((a, b) => (b.title.length < a.title.length ? b : a)).title;

function ProductCard({ offers, label }: { offers: Listing[]; label: (id: string) => string }) {
  const best = offers[0];
  const worst = offers[offers.length - 1];
  const savings = worst.price - best.price;
  const discount = best.list_price ? Math.round((1 - best.price / best.list_price) * 100) : 0;
  const image = offers.find((o) => o.image)?.image;
  const unitText = best.price_per_unit ? perUnit(best.price_per_unit, best.unit) : null;
  const updated = Math.min(...offers.map((o) => o.updated_at ?? Infinity));

  return (
    <article className="card">
      <div className="card-img">
        {image && <img src={image} alt="" loading="lazy" />}
        {discount >= 5 && <span className="tag tag-deal">-{discount}%</span>}
      </div>
      <h2 className="card-title">{cleanestTitle(offers)}</h2>

      <div className="card-price">
        {offers.length > 1 && <span className="muted">Desde</span>}
        <strong>{soles(best.price)}</strong>
        {best.list_price && <s className="muted">{soles(best.list_price)}</s>}
      </div>
      <div className="card-meta">
        {unitText && <span className="muted">{unitText}</span>}
        {savings >= 0.05 && <span className="tag tag-save">Ahorras {soles(savings)}</span>}
      </div>

      <ul className="offers">
        {offers.slice(0, 4).map((o) => (
          <li key={o.kid} className={savings >= 0.05 && o.price === best.price ? "best" : undefined}>
            <a href={goTo(o)} rel="nofollow sponsored">
              <span>{o.retailer_label ?? label(o.retailer)}</span>
              <span>{soles(o.price)}</span>
            </a>
          </li>
        ))}
      </ul>

      <a href={goTo(best)} className="btn" rel="nofollow sponsored">
        Ir a {best.retailer_label ?? label(best.retailer)} ↗
      </a>
      {Number.isFinite(updated) && <small className="muted">Actualizado {timeAgo(updated)}</small>}
    </article>
  );
}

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

  return (
    <div className="results">
      <aside>
        {result.facet_counts
          .filter((f) => f.counts.length > 0)
          .map((f) => (
            <div key={f.field_name} className="facet">
              <h3>{FACET_TITLE[f.field_name] ?? f.field_name}</h3>
              {f.counts.slice(0, 12).map((c) => {
                const on = params[f.field_name] === c.value;
                return (
                  <Link key={c.value} href={href({ [f.field_name]: on ? undefined : c.value })}
                        className={on ? "on" : undefined}>
                    {f.field_name === "retailer" ? label(c.value) : c.value} <span>({c.count})</span>
                  </Link>
                );
              })}
            </div>
          ))}
      </aside>

      <div>
        <div className="toolbar">
          <p><strong>{result.found}</strong> productos</p>
          <nav className="chips" aria-label="Ordenar">
            {SORTS.map((s) => (
              <Link key={s.value} href={href({ sort: s.value === "relevancia" ? undefined : s.value })}
                    className={`chip ${sort === s.value ? "on" : ""}`}>
                {s.label}
              </Link>
            ))}
          </nav>
        </div>

        {active.length > 0 && (
          <div className="chips">
            {active.map((f) => (
              <Link key={f} href={href({ [f]: undefined })} className="chip on">
                {f === "retailer" ? label(params[f]!) : params[f]} ✕
              </Link>
            ))}
            <Link href={href({ retailer: undefined, brand: undefined, category: undefined })} className="chip">
              Quitar filtros
            </Link>
          </div>
        )}

        {groups.length === 0 ? (
          <div className="empty">
            <h2>No encontramos productos</h2>
            <p className="muted">Prueba con otra palabra o quita algún filtro.</p>
          </div>
        ) : (
          <div className="grid">
            {groups.map((g) => (
              <ProductCard key={g.group_key.join()} offers={offersOf(g)} label={label} />
            ))}
          </div>
        )}

        {pages > 1 && (
          <nav className="pager" aria-label="Páginas">
            {page > 1 ? <Link href={href({ page: String(page - 1) })}>← Anterior</Link> : <span />}
            <span className="muted">Página {page} de {pages}</span>
            {page < pages ? <Link href={href({ page: String(page + 1) })}>Siguiente →</Link> : <span />}
          </nav>
        )}
      </div>
    </div>
  );
}
