# Cómo poner un módulo con datos reales (ejemplo: Bebés)

El módulo **Bebés** usa datos reales de **Plaza Vea, Wong y Metro**. Las tres tiendas usan VTEX.
Para activar otro módulo (supermercado, gas…) repite estos mismos pasos.

## 1. Elegir tiendas y revisar si se permite

Para cada tienda candidata:

```bash
curl -s https://www.TIENDA.pe/robots.txt
curl -s -o /dev/null -w "%{http_code}\n" "https://www.TIENDA.pe/api/catalog_system/pub/products/search?_from=0&_to=0"
```

- Si `robots.txt` bloquea `/api/`, **no la uses**.
- Si el segundo comando responde `200` o `206`, la tienda es VTEX y sirve el conector actual.
- Lee también sus **términos de uso**. Si prohíben la extracción automática, pide permiso o busca un convenio de afiliados.

Revisión del 2026-12-08:

| Tienda | VTEX | robots.txt bloquea /api/ |
|---|---|---|
| Plaza Vea | sí | no |
| Wong | sí | no |
| Metro | sí | no |
| Promart | sí | no |
| Tottus, Inkafarma, Mifarma | no | — |

Tottus, Inkafarma y Mifarma necesitarían un conector propio.

## 2. Encontrar los ids de categoría

Busca un producto típico y mira `categories` y `categoriesIds`:

```bash
curl -s "https://www.wong.pe/api/catalog_system/pub/products/search?ft=pañales&_from=0&_to=4" \
  | python -c "import json,sys; [print(i,c) for p in json.load(sys.stdin) for c,i in zip(p['categories'],p['categoriesIds'])]"
```

Para saber cuántos productos tiene una categoría, mira la cabecera `resources` (por ejemplo `0-0/898`):

```bash
curl -sI "https://www.wong.pe/api/catalog_system/pub/products/search?fq=C:/1000143/&_from=0&_to=0" | grep -i resources
```

- **Menos de 2.500 productos:** basta con la categoría.
- **Entre 2.500 y 5.000:** el conector la recorre dos veces (precio ascendente y descendente).
- **Más de 5.000:** usa las subcategorías. Es el caso de "Bebé e Infantil" de Plaza Vea, que tiene 25 mil productos por su marketplace.

**Respeta los límites de las tiendas.** Responden `429` si consultas rápido. El conector espera `delay_s` segundos entre páginas (usa 3) y, si recibe un 429, espera cada vez más, hasta 2 minutos. Los endpoints `category/tree` y `facets` de estas tiendas responden casi siempre `429`, así que no los uses.

## 3. Configurar

- `services/scrapers/retailers.yaml`: agrega la tienda con `module: bebes`, `enabled: true` y sus categorías `C:/id/`.
- `apps/api/app/modules/bebes/module.yaml`: lista de tiendas del módulo.
- `.env.prod` → `ALLOWED_RETAIL_HOSTS`: el dominio de cada tienda. Sin esto, el botón "Ir a la tienda" no redirige.

## 4. Extraer, normalizar e indexar

```bash
DC="docker compose -f docker-compose.prod.yml --env-file .env.prod"
$DC run --rm --build scrapers                                       # todas las tiendas activas
$DC run --rm scrapers python -m scrapers.run_job --retailer wong    # o solo una
$DC run --rm --build normalizer                                     # IA (necesita ANTHROPIC_API_KEY)
$DC run --rm --build indexer                                        # actualiza el buscador
```

O todo junto: `./deploy/pipeline.sh` (en el servidor lo ejecuta cron a las 5:00 y 13:00).

**Qué hace cada ronda:**
- Guarda el precio actual y el historial del día.
- Marca como **inactivos** los productos que la tienda ya no muestra.
- El indexador **quita del buscador** lo inactivo y lo que no tiene stock.

## 5. Normalización con IA (para comparar el mismo producto entre tiendas)

Sin IA, el módulo funciona: hay búsqueda, filtros por tienda y marca, y precios. Pero cada tienda aparece por separado.

Con IA (`ANTHROPIC_API_KEY` en `.env.prod`), cada título se convierte en marca, nombre, unidades, pack y **talla**. Así:
- "Pañales Huggies Natural Care G 52un" de Wong y de Plaza Vea quedan como el mismo producto;
- se calcula el **precio por pañal** o por kilo de fórmula.

Costo aproximado con Claude Haiku: centavos por cada mil productos. Cada título se paga una sola vez, porque queda en caché.
`NORMALIZE_LIMIT` (500 por defecto) limita cuántos productos nuevos se mandan a la IA en cada ronda.

## 6. Revisar

- `http://localhost:8080/bebes` (en tu PC) o `https://tu-dominio/bebes`: productos, filtros y precios.
- Consulta rápida de calidad:

```bash
$DC exec -T postgres psql -U ahorro -d ahorro -c \
 "SELECT retailer_id, count(*) total, count(*) FILTER (WHERE in_stock) con_stock,
         count(product_id) normalizados FROM listing WHERE module='bebes' GROUP BY 1"
```
