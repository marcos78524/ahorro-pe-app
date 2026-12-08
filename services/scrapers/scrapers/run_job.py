"""Extracción de precios.

- Todas las tiendas activas (cron / deploy/pipeline.sh):  python -m scrapers.run_job
- Una sola tienda, aunque esté desactivada (pruebas):  python -m scrapers.run_job --retailer demo
"""
import argparse
import logging
import os
from pathlib import Path

import yaml

from scrapers.base import RetailerConfig
from scrapers.sink import Sink
from scrapers.vtex import VtexConnector

CONNECTORS = {"vtex": VtexConnector()}
CONFIG = Path(os.environ.get("RETAILERS_FILE", Path(__file__).resolve().parent.parent / "retailers.yaml"))

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("scraper")
logging.getLogger("httpx").setLevel(logging.WARNING)  # sin una línea por cada consulta


def load_retailers(include_disabled: bool = False) -> list[RetailerConfig]:
    data = yaml.safe_load(CONFIG.read_text(encoding="utf-8"))
    cfgs = [RetailerConfig(**r) for r in data["retailers"]]
    return cfgs if include_disabled else [c for c in cfgs if c.enabled]


def run(cfg: RetailerConfig) -> int:
    connector = CONNECTORS[cfg.platform]
    sink = Sink(cfg)
    n = 0
    try:
        for item in connector.scrape(cfg):
            sink.write(item)
            n += 1
        gone = sink.deactivate_missing() if n else 0
    finally:
        sink.close()
    log.info("retailer=%s items=%d desactivados=%d", cfg.id, n, gone)
    return n


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--retailer", help="id de la tienda (modo local, ignora 'enabled')")
    args = ap.parse_args()

    if args.retailer:
        cfg = next(c for c in load_retailers(include_disabled=True) if c.id == args.retailer)
        run(cfg)
        return

    failed = []
    for cfg in load_retailers():
        try:
            run(cfg)
        except Exception:  # una tienda caída no detiene a las demás
            log.exception("falló la tienda %s", cfg.id)
            failed.append(cfg.id)
    if failed:
        raise SystemExit(f"tiendas con error: {', '.join(failed)}")


if __name__ == "__main__":
    main()
