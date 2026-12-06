from pydantic import BaseModel, Field


class OrderItem(BaseModel):
    kid: str
    qty: int = Field(gt=0)


class OrderCreate(BaseModel):
    module: str
    items: list[OrderItem]
    address: str
    lat: float
    lng: float
    slot: str | None = None          # p. ej. "2026-12-05T10:00/12:00"
    payment_method: str = "yape"     # yape | plin | tarjeta | contraentrega


class OrderQuote(BaseModel):
    subtotal: float
    service_fee: float
    delivery_fee: float
    total: float
