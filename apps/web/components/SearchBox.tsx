/** Buscador: un formulario GET normal, funciona sin JavaScript. */
export default function SearchBox({ big = false, defaultValue }: { big?: boolean; defaultValue?: string }) {
  return (
    <form action="/buscar" role="search" className={`searchbox${big ? " searchbox-big" : ""}`}>
      <svg viewBox="0 0 20 20" className="searchbox-icon" aria-hidden>
        <circle cx="9" cy="9" r="6" /><path d="m14 14 4 4" />
      </svg>
      <input name="q" type="search" placeholder={big ? "Busca un producto: pañales, leche, toallitas…" : "Busca un producto"}
             aria-label="Buscar productos" defaultValue={defaultValue} autoComplete="off" required />
      <button type="submit" aria-label="Buscar">
        <svg viewBox="0 0 20 20" aria-hidden><circle cx="9" cy="9" r="6" /><path d="m14 14 4 4" /></svg>
        {big && <span>Buscar</span>}
      </button>
    </form>
  );
}
