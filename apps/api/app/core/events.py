"""Eventos de negocio (pedido creado, pagado…).

Por ahora solo se registran en el log del contenedor (`docker compose logs api`).
Cuando haga falta reaccionar a ellos (avisar al repartidor, WhatsApp, etc.),
este es el único lugar que hay que cambiar.
"""
import json
import logging

log = logging.getLogger("events")


def publish(topic: str, payload: dict, **attrs: str) -> None:
    log.info("evento %s %s %s", topic, attrs, json.dumps(payload, default=str))
