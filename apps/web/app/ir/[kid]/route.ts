// Redirección a la tienda: registra el clic (métrica de ingresos por afiliados)
// y aplica la plantilla de afiliado de la tienda.
import { NextResponse, type NextRequest } from "next/server";

// Dominios permitidos (evita redirecciones abiertas). Ej: "tienda-x.pe,www.tienda-y.com.pe"
const ALLOWED = (process.env.ALLOWED_RETAIL_HOSTS ?? "")
  .split(",").map((h) => h.trim().toLowerCase()).filter(Boolean);

export async function GET(req: NextRequest, { params }: { params: Promise<{ kid: string }> }) {
  const { kid } = await params;
  let target: URL;
  try {
    target = new URL(req.nextUrl.searchParams.get("u") ?? "");
  } catch {
    return NextResponse.redirect(new URL("/", req.url));
  }
  const host = target.hostname.toLowerCase();
  const allowed = ALLOWED.some((h) => host === h || host.endsWith(`.${h}`));
  if (target.protocol !== "https:" || !allowed) {
    return NextResponse.redirect(new URL("/", req.url));
  }
  // TODO: guardar el clic en Postgres (métrica de afiliados) y aplicar retailer.affiliate_template
  console.log(JSON.stringify({ event: "click", kid, host }));
  return NextResponse.redirect(target, 302);
}
