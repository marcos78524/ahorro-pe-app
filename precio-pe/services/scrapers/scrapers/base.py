from dataclasses import dataclass, field
from typing import Iterator, Protocol


@dataclass
class RetailerConfig:
    id: str
    label: str
    platform: str
    base_url: str
    module: str
    enabled: bool = False
    delay_s: float = 2.0
    categories: list[str] = field(default_factory=list)


@dataclass
class ScrapedItem:
    retailer_id: str
    product_id: str              # id del producto en la tienda
    title: str
    url: str
    price: float | None
    list_price: float | None = None
    card_price: float | None = None
    brand: str | None = None
    ean: str | None = None
    image: str | None = None
    in_stock: bool = True
    category_path: str | None = None

    @property
    def kid(self) -> str:
        return f"{self.retailer_id}#{self.product_id}"


class Connector(Protocol):
    def scrape(self, cfg: RetailerConfig) -> Iterator[ScrapedItem]: ...
