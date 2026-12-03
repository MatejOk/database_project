"""Generowanie produktów (tabela ``products``).

Produkty pochodzą z ręcznie przygotowanego katalogu ``CATALOG``, dzięki czemu
nazwy, wagi i ceny są realistyczne. Losowane są tylko daty utworzenia
i ostatniej edycji karty produktu.
"""

from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
from decimal import Decimal
from random import Random
from typing import NamedTuple

import holidays

POLISH_HOLIDAYS = holidays.country_holidays("PL")
"""Polskie dni świąteczne, w które firma i magazyn nie pracują."""

EXISTING_PRODUCT_MAX_AGE_DAYS = 365
"""Produkty istniejące przed początkiem okresu powstały najwyżej tyle dni wcześniej."""

NEW_PRODUCT_SHARE = 0.15
"""Udział produktów, które pojawiają się dopiero w trakcie okresu."""

NEW_PRODUCT_DELAY_DAYS = 14
"""Nowy produkt pojawia się najwcześniej tyle dni po początku okresu."""

NEW_PRODUCT_MIN_LIFETIME_DAYS = 30
"""Nowy produkt pojawia się najpóźniej tyle dni przed końcem okresu, żeby zdążył mieć ruchy."""

MIN_PERIOD_DAYS = NEW_PRODUCT_DELAY_DAYS + NEW_PRODUCT_MIN_LIFETIME_DAYS + 7
"""Najkrótszy okres symulacji.

Nowe produkty dostają co najmniej tydzień na pojawienie się, bo w każdym
tygodniu jest dzień roboczy.
"""

EDITED_PRODUCT_SHARE = 0.3
"""Udział produktów, których karta była edytowana po utworzeniu."""


class CatalogItem(NamedTuple):
    """Pozycja katalogu, z której powstaje jeden produkt."""

    sku: str
    """Unikalny kod magazynowy."""

    name: str
    """Nazwa produktu."""

    category: str
    """Kategoria: Elektronika, Kable, Akcesoria albo Inne."""

    unit: str
    """Jednostka miary: ``szt.``, ``m`` albo ``kg``."""

    unit_weight_kg: str
    """Waga jednej jednostki w kilogramach."""

    purchase_price: str
    """Cena zakupu jednej jednostki w złotych."""

    min_stock: int
    """Próg alarmowy niskiego stanu."""


