"""Punto de entrada del Cloud Run Job.

- En Cloud Run Jobs: cada tarea toma la tienda N según CLOUD_RUN_TASK_INDEX
  (configura --tasks igual al número de tiendas activas).
- En local: python -m scrapers.run_job --retailer demo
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
    finally:
        sink.close()
    log.info("retailer=%s items=%d", cfg.id, n)
    return n


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--retailer", help="id de la tienda (modo local, ignora 'enabled')")
    ap.add_argument("--all", action="store_true",
                    help="extrae todas las tiendas activas, una tras otra (modo VPS/cron)")
    args = ap.parse_args()

    if args.all:
        failed = []
        for cfg in load_retailers():
            try:
                run(cfg)
            except Exception:  # una tienda caída no detiene a las demás
                log.exception("falló la tienda %s", cfg.id)
                failed.append(cfg.id)
        if failed:
            raise SystemExit(f"tiendas con error: {', '.join(failed)}")
        return

    if args.retailer:
        cfg = next(c for c in load_retailers(include_disabled=True) if c.id == args.retailer)
        run(cfg)
        return

    retailers = load_retailers()
    idx = int(os.environ.get("CLOUD_RUN_TASK_INDEX", 0))
    if idx >= len(retailers):
        log.info("tarea %d sin tienda asignada", idx)
        return
    run(retailers[idx])


if __name__ == "__main__":
    main()
