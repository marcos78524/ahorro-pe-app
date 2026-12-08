"""Reglas sin IA para comparar productos entre tiendas.

- assign_groups: junta el mismo producto de varias tiendas si comparten producto
  canónico (IA), código de barras (EAN) o el mismo título con tamaño.
- parse_size / unit_price: lee "80un", "400 ml", "Pack x3" del título para calcular el
  precio por unidad, por kilo o por litro.

Si el normalizador con IA ya llenó listing.product_id o listing.price_per_unit, se
usan esos valores; estas reglas cubren los productos que la IA aún no procesó.
"""
import re
import unicodedata

_UNITS = {
    "un": "un", "und": "un", "unds": "un", "unid": "un", "unidades": "un", "uds": "un",
    "g": "g", "gr": "g", "grs": "g", "gramos": "g", "kg": "kg", "kilo": "kg", "kilos": "kg",
    "ml": "ml", "l": "l", "lt": "l", "lts": "l", "litro": "l", "litros": "l",
}
_SIZE = re.compile(
    r"(?<![\w.,])(\d+(?:[.,]\d+)?)\s*(" + "|".join(sorted(_UNITS, key=len, reverse=True)) + r")\b",
    re.IGNORECASE,
)
_PACK = re.compile(r"\b(?:pack|paquete|caja)?\s*x\s*(\d{1,2})\b(?!\s*(?:cm|mm|m)\b)", re.IGNORECASE)
_WORD_PACK = {"duo": 2, "dúo": 2, "dupack": 2, "tripack": 3, "tripak": 3, "fourpack": 4}


def valid_ean(ean: str | None) -> bool:
    """EAN-8/UPC-12/EAN-13/GTIN-14 con dígito verificador correcto. Muchas tiendas ponen
    códigos internos en ese campo; esos no sirven para juntar tiendas."""
    if not ean or not ean.isdigit() or len(ean) not in (8, 12, 13, 14):
        return False
    digits = [int(c) for c in ean]
    body, check = digits[:-1], digits[-1]
    total = sum(d * (3 if i % 2 == 0 else 1) for i, d in enumerate(reversed(body)))
    return (10 - total % 10) % 10 == check


def title_key(title: str) -> str | None:
    """Título sin tildes, mayúsculas ni espacios extra. Solo si dice el tamaño
    ('80un', '400 ml'): sin tamaño, dos títulos iguales pueden ser presentaciones distintas."""
    if not parse_size(title):
        return None
    plain = unicodedata.normalize("NFKD", title).encode("ascii", "ignore").decode()
    return " ".join(re.sub(r"[^a-z0-9]+", " ", plain.lower()).split())


def assign_groups(rows: list[dict]) -> dict[str, str]:
    """kid -> clave de grupo. Dos ofertas quedan en el mismo grupo si comparten producto
    canónico (product_id de la IA), código de barras válido o título con tamaño.
    Funciona en cadena: si A y B comparten EAN y B y C el título, A, B y C van juntos."""
    parent: dict[str, str] = {}

    def find(x: str) -> str:
        parent.setdefault(x, x)
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def union(a: str, b: str) -> None:
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[max(ra, rb)] = min(ra, rb)

    for r in rows:
        node = f"k:{r['kid']}"
        find(node)
        if r.get("product_id") is not None:
            union(node, f"p:{r['product_id']}")
        if valid_ean(r.get("ean")):
            union(node, f"e:{r['ean']}")
        if tk := title_key(r["title"]):
            union(node, f"t:{tk}")
    roots = {r["kid"]: find(f"k:{r['kid']}") for r in rows}
    # Clave corta y estable: la menor oferta (kid) del grupo
    smallest: dict[str, str] = {}
    for kid, root in roots.items():
        if root not in smallest or kid < smallest[root]:
            smallest[root] = kid
    return {kid: smallest[root] for kid, root in roots.items()}


def parse_size(title: str) -> tuple[float, str, int] | None:
    """('Toallitas Huggies 80un') -> (80, 'un', 1). None si el título no lo dice claro."""
    sizes = _SIZE.findall(title)
    if not sizes:
        return None
    qty, raw_unit = sizes[-1]
    unit = _UNITS[raw_unit.lower()]
    content = float(qty.replace(",", "."))
    if content <= 0:
        return None
    pack = 1
    if m := _PACK.search(title):
        pack = int(m.group(1))
    else:
        for word, n in _WORD_PACK.items():
            if re.search(rf"\b{word}\b", title, re.IGNORECASE):
                pack = n
                break
    return content, unit, max(pack, 1)


def unit_price(price: float, title: str) -> tuple[float, str] | None:
    """Precio comparable: por unidad ('un'), por kilo ('kg') o por litro ('l')."""
    size = parse_size(title)
    if not size:
        return None
    content, unit, pack = size
    qty = content * pack
    if unit == "g":
        qty, unit = qty / 1000, "kg"
    elif unit == "ml":
        qty, unit = qty / 1000, "l"
    if unit == "un" and qty < 2:  # "1un" no aporta nada para comparar
        return None
    return round(price / qty, 4), unit
