from fastapi import FastAPI

from app.core.modules import REGISTRY, load_modules


def test_modules_load():
    load_modules(FastAPI())
    assert {"supermercado", "gas", "bebes", "tecnologia"} <= REGISTRY.keys()
    assert REGISTRY["supermercado"].delivery.enabled
    assert not REGISTRY["tecnologia"].delivery.enabled
