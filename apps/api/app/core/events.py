"""Publicación de eventos.

EVENTS_BACKEND=pubsub -> Google Pub/Sub (usa el emulador si PUBSUB_EMULATOR_HOST está definido)
EVENTS_BACKEND=none   -> no publica nada; solo deja el evento en el log (despliegue en VPS)
"""
import json
import logging
import os
from functools import lru_cache

from app.config import settings

log = logging.getLogger("events")
BACKEND = os.environ.get("EVENTS_BACKEND", "pubsub")


@lru_cache
def _publisher():
    from google.cloud import pubsub_v1  # import diferido: no hace falta en modo "none"
    return pubsub_v1.PublisherClient()


def publish(topic: str, payload: dict, **attrs: str) -> None:
    data = json.dumps(payload, default=str)
    if BACKEND == "none":
        log.info("evento %s %s %s", topic, attrs, data)
        return
    path = _publisher().topic_path(settings.gcp_project, topic)
    _publisher().publish(path, data.encode(), **attrs)
