"""Registro de módulos: descubre app/modules/*/module.yaml y monta sus routers."""
import importlib
from pathlib import Path

import yaml
from fastapi import FastAPI
from pydantic import BaseModel

MODULES_DIR = Path(__file__).resolve().parent.parent / "modules"


class DeliveryConfig(BaseModel):
    enabled: bool = False
    zones: list[str] = []
    min_order: float = 0
    slots: bool = False
    fee: float = 0
    service_fee_pct: float = 0


class CategoryRule(BaseModel):
    name: str
    keywords: list[str]


class ModuleConfig(BaseModel):
    module: str
    title: str
    retailers: list[str] = []
    categories_root: str
    attributes: list[str] = []
    monetization: list[str] = ["affiliate"]
    delivery: DeliveryConfig = DeliveryConfig()
    categories: list[CategoryRule] = []


REGISTRY: dict[str, ModuleConfig] = {}


def _read_configs() -> list[tuple[Path, ModuleConfig]]:
    return [(f.parent, ModuleConfig(**yaml.safe_load(f.read_text(encoding="utf-8"))))
            for f in sorted(MODULES_DIR.glob("*/module.yaml"))]


def load_configs() -> dict[str, ModuleConfig]:
    """Lee los module.yaml sin montar routers (lo usa también el indexador)."""
    for _, cfg in _read_configs():
        REGISTRY[cfg.module] = cfg
    return REGISTRY


def load_modules(app: FastAPI) -> None:
    for folder, cfg in _read_configs():
        REGISTRY[cfg.module] = cfg
        if (folder / "router.py").exists():
            mod = importlib.import_module(f"app.modules.{folder.name}.router")
            app.include_router(mod.router, prefix=f"/m/{cfg.module}", tags=[cfg.module])
