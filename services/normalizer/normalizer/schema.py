from typing import Literal

from pydantic import BaseModel, Field


class ProductAttrs(BaseModel):
    """Atributos estructurados extraídos del título de un producto."""
    brand: str | None = Field(description="Marca, normalizada en mayúscula inicial. null si no aparece")
    name: str = Field(description="Nombre genérico del producto sin marca ni tamaño, ej. 'Leche evaporada'")
    content: float | None = Field(description="Cantidad por unidad, ej. 400 para '400 g'")
    unit: Literal["g", "kg", "ml", "l", "un"] | None = Field(description="Unidad de 'content'")
    pack: int = Field(description="Unidades en el paquete, ej. 6 para 'x6'. 1 si no se indica")
    variant: str | None = Field(
        default=None,
        description="Lo que distingue presentaciones del mismo producto: talla de pañal "
                    "('G', 'XG', 'XXG', 'RN'), etapa de fórmula ('etapa 2'), sabor o aroma. "
                    "null si no aplica")
    category: str | None = Field(description="Categoría corta, ej. 'lacteos', 'panales', 'arroz'")


SYSTEM_PROMPT = """Eres un normalizador de catálogos de supermercados y tiendas de Perú.
Recibes el título de un producto tal como aparece en la tienda y devuelves sus atributos.
Reglas:
- Convierte abreviaturas: 'gr'/'grs' -> g, 'lt'/'lts' -> l, 'und'/'un' -> un.
- 'x6', '6 un', 'pack 6' indican pack=6. Si no hay pack, pack=1.
- Productos que se venden por unidades (pañales, toallitas, biberones): unit='un' y
  content = unidades por paquete ('Paquete 54un' -> content=54, unit='un', pack=1;
  '2 paquetes de 40' -> content=40, unit='un', pack=2).
- Pañales: pon la talla en variant con la abreviatura de la tienda (RN, P, M, G, XG, XXG, XXXG).
- name no lleva marca, talla ni tamaño: 'Pañales para bebé', 'Leche de fórmula', 'Toallitas húmedas'.
- Si un dato no aparece en el título, usa null. No inventes."""


def per_unit_price(price: float, attrs: ProductAttrs) -> float | None:
    """Precio por kg, litro o unidad, para comparar presentaciones distintas."""
    if not attrs.content or not attrs.unit:
        return None
    qty = attrs.content * attrs.pack
    factor = {"g": 1000, "ml": 1000, "kg": 1, "l": 1, "un": 1}[attrs.unit]
    return round(price / (qty / factor), 4)
