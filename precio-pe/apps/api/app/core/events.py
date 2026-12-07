"""Publicación de eventos en Pub/Sub (usa el emulador si PUBSUB_EMULATOR_HOST está definido)."""
import json
from functools import lru_cache

from google.cloud import pubsub_v1

from app.config import settings


@lru_cache
def _publisher() -> pubsub_v1.PublisherClient:
    return pubsub_v1.PublisherClient()


def publish(topic: str, payload: dict, **attrs: str) -> None:
    path = _publisher().topic_path(settings.gcp_project, topic)
    _publisher().publish(path, json.dumps(payload, default=str).encode(), **attrs)
