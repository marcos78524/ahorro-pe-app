import Link from "next/link";
import StoreBadge from "@/components/StoreBadge";
import { perUnit, soles, type Listing } from "@/lib/api";
import { cleanestTitle, discountOf, productHref } from "@/lib/offers";

type Props = { group: string; offers: Listing[]; label: (id: string) => string; priority?: boolean };

/** Tarjeta de producto: toda la tarjeta lleva a la ficha con los precios de cada tienda. */
export default function ProductCard({ group, offers, label, priority }: Props) {
  const best = offers[0];
  const stores = offers.length;
  const discount = discountOf(best);
  const image = offers.find((o) => o.image)?.image;
  const unitText = best.price_per_unit ? perUnit(best.price_per_unit, best.unit) : null;
  const title = cleanestTitle(offers);
  const bestLabel = best.retailer_label ?? label(best.retailer);

  return (
    <article className="pcard">
      <Link href={productHref(group)} className="pcard-link" aria-label={`${title}: desde ${soles(best.price)}`}>
        <div className="pcard-top">
          {discount > 0 ? <span className="pill pill-deal">-{discount}%</span> : <span />}
          <span className="pill pill-stores">
            <svg viewBox="0 0 16 16" aria-hidden><path d="M2 6.5 3.2 2.5h9.6L14 6.5M2.5 6.5v7h11v-7M6 13.5v-4h4v4" /></svg>
            {stores} {stores === 1 ? "tienda" : "tiendas"}
          </span>
        </div>

        <div className="pcard-img">
          {image
            ? <img src={image} alt="" loading={priority ? "eager" : "lazy"} decoding="async" />
            : <span className="pcard-noimg" aria-hidden>🛒</span>}
        </div>

        {best.brand && <p className="pcard-brand">{best.brand}</p>}
        <h3 className="pcard-title">{title}</h3>

        <div className="pcard-price">
          {stores > 1 && <span className="from">Desde</span>}
          <strong>{soles(best.price)}</strong>
          {best.list_price && discount > 0 && <s>{soles(best.list_price)}</s>}
        </div>
        <p className="pcard-unit">{unitText ?? " "}</p>

        <div className="pcard-foot">
          <StoreBadge id={best.retailer} label={bestLabel} size="sm" />
          <span className="pcard-cta">
            {stores > 1 ? "Comparar" : "Ver"}
            <svg viewBox="0 0 16 16" aria-hidden><path d="M6 3l5 5-5 5" /></svg>
          </span>
        </div>
      </Link>
    </article>
  );
}
