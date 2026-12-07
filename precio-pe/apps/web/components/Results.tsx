import Link from "next/link";
import { soles, type SearchResult } from "@/lib/api";

type Props = { result: SearchResult; basePath: string; params: Record<string, string | undefined> };

export default function Results({ result, basePath, params }: Props) {
  const link = (field: string, value: string) => {
    const qs = new URLSearchParams(
      Object.entries({ ...params, [field]: value }).filter(([, v]) => v) as [string, string][],
    );
    return `${basePath}?${qs}`;
  };

  return (
    <div className="results">
      <aside>
        {result.facet_counts.map((f) => (
          <div key={f.field_name}>
            <h3>{f.field_name}</h3>
            {f.counts.slice(0, 12).map((c) => (
              <Link key={c.value} href={link(f.field_name, c.value)}>
                {c.value} ({c.count})
              </Link>
            ))}
          </div>
        ))}
      </aside>
      <div>
        <p>{result.found} productos</p>
        <div className="grid">
          {result.hits.map(({ document: d }) => (
            <a key={d.kid} href={`/ir/${encodeURIComponent(d.kid)}?u=${encodeURIComponent(d.url)}`}
               className="card" rel="nofollow sponsored">
              {d.image && <img src={d.image} alt={d.title} loading="lazy" />}
              <span>{d.title}</span>
              <strong>{soles(d.price)}</strong>
              {d.price_per_unit && <small>{soles(d.price_per_unit)} por kg/l/un</small>}
              <small>{d.retailer}</small>
            </a>
          ))}
        </div>
      </div>
    </div>
  );
}
