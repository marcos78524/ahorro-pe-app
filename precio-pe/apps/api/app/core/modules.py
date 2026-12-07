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


class ModuleConfig(BaseModel):
    module: str
    title: str
    retailers: list[str] = []
    categories_root: str
    attributes: list[str] = []
    monetization: list[str] = ["affiliate"]
    delivery: DeliveryConfig = DeliveryConfig()


REGISTRY: dict[str, ModuleConfig] = {}


def load_modules(app: FastAPI) -> None:
    for cfg_file in sorted(MODULES_DIR.glob("*/module.yaml")):
        cfg = ModuleConfig(**yaml.safe_load(cfg_file.read_text(encoding="utf-8")))
        REGISTRY[cfg.module] = cfg
        if (cfg_file.parent / "router.py").exists():
            mod = importlib.import_module(f"app.modules.{cfg_file.parent.name}.router")
            app.include_router(mod.router, prefix=f"/m/{cfg.module}", tags=[cfg.module])