CATALOG = [
    CatalogItem("LAPTOP-THINKPAD-T16", "Lenovo ThinkPad T16 Gen 2", "Elektronika", "szt.", "1.810", "4200.00", 10),
    CatalogItem("LAPTOP-THINKPAD-X1", "Lenovo ThinkPad X1 Carbon Gen 11", "Elektronika", "szt.", "1.120", "6900.00", 5),
    CatalogItem("LAPTOP-LATITUDE-5440", "Dell Latitude 5440", "Elektronika", "szt.", "1.450", "3700.00", 10),
    CatalogItem("LAPTOP-ELITEBOOK-840", "HP EliteBook 840 G10", "Elektronika", "szt.", "1.360", "4800.00", 8),
    CatalogItem("LAPTOP-PROBOOK-450", "HP ProBook 450 G10", "Elektronika", "szt.", "1.790", "3100.00", 12),
    CatalogItem("MONITOR-DELL-P2423D", "Monitor Dell P2423D 23,8\"", "Elektronika", "szt.", "5.550", "899.00", 15),
    CatalogItem("MONITOR-DELL-U2724D", "Monitor Dell UltraSharp U2724D 27\"", "Elektronika", "szt.", "6.700", "1899.00", 6),
    CatalogItem("MONITOR-LG-27UL500", "Monitor LG 27UL500-W 27\" 4K", "Elektronika", "szt.", "5.400", "1099.00", 8),
    CatalogItem("MONITOR-SAMSUNG-S24C450", "Monitor Samsung S24C450 24\"", "Elektronika", "szt.", "3.900", "549.00", 20),
    CatalogItem("NET-TPLINK-AX55", "Router TP-Link Archer AX55", "Elektronika", "szt.", "0.520", "289.00", 15),
    CatalogItem("NET-MIKROTIK-HAP-AX2", "Router MikroTik hAP ax2", "Elektronika", "szt.", "0.350", "349.00", 10),
    CatalogItem("NET-UBIQUITI-USW-LITE-8", "Switch Ubiquiti UniFi Switch Lite 8 PoE", "Elektronika", "szt.", "0.540", "459.00", 8),
    CatalogItem("NET-CISCO-CBS110-24T", "Switch Cisco CBS110-24T", "Elektronika", "szt.", "2.550", "699.00", 5),
    CatalogItem("SSD-SAMSUNG-990PRO-1TB", "Dysk SSD Samsung 990 PRO 1 TB", "Elektronika", "szt.", "0.009", "389.00", 20),
    CatalogItem("SSD-KINGSTON-NV2-1TB", "Dysk SSD Kingston NV2 1 TB", "Elektronika", "szt.", "0.007", "219.00", 30),
    CatalogItem("SSD-CRUCIAL-MX500-1TB", "Dysk SSD Crucial MX500 1 TB SATA", "Elektronika", "szt.", "0.045", "279.00", 15),
    CatalogItem("PRINTER-BROTHER-HL-L2350DW", "Drukarka laserowa Brother HL-L2350DW", "Elektronika", "szt.", "7.200", "499.00", 5),
    CatalogItem("UPS-APC-BX700", "Zasilacz UPS APC Back-UPS 700 VA", "Elektronika", "szt.", "5.500", "399.00", 6),
    CatalogItem("KAB-UTP-KAT6", "Kabel U/UTP kat. 6", "Kable", "m", "0.040", "1.45", 1000),
    CatalogItem("KAB-FTP-KAT6A", "Kabel F/FTP kat. 6A", "Kable", "m", "0.065", "3.20", 500),
    CatalogItem("KAB-YDY-3X2-5", "Przewód YDY 3x2,5 mm²", "Kable", "m", "0.125", "5.90", 800),
    CatalogItem("KAB-RG6", "Kabel koncentryczny RG-6", "Kable", "m", "0.050", "1.80", 500),
    CatalogItem("KAB-FIBER-SM-4J", "Kabel światłowodowy SM 4J", "Kable", "m", "0.035", "2.60", 600),
    CatalogItem("KAB-PATCH-KAT6-1M", "Patchcord U/UTP kat. 6 1 m", "Kable", "szt.", "0.040", "6.50", 100),
    CatalogItem("KAB-PATCH-KAT6-3M", "Patchcord U/UTP kat. 6 3 m", "Kable", "szt.", "0.090", "10.50", 60),
    CatalogItem("KAB-HDMI21-2M", "Kabel HDMI 2.1 2 m", "Kable", "szt.", "0.140", "34.00", 50),
    CatalogItem("KAB-DP14-2M", "Kabel DisplayPort 1.4 2 m", "Kable", "szt.", "0.135", "41.00", 30),
    CatalogItem("KAB-USBC-1M", "Kabel USB-C – USB-C 100 W 1 m", "Kable", "szt.", "0.045", "19.00", 60),
    CatalogItem("ACC-LOGI-MX-MASTER-3S", "Mysz Logitech MX Master 3S", "Akcesoria", "szt.", "0.141", "339.00", 15),
    CatalogItem("ACC-LOGI-M185", "Mysz bezprzewodowa Logitech M185", "Akcesoria", "szt.", "0.075", "49.00", 40),
    CatalogItem("ACC-LOGI-MX-KEYS-S", "Klawiatura Logitech MX Keys S", "Akcesoria", "szt.", "0.810", "449.00", 10),
    CatalogItem("ACC-DELL-KB216", "Klawiatura Dell KB216", "Akcesoria", "szt.", "0.500", "59.00", 30),
    CatalogItem("ACC-DELL-WD19S", "Stacja dokująca Dell WD19S", "Akcesoria", "szt.", "1.400", "799.00", 8),
    CatalogItem("ACC-JABRA-EVOLVE2-40", "Słuchawki Jabra Evolve2 40", "Akcesoria", "szt.", "0.140", "389.00", 12),
    CatalogItem("ACC-LOGI-C920", "Kamera internetowa Logitech C920", "Akcesoria", "szt.", "0.162", "289.00", 10),
    CatalogItem("ACC-BAG-15-6", "Torba na laptopa 15,6\"", "Akcesoria", "szt.", "0.650", "119.00", 20),
    CatalogItem("MAT-CABLE-TIES-200", "Opaski zaciskowe 200 mm (luzem)", "Inne", "kg", "1.000", "38.00", 20),
    CatalogItem("MAT-STRETCH-FILM", "Folia stretch 23 µm", "Inne", "kg", "1.000", "9.50", 50),
    CatalogItem("MAT-ARCTIC-MX4", "Pasta termoprzewodząca Arctic MX-4 4 g", "Inne", "szt.", "0.010", "19.00", 30),
    CatalogItem("MAT-AIR-DUSTER", "Sprężone powietrze 400 ml", "Inne", "szt.", "0.290", "14.00", 40),
]
"""Katalog produktów. Każda pozycja staje się jednym wierszem tabeli ``products``."""

