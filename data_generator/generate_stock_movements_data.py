"""Generowanie ruchów magazynowych (tabela ``stock_movements``).

Ruchy powstają w symulacji kolejnych dni roboczych. Symulacja trzyma w pamięci
aktualny stan magazynu (klasa ``Warehouse``), dlatego żaden ruch nie wyda
więcej towaru, niż leży na lokalizacji, ani nie przekroczy jej nośności.

Typy dokumentów:

- ``PZ`` – przyjęcie od dostawcy; ``from_location_id`` jest pusty.
- ``WZ`` – wydanie klientowi; ``to_location_id`` jest pusty.
- ``MM`` – przesunięcie między lokalizacjami; bez kontrahenta i ceny.
"""

import math
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
from decimal import Decimal
from random import Random
from typing import NamedTuple

import holidays

from generate_contractors_data import Contractor
from generate_locations_data import Location, zone_for
from generate_products_data import Product, purchase_price

DOCUMENT_TYPES = ["PZ", "WZ", "MM"]
"""Typy dokumentów: przyjęcie, wydanie i przesunięcie."""

DOCUMENT_TYPE_WEIGHTS = [12, 73, 15]
"""Wagi losowania typów z ``DOCUMENT_TYPES``, w tej samej kolejności."""

DAILY_DOCUMENTS_SPREAD = 0.3
"""Odchylenie standardowe dziennej liczby dokumentów jako ułamek średniej."""

WORKDAY_START = time(7, 0)
"""Godzina, od której powstają dokumenty."""

WORKDAY_END = time(16, 0)
"""Godzina, do której powstają dokumenty."""

POLISH_HOLIDAYS = holidays.country_holidays("PL")
"""Polskie dni świąteczne, w które magazyn nie pracuje."""

OPENING_DOCUMENT_SIZE = 8
"""Liczba produktów na jednym dokumencie PZ bilansu otwarcia."""

RESTOCK_LINES = (3, 10)
"""Najmniejsza i największa liczba produktów na zwykłym dokumencie PZ."""

TARGET_STOCK_FACTOR = (2.0, 3.5)
"""Zakres poziomu, do którego PZ uzupełnia stan, jako wielokrotność ``min_stock``."""

ORDER_STEP = {"szt.": 1, "kg": 5, "m": 100}
"""Wielokrotność, do której zaokrąglana jest ilość na PZ, dla każdej jednostki miary."""

PURCHASE_PRICE_SPREAD = (0.95, 1.05)
"""Zakres mnożnika ceny katalogowej, z którego losowana jest cena zakupu na PZ."""

SALE_MARGIN = (1.18, 1.40)
"""Zakres mnożnika ceny katalogowej, z którego losowana jest stała cena sprzedaży produktu."""

ISSUE_LINES = (1, 5)
"""Najmniejsza i największa liczba produktów na dokumencie WZ."""

ORDER_SIZE_FACTOR = (0.05, 0.3)
"""Zakres wielkości zamówienia klienta jako ułamek ``min_stock`` produktu."""

CLIENT_DISCOUNTS_PERCENT = [0, 0, 3, 5, 8]
"""Rabaty w procentach losowane dla dokumentu WZ; wartość powtórzona jest losowana częściej."""

TRANSFER_LINES = (1, 3)
"""Najmniejsza i największa liczba produktów na dokumencie MM."""


@dataclass
class StockMovement:
    """Jeden wiersz tabeli ``stock_movements``, czyli jedna linia dokumentu."""

    id: int
    """Identyfikator ruchu; kolejne ruchy mają rosnące identyfikatory."""

    product_id: int
    """Przemieszczany produkt."""

    contractor_id: int | None
    """Dostawca przy PZ, klient przy WZ, ``None`` przy MM."""

    from_location_id: int | None
    """Lokalizacja źródłowa; ``None`` przy PZ."""

    to_location_id: int | None
    """Lokalizacja docelowa; ``None`` przy WZ."""

    movement_type: str
    """``PZ``, ``WZ`` albo ``MM``."""

    quantity: int
    """Ilość towaru, zawsze dodatnia."""

    unit_price: Decimal | None
    """Cena jednostkowa; ``None`` przy MM."""

    document_ref: str
    """Numer dokumentu, np. ``PZ/2026/03/004``."""

    created_at: datetime
    """Moment wykonania ruchu."""


