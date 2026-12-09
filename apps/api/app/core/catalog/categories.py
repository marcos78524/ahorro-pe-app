"""Categoría por palabras clave del título (reglas en cada module.yaml).

Sirve mientras no corre la IA, y como respaldo cuando la IA no da categoría.
"""
import re
import unicodedata

from app.core.modules import ModuleConfig

OTHER = "Otros"


def _plain(text: str) -> str:
    """'Pañales BABYSEC' -> 'panales babysec' (sin tildes, minúsculas, solo letras y números)."""
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode().lower()
    return " ".join(re.sub(r"[^a-z0-9]+", " ", text).split())


class Classifier:
    def __init__(self, modules: dict[str, ModuleConfig]):
        # Por módulo: [(categoría, regex que busca cualquiera de sus palabras como palabra completa)]
        self._rules = {
            name: [
                (rule.name, re.compile(r"\b(?:" + "|".join(re.escape(_plain(k)) for k in rule.keywords) + r")\b"))
                for rule in cfg.categories
            ]
            for name, cfg in modules.items()
            if cfg.categories
        }

    def __call__(self, module: str, title: str) -> str | None:
        """Categoría del producto; None si el módulo no define categorías."""
        rules = self._rules.get(module)
        if not rules:
            return None
        plain = _plain(title)
        return next((name for name, rx in rules if rx.search(plain)), OTHER)