PURCHASE_PRICES = {item.sku: Decimal(item.purchase_price) for item in CATALOG}
"""Ceny zakupu z ``CATALOG`` w postaci ``{sku: cena}``."""


@dataclass
class Product:
    """Jeden wiersz tabeli ``products``."""

    id: int
    """Identyfikator produktu."""

    sku: str
    """Unikalny kod magazynowy."""

    name: str
    """Nazwa produktu."""

    category: str
    """Kategoria towaru."""

    unit: str
    """Jednostka miary."""

    unit_weight_kg: Decimal
    """Waga jednej jednostki w kilogramach."""

    min_stock: int
    """Próg alarmowy niskiego stanu."""

    created_at: datetime
    """Moment dodania produktu do bazy."""

    updated_at: datetime
    """Moment ostatniej edycji karty produktu."""


def purchase_price(product: Product) -> Decimal:
    """Zwraca katalogową cenę zakupu produktu.

    Args:
        product: Produkt, którego cenę chcemy poznać.

    Returns:
        Cena zakupu jednej jednostki w złotych.
    """
    return PURCHASE_PRICES[product.sku]


def generate_products_data(rng: Random, start: date, end: date) -> list[Product]:
    """Tworzy po jednym produkcie dla każdej pozycji katalogu ``CATALOG``.

    Większość produktów powstała przed początkiem okresu, najwyżej
    ``EXISTING_PRODUCT_MAX_AGE_DAYS`` dni wcześniej. Część określona przez
    ``NEW_PRODUCT_SHARE`` pojawia się w trakcie okresu, w granicach wyznaczonych
    przez ``NEW_PRODUCT_DELAY_DAYS`` i ``NEW_PRODUCT_MIN_LIFETIME_DAYS``.
    Karty części produktów, określonej przez ``EDITED_PRODUCT_SHARE``, były później edytowane.

    Args:
        rng: Generator liczb losowych współdzielony przez wszystkie skrypty.
        start: Pierwszy dzień symulowanych ruchów.
        end: Ostatni dzień symulowanych ruchów; co najmniej ``MIN_PERIOD_DAYS`` po ``start``.

    Returns:
        Lista produktów z identyfikatorami od 1.
    """
    products = []
    new_products_from = start + timedelta(days=NEW_PRODUCT_DELAY_DAYS)
    new_products_to = end - timedelta(days=NEW_PRODUCT_MIN_LIFETIME_DAYS)
    existing_products_from = start - timedelta(days=EXISTING_PRODUCT_MAX_AGE_DAYS)

    for product_id, item in enumerate(CATALOG, start=1):
        if rng.random() < NEW_PRODUCT_SHARE:
            created_at = _random_moment(rng, new_products_from, new_products_to)
        else:
            created_at = _random_moment(rng, existing_products_from, start - timedelta(days=1))

        updated_at = created_at
        if rng.random() < EDITED_PRODUCT_SHARE:
            updated_at = _random_moment(rng, created_at.date() + timedelta(days=1), end)

        products.append(Product(
            id=product_id,
            sku=item.sku,
            name=item.name,
            category=item.category,
            unit=item.unit,
            unit_weight_kg=Decimal(item.unit_weight_kg),
            min_stock=item.min_stock,
            created_at=created_at,
            updated_at=updated_at,
        ))

    return products


def working_days(start: date, end: date) -> list[date]:
    """Zwraca dni od poniedziałku do piątku z pominięciem ``POLISH_HOLIDAYS``.

    Args:
        start: Pierwszy dzień zakresu.
        end: Ostatni dzień zakresu.

    Returns:
        Dni robocze w kolejności chronologicznej.
    """
    all_days = [start + timedelta(days=offset) for offset in range((end - start).days + 1)]

    return [day for day in all_days if day.weekday() < 5 and day not in POLISH_HOLIDAYS]


def _random_moment(rng: Random, first_day: date, last_day: date) -> datetime:
    """Losuje moment w godzinach pracy biura w jednym z dni roboczych między podanymi dniami."""
    day = rng.choice(working_days(first_day, last_day))

    return datetime.combine(day, time(rng.randint(8, 15), rng.randint(0, 59)))
