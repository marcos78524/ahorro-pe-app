# Cómo crear un módulo

1. Crea `apps/api/app/modules/<nombre>/module.yaml` (copia uno existente).
2. Declara tiendas, categoría raíz, atributos y monetización (`affiliate`, `delivery`, `marketplace`).
3. Si tiene lógica propia, añade `router.py` con un `APIRouter`; el registro lo monta en `/m/<nombre>`.
4. Agrega las tiendas a `services/scrapers/retailers.yaml`.

No hace falta tocar el núcleo: el registro descubre los módulos al arrancar.
