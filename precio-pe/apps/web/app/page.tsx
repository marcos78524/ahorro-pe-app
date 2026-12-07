import Link from "next/link";
import { getModules } from "@/lib/api";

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