class Line(NamedTuple):
    """Linia dokumentu, zanim dokument dostanie numer."""

    product_id: int
    """Przemieszczany produkt."""

    from_location_id: int | None
    """Lokalizacja źródłowa albo ``None``."""

    to_location_id: int | None
    """Lokalizacja docelowa albo ``None``."""

    quantity: int
    """Ilość towaru."""

    unit_price: Decimal | None
    """Cena jednostkowa albo ``None``."""


class Warehouse:
    """Aktualny stan magazynu trzymany w pamięci podczas symulacji.

    Każda zmiana stanu przechodzi przez metodę ``_change``, która nie pozwala
    zejść poniżej zera ani przekroczyć nośności lokalizacji. Nieaktywne
    lokalizacje są pomijane.

    Args:
        locations: Wszystkie lokalizacje magazynu.
    """

    def __init__(self, locations: list[Location]):
        active_locations = [location for location in locations if location.is_active]

        self.zone = {location.id: location.zone for location in active_locations}
        """Strefa każdej aktywnej lokalizacji: ``{id lokalizacji: nazwa strefy}``."""

        self.capacity = {location.id: location.max_weight_kg for location in active_locations}
        """Nośność każdej aktywnej lokalizacji w kilogramach."""

        self.load = {location.id: Decimal(0) for location in active_locations}
        """Aktualna waga towaru na każdej aktywnej lokalizacji w kilogramach."""

        self.stock: dict[int, dict[int, int]] = {}
        """Aktualny stan: ``{id produktu: {id lokalizacji: ilość}}``."""

    def places(self, product: Product) -> dict[int, int]:
        """Zwraca lokalizacje, na których leży produkt, razem z ilościami.

        Args:
            product: Szukany produkt.

        Returns:
            Słownik ``{id lokalizacji: ilość}``.
        """
        return self.stock.setdefault(product.id, {})

    def total(self, product: Product) -> int:
        """Zwraca łączną ilość produktu w całym magazynie.

        Args:
            product: Szukany produkt.

        Returns:
            Suma ilości ze wszystkich lokalizacji.
        """
        return sum(self.places(product).values())

    def receive(self, product: Product, quantity: int, rng: Random) -> list[tuple[int, int]]:
        """Rozkłada przyjmowany towar na lokalizacje ze strefy produktu.

        Najpierw wypełnia lokalizacje, na których produkt już leży, potem
        pozostałe lokalizacje strefy w losowej kolejności.

        Args:
            product: Przyjmowany produkt.
            quantity: Zamówiona ilość.
            rng: Generator liczb losowych.

        Returns:
            Lista par ``(id lokalizacji, ilość)``. Suma ilości może być mniejsza
            od zamówionej, jeśli w strefie zabraknie miejsca.
        """
        holding = list(self.places(product))
        others = [location_id for location_id in self._zone_locations(product) if location_id not in holding]
        rng.shuffle(others)

        parts = self._split_by_free_space(product, quantity, holding + others)

        for location_id, portion in parts:
            self._change(product, location_id, portion)

        return parts

    def issue(self, product: Product, quantity: int) -> list[tuple[int, int]]:
        """Wydaje towar, zaczynając od lokalizacji z najmniejszą ilością.

        Args:
            product: Wydawany produkt.
            quantity: Ilość do wydania; nie większa niż ``total(product)``.

        Returns:
            Lista par ``(id lokalizacji, ilość)``.
        """
        parts = []

        for location_id, available in sorted(self.places(product).items(), key=lambda place: place[1]):
            portion = min(quantity, available)
            if portion > 0:
                parts.append((location_id, portion))
                quantity -= portion

        for location_id, portion in parts:
            self._change(product, location_id, -portion)

        return parts

    def transfer(self, product: Product, rng: Random) -> tuple[int, list[tuple[int, int]]]:
        """Przenosi towar między lokalizacjami jednej strefy.

        Jeśli produkt leży w kilku miejscach, najmniejsza partia trafia do
        pozostałych (scalanie). Jeśli leży w jednym miejscu, połowa zapasu
        trafia na inną lokalizację strefy.

        Args:
            product: Przenoszony produkt; musi leżeć w magazynie.
            rng: Generator liczb losowych.

        Returns:
            Para ``(id lokalizacji źródłowej, lista par (id lokalizacji docelowej, ilość))``.
        """
        places = self.places(product)
        source = min(places, key=places.get)

        if len(places) > 1:
            quantity = places[source]
            targets = [location_id for location_id in places if location_id != source]
            targets.sort(key=places.get, reverse=True)
        else:
            quantity = places[source] // 2
            targets = [location_id for location_id in self._zone_locations(product) if location_id != source]
            rng.shuffle(targets)

        parts = self._split_by_free_space(product, quantity, targets)

        for target, portion in parts:
            self._change(product, source, -portion)
            self._change(product, target, portion)

        return source, parts

    def _zone_locations(self, product: Product) -> list[int]:
        """Zwraca aktywne lokalizacje ze strefy, w której składuje się produkt."""
        return [location_id for location_id, zone in self.zone.items() if zone == zone_for(product)]

    def _split_by_free_space(self, product: Product, quantity: int, targets: list[int]) -> list[tuple[int, int]]:
        """Dzieli ilość między lokalizacje docelowe według wolnego miejsca."""
        parts = []

        for location_id in targets:
            free_weight = self.capacity[location_id] - self.load[location_id]
            portion = min(quantity, int(free_weight // product.unit_weight_kg))
            if portion > 0:
                parts.append((location_id, portion))
                quantity -= portion

        return parts

    def _change(self, product: Product, location_id: int, delta: int) -> None:
        """Zmienia stan produktu na lokalizacji o ``delta`` i pilnuje reguł magazynu.

        Raises:
            ValueError: Gdy stan spadłby poniżej zera albo ładunek przekroczyłby nośność.
        """
        places = self.places(product)
        new_quantity = places.get(location_id, 0) + delta
        new_load = self.load[location_id] + delta * product.unit_weight_kg

        if new_quantity < 0:
            raise ValueError(f"Ujemny stan produktu {product.sku} na lokalizacji {location_id}")
        if new_load > self.capacity[location_id]:
            raise ValueError(f"Przekroczona nośność lokalizacji {location_id}")

        self.load[location_id] = new_load

        if new_quantity == 0:
            del places[location_id]
        else:
            places[location_id] = new_quantity


class MovementSimulation:
    """Symulacja pracy magazynu dzień po dniu.

    Args:
        rng: Generator liczb losowych.
        products: Wszystkie produkty.
        locations: Wszystkie lokalizacje.
        contractors: Wszyscy kontrahenci.
    """

    def __init__(self, rng: Random, products: list[Product], locations: list[Location], contractors: list[Contractor]):
        self.rng = rng
        """Generator liczb losowych."""

        self.products = products
        """Wszystkie produkty."""

        self.warehouse = Warehouse(locations)
        """Stan magazynu zmieniany przez kolejne dokumenty."""

        self.suppliers = [c for c in contractors if c.contractor_type in ("SUPPLIER", "BOTH")]
        """Kontrahenci, od których można przyjąć towar."""

        self.clients = [c for c in contractors if c.contractor_type in ("CLIENT", "BOTH")]
        """Kontrahenci, którym można wydać towar."""

        self.client_weights = [rng.uniform(0.1, 1.0) ** 2 for _ in self.clients]
        """Wagi losowania klientów; część klientów kupuje dużo częściej niż pozostali."""

        self.sale_prices = {p.id: _vary_price(rng, purchase_price(p), SALE_MARGIN) for p in products}
        """Stała cena sprzedaży każdego produktu: cena katalogowa razy mnożnik z ``SALE_MARGIN``."""

        self.document_numbers: dict[tuple[str, int, int], int] = {}
        """Ostatni numer dokumentu dla każdej trójki (typ, rok, miesiąc)."""

        self.movements: list[StockMovement] = []
        """Ruchy utworzone do tej pory."""

    def run(self, days: list[date], docs_per_day: float) -> list[StockMovement]:
        """Przeprowadza symulację dla podanych dni roboczych.

        Pierwszego dnia powstaje bilans otwarcia. Każdego kolejnego dnia powstaje
        losowa liczba dokumentów (średnio ``docs_per_day``, z rozrzutem
        ``DAILY_DOCUMENTS_SPREAD``), a typ każdego z nich jest losowany według
        ``DOCUMENT_TYPE_WEIGHTS``.

        Args:
            days: Dni robocze w kolejności chronologicznej.
            docs_per_day: Średnia liczba dokumentów w ciągu dnia.

        Returns:
            Wszystkie ruchy w kolejności chronologicznej.
        """
        first_day, *other_days = days
        self.opening_balance(first_day)

        for day in other_days:
            count = max(0, round(self.rng.gauss(docs_per_day, docs_per_day * DAILY_DOCUMENTS_SPREAD)))

            for moment in _random_moments(self.rng, day, count):
                document_type = self.rng.choices(DOCUMENT_TYPES, DOCUMENT_TYPE_WEIGHTS)[0]

                if document_type == "PZ":
                    self.restock(moment)
                elif document_type == "WZ":
                    self.sell(moment)
                else:
                    self.relocate(moment)

        return self.movements

    def opening_balance(self, day: date) -> None:
        """Przyjmuje na stan wszystkie istniejące produkty kilkoma dokumentami PZ.

        Na jednym dokumencie jest najwyżej ``OPENING_DOCUMENT_SIZE`` produktów.

        Args:
            day: Pierwszy dzień symulacji.
        """
        products = self.available_products(datetime.combine(day, time(0, 0)))
        self.rng.shuffle(products)

        batches = [products[i:i + OPENING_DOCUMENT_SIZE] for i in range(0, len(products), OPENING_DOCUMENT_SIZE)]
        moments = _random_moments(self.rng, day, len(batches))

        for moment, batch in zip(moments, batches):
            self.receive(moment, batch)

    def restock(self, moment: datetime) -> None:
        """Zamawia produkty, których stan spadł poniżej ``min_stock``.

        Na jeden dokument trafia liczba produktów z zakresu ``RESTOCK_LINES``,
        zaczynając od produktów z największym niedoborem.

        Args:
            moment: Moment wystawienia dokumentu PZ.
        """
        missing = [p for p in self.available_products(moment) if self.warehouse.total(p) < p.min_stock]
        missing.sort(key=lambda p: self.warehouse.total(p) / p.min_stock)

        self.receive(moment, missing[:self.rng.randint(*RESTOCK_LINES)])

    def receive(self, moment: datetime, products: list[Product]) -> None:
        """Tworzy dokument PZ od losowego dostawcy.

        Stan każdego produktu jest uzupełniany do poziomu ``min_stock`` razy
        mnożnik z ``TARGET_STOCK_FACTOR``, a ilość zaokrąglana w górę według
        ``ORDER_STEP``. Cena zakupu to cena katalogowa razy mnożnik
        z ``PURCHASE_PRICE_SPREAD``.

        Args:
            moment: Moment wystawienia dokumentu.
            products: Produkty do przyjęcia.
        """
        supplier = self.rng.choice(self.suppliers)
        lines = []

        for product in products:
            target = product.min_stock * self.rng.uniform(*TARGET_STOCK_FACTOR)
            quantity = _round_up(target - self.warehouse.total(product), ORDER_STEP[product.unit])
            price = _vary_price(self.rng, purchase_price(product), PURCHASE_PRICE_SPREAD)

            for location_id, portion in self.warehouse.receive(product, quantity, self.rng):
                lines.append(Line(product.id, None, location_id, portion, price))

        self.add_document("PZ", moment, supplier, lines)

    def sell(self, moment: datetime) -> None:
        """Tworzy dokument WZ: wydanie produktów jednemu klientowi.

        Liczba produktów pochodzi z zakresu ``ISSUE_LINES``. Zamawiana ilość to
        ``min_stock`` razy mnożnik z ``ORDER_SIZE_FACTOR``, ale klient nie dostanie
        więcej, niż jest w magazynie. Cena to cena sprzedaży pomniejszona o rabat
        z ``CLIENT_DISCOUNTS_PERCENT``.

        Args:
            moment: Moment wystawienia dokumentu.
        """
        in_stock = [p for p in self.available_products(moment) if self.warehouse.total(p) > 0]
        if not in_stock:
            return

        client = self.rng.choices(self.clients, self.client_weights)[0]
        discount = Decimal(self.rng.choice(CLIENT_DISCOUNTS_PERCENT)) / 100
        lines = []

        for product in self.rng.sample(in_stock, min(len(in_stock), self.rng.randint(*ISSUE_LINES))):
            demand = max(1, round(product.min_stock * self.rng.uniform(*ORDER_SIZE_FACTOR)))
            quantity = min(demand, self.warehouse.total(product))
            price = _money(self.sale_prices[product.id] * (1 - discount))

            for location_id, portion in self.warehouse.issue(product, quantity):
                lines.append(Line(product.id, location_id, None, portion, price))

        self.add_document("WZ", moment, client, lines)

    def relocate(self, moment: datetime) -> None:
        """Tworzy dokument MM: przesunięcia produktów w obrębie ich stref.

        Liczba przesuwanych produktów pochodzi z zakresu ``TRANSFER_LINES``.

        Args:
            moment: Moment wystawienia dokumentu.
        """
        in_stock = [p for p in self.products if self.warehouse.total(p) > 0]
        lines = []

        for product in self.rng.sample(in_stock, min(len(in_stock), self.rng.randint(*TRANSFER_LINES))):
            source, parts = self.warehouse.transfer(product, self.rng)

            for target, portion in parts:
                lines.append(Line(product.id, source, target, portion, None))

        self.add_document("MM", moment, None, lines)

    def available_products(self, moment: datetime) -> list[Product]:
        """Zwraca produkty, które w danym momencie już istnieją w bazie.

        Args:
            moment: Sprawdzany moment.

        Returns:
            Produkty z ``created_at`` nie późniejszym niż ``moment``.
        """
        return [product for product in self.products if product.created_at <= moment]

    def add_document(
        self,
        movement_type: str,
        moment: datetime,
        contractor: Contractor | None,
        lines: list[Line],
    ) -> None:
        """Nadaje dokumentowi numer i zapisuje jego linie jako ruchy magazynowe.

        Dokument bez linii nie dostaje numeru, dzięki czemu numeracja
        w miesiącu nie ma luk.

        Args:
            movement_type: ``PZ``, ``WZ`` albo ``MM``.
            moment: Moment wystawienia dokumentu.
            contractor: Kontrahent albo ``None`` przy MM.
            lines: Linie dokumentu.
        """
        if not lines:
            return

        key = (movement_type, moment.year, moment.month)
        self.document_numbers[key] = self.document_numbers.get(key, 0) + 1
        document_ref = f"{movement_type}/{moment.year}/{moment.month:02}/{self.document_numbers[key]:03}"

        for line in lines:
            self.movements.append(StockMovement(
                id=len(self.movements) + 1,
                product_id=line.product_id,
                contractor_id=contractor.id if contractor else None,
                from_location_id=line.from_location_id,
                to_location_id=line.to_location_id,
                movement_type=movement_type,
                quantity=line.quantity,
                unit_price=line.unit_price,
                document_ref=document_ref,
                created_at=moment,
            ))


def generate_stock_movements_data(
    rng: Random,
    products: list[Product],
    locations: list[Location],
    contractors: list[Contractor],
    start: date,
    end: date,
    docs_per_day: float,
) -> list[StockMovement]:
    """Symuluje pracę magazynu i zwraca wszystkie ruchy.

    Args:
        rng: Generator liczb losowych współdzielony przez wszystkie skrypty.
        products: Wynik ``generate_products_data``.
        locations: Wynik ``generate_locations_data``.
        contractors: Wynik ``generate_contractors_data``.
        start: Pierwszy dzień symulacji.
        end: Ostatni dzień symulacji.
        docs_per_day: Średnia liczba dokumentów w dniu roboczym.

    Returns:
        Ruchy magazynowe w kolejności chronologicznej, z identyfikatorami od 1.
    """
    simulation = MovementSimulation(rng, products, locations, contractors)

    return simulation.run(working_days(start, end), docs_per_day)


def working_days(start: date, end: date) -> list[date]:
    """Zwraca dni od poniedziałku do piątku z pominięciem polskich świąt.

    Args:
        start: Pierwszy dzień zakresu.
        end: Ostatni dzień zakresu.

    Returns:
        Dni robocze w kolejności chronologicznej.
    """
    all_days = [start + timedelta(days=offset) for offset in range((end - start).days + 1)]

    return [day for day in all_days if day.weekday() < 5 and day not in POLISH_HOLIDAYS]


def _random_moments(rng: Random, day: date, count: int) -> list[datetime]:
    """Losuje ``count`` momentów między ``WORKDAY_START`` a ``WORKDAY_END`` i sortuje je rosnąco."""
    opening = datetime.combine(day, WORKDAY_START)
    shift_seconds = int((datetime.combine(day, WORKDAY_END) - opening).total_seconds())
    moments = [opening + timedelta(seconds=rng.randrange(shift_seconds)) for _ in range(count)]

    return sorted(moments)


def _round_up(value: float, step: int) -> int:
    """Zaokrągla w górę do wielokrotności ``step``, np. 230 przy kroku 100 daje 300."""
    return math.ceil(value / step) * step


def _vary_price(rng: Random, price: Decimal, factor_range: tuple[float, float]) -> Decimal:
    """Mnoży cenę przez losowy współczynnik z zakresu ``factor_range``."""
    factor = Decimal(str(round(rng.uniform(*factor_range), 3)))

    return _money(price * factor)


def _money(value: Decimal) -> Decimal:
    """Zaokrągla kwotę do pełnych groszy."""
    return value.quantize(Decimal("0.01"))
