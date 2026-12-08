import pytest

from app.core.catalog.units import assign_groups, parse_size, title_key, unit_price, valid_ean


def test_valid_ean():
    assert valid_ean("7702425804821")
    assert not valid_ean("7702425804822")  # dígito verificador incorrecto
    assert not valid_ean("1577777012")      # código interno de la tienda
    assert not valid_ean(None)


def test_title_key_needs_size():
    assert title_key("Toallitas Húmedas  HUGGIES 48un") == "toallitas humedas huggies 48un"
    assert title_key("Bañera Plegable Rosa") is None


def test_assign_groups_chains_ean_and_title():
    rows = [
        {"kid": "wong#1", "title": "Toallitas Huggies 48un", "ean": "7896018700239"},
        {"kid": "metro#1", "title": "Toallitas Huggies 48un", "ean": "7896018700628"},
        {"kid": "plazavea#1", "title": "Toallas HUGGIES Paquete 48un", "ean": "7896018700628"},
        {"kid": "plazavea#2", "title": "Bañera Rosa", "ean": None},
        {"kid": "wong#2", "title": "Bañera Rosa", "ean": None},
        {"kid": "wong#3", "title": "Pañal G 52un", "ean": None, "product_id": 7},
        {"kid": "metro#3", "title": "Pañales Huggies G x52", "ean": None, "product_id": 7},
    ]
    g = assign_groups(rows)
    assert g["wong#1"] == g["metro#1"] == g["plazavea#1"]
    assert g["plazavea#2"] != g["wong#2"]  # sin tamaño no se juntan
    assert g["wong#3"] == g["metro#3"]
    assert len(set(g.values())) == 4


@pytest.mark.parametrize("title,expected", [
    ("Toallitas Húmedas Huggies Manitos y Carita 80un", (80, "un", 1)),
    ("Toallitas Húmedas HUGGIES Manitos y Carita Desechables Paquete 80un", (80, "un", 1)),
    ("Tripack Toallitas Húmedas Babysec Super Premium 40un", (40, "un", 3)),
    ("Acondicionador Johnson's Baby Frasco 400 ml", (400, "ml", 1)),
    ("Talco para Bebé JOHNSON'S BABY Original Frasco 200g", (200, "g", 1)),
    ("Leche Evaporada Pack x6 400g", (400, "g", 6)),
    ("Pañales Bambo Nature Talla XL 44un", (44, "un", 1)),
    ("Bañera Bebé Priori Splash Rosa", None),
    ("Pack X3 Baberos Para Recién Nacido", None),
    ("Fourpack Toallitas Húmedas Huggies Limpieza Efectiva 48un", (48, "un", 4)),
])
def test_parse_size(title, expected):
    assert parse_size(title) == expected


def test_unit_price():
    assert unit_price(10.40, "Toallitas Huggies 80un") == (0.13, "un")
    assert unit_price(20.0, "Talco 200g") == (100.0, "kg")
    assert unit_price(5.0, "Juguete 1un") is None
