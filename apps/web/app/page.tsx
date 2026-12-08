import Link from "next/link";
import { getModules } from "@/lib/api";

// Se genera al visitarla (no al compilar): al compilar la imagen la API aún no existe.
// Los datos de la API igual quedan en caché 10 minutos (ver lib/api.ts).
export const dynamic = "force-dynamic";

export default async function Home() {
  const modules = await getModules();
  return (
    <section>
      <h1>Compara precios y ahorra</h1>
      <div className="grid">
        {modules.map((m) => (
          <Link key={m.module} href={`/${m.module}`} className="card">
            <strong>{m.title}</strong>
            {m.delivery && <span className="badge">Delivery</span>}
          </Link>
        ))}
      </div>
    </section>
  );
}
