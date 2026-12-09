import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";
import StoreBadge from "@/components/StoreBadge";
import { getModules, getProduct, getRetailers, perUnit, soles, timeAgo } from "@/lib/api";
import { bestPerStore, cleanestTitle, discountOf, goTo } from "@/lib/offers";

type Params = Promise<{ group: string }>;

export async function generateMetadata({ params }: { params: Params }): Promise<Metadata> {
  const { group } = await params;
  const p = await getProduct(decodeURIComponent(group));
  if (!p) return {};
  const title = cleanestTitle(p.offers);
  const stores = bestPerStore(p.offers).length;
  return {
    title: `${title}: precios en ${stores} ${stores === 1 ? "tienda" : "tiendas"}`,
    description: `Compara el precio de ${title} en Perú. Desde ${soles(p.offers[0].price)}.`,
  };
}

export default async function ProductPage({ params }: { params: Params }) {
  const { group } = await params;
  const [product, retailers, modules] = await Promise.all([
    getProduct(decodeURIComponent(group)), getRetailers(), getModules(),
  ]);
  if (!product) notFound();

  const labels = new Map(retailers.map((r) => [r.id, r.label]));
  const label = (id: string) => labels.get(id) ?? id;
  const offers = [...product.offers].sort((a, b) => a.price - b.price);
  const perStore = bestPerStore(offers);
  const best = offers[0];
  const worst = perStore[perStore.length - 1];
  const savings = worst.price - best.price;
  const title = cleanestTitle(offers);
  const image = offers.find((o) => o.image)?.image;
  const module = modules.find((m) => m.module === best.module);
  const unitText = best.price_per_unit ? perUnit(best.price_per_unit, best.unit) : null;
  const updated = Math.max(...offers.map((o) => o.updated_at ?? 0));
  const bestLabel = best.retailer_label ?? label(best.retailer);
  const nameOf = (o: (typeof offers)[number]) => o.retailer_label ?? label(o.retailer);
  // Empate: varias tiendas con el precio más bajo
  const cheapest = perStore.filter((o) => o.price - best.price < 0.005);
  const allSame = perStore.length > 1 && cheapest.length === perStore.length;

  // Datos estructurados para Google (rango de precios entre tiendas)
  const jsonLd = {
    "@context": "https://schema.org",
    "@type": "Product",
    name: title,
    ...(image && { image }),
    ...(best.brand && { brand: { "@type": "Brand", name: best.brand } }),
    offers: {
      "@type": "AggregateOffer",
      priceCurrency: "PEN",
      lowPrice: best.price.toFixed(2),
      highPrice: worst.price.toFixed(2),
      offerCount: offers.length,
    },
  };

  return (
    <article className="product">
      <script type="application/ld+json" dangerouslySetInnerHTML={{ __html: JSON.stringify(jsonLd) }} />

      <nav className="crumbs" aria-label="Ruta">
        <Link href="/">Inicio</Link>
        {module && <Link href={`/${module.module}`}>{module.title}</Link>}
        <span>{title}</span>
      </nav>

      <div className="product-top">
        <div className="product-media">
          {image ? <img src={image} alt={title} /> : <span className="pcard-noimg" aria-hidden>🛒</span>}
          {discountOf(best) > 0 && <span className="pill pill-deal pill-lg">-{discountOf(best)}%</span>}
        </div>

        <div className="product-info">
          {best.brand && (
            <Link href={`/buscar?brand=${encodeURIComponent(best.brand)}`} className="product-brand">{best.brand}</Link>
          )}
          <h1>{title}</h1>
          <p className="muted">
            Comparado en {perStore.length} {perStore.length === 1 ? "tienda" : "tiendas"}
            {updated > 0 && <> · actualizado {timeAgo(updated)}</>}
          </p>

          <section className="best" aria-label="Mejor precio">
            <p className="best-label">Mejor precio</p>
            <div className="best-price">
              <strong>{soles(best.price)}</strong>
              {best.list_price && discountOf(best) > 0 && <s>{soles(best.list_price)}</s>}
            </div>
            <p className="best-store">
              en {cheapest.map((o) => <StoreBadge key={o.retailer} id={o.retailer} label={nameOf(o)} size="sm" />)}
            </p>
            {unitText && <p className="best-unit">{unitText}</p>}
            {savings >= 0.05 && (
              <p className="best-save">
                <svg viewBox="0 0 16 16" aria-hidden><path d="M3 8.5 6.5 12 13 4.5" /></svg>
                Ahorras {soles(savings)} frente a {nameOf(worst)}
              </p>
            )}
            {allSame && <p className="best-tie">Mismo precio en las {perStore.length} tiendas</p>}
            <a href={goTo(best)} className="btn btn-primary btn-lg" rel="nofollow sponsored noopener" target="_blank">
              Ir a {bestLabel}
              <svg viewBox="0 0 16 16" aria-hidden><path d="M6 3h7v7M13 3 4 12" /></svg>
            </a>
          </section>
        </div>
      </div>

      <section className="section">
        <div className="section-head">
          <h2>Precios por tienda</h2>
          <span className="muted">{offers.length} {offers.length === 1 ? "oferta" : "ofertas"}</span>
        </div>
        <ol className="offers-table">
          {offers.map((o) => {
            const isBest = savings >= 0.05 && o.price - best.price < 0.005;
            const d = discountOf(o);
            const unit = o.price_per_unit ? perUnit(o.price_per_unit, o.unit) : null;
            const name = nameOf(o);
            return (
              <li key={o.kid} className={isBest ? "is-best" : undefined}>
                <div className="offer-store">
                  <StoreBadge id={o.retailer} label={name} />
                  {isBest && <span className="pill pill-best">Más barato</span>}
                </div>
                <p className="offer-title">{o.title}</p>
                <div className="offer-price">
                  <strong>{soles(o.price)}</strong>
                  {o.list_price && d > 0 && <span><s>{soles(o.list_price)}</s> <b className="deal-text">-{d}%</b></span>}
                  {unit && <span className="muted">{unit}</span>}
                </div>
                <a href={goTo(o)} className={`btn ${isBest ? "btn-primary" : "btn-ghost"}`}
                   rel="nofollow sponsored noopener" target="_blank" aria-label={`Ir a ${name}: ${soles(o.price)}`}>
                  Ir a la tienda
                </a>
              </li>
            );
          })}
        </ol>
      </section>
    </article>
  );
}
