"""Generowanie kontrahentów (tabela ``contractors``).

Nazwiska, numery NIP i domeny darmowych skrzynek pocztowych pochodzą
z biblioteki Faker w polskiej wersji językowej.
"""

import re
import unicodedata
from dataclasses import dataclass
from random import Random

from faker import Faker

SUPPLIER_SHARE = 0.2
"""Udział dostawców wśród wszystkich kontrahentów."""

BOTH_SHARE = 0.1
"""Udział firm typu ``BOTH``, które są jednocześnie dostawcami i klientami."""

PRIVATE_CLIENT_SHARE = 0.2
"""Udział osób prywatnych bez numeru NIP wśród klientów."""

MIN_SUPPLIERS = 2
"""Najmniejsza liczba dostawców, niezależnie od ``SUPPLIER_SHARE``."""

MIN_CLIENTS = 2
"""Najmniejsza liczba klientów."""

MIN_CONTRACTORS = MIN_SUPPLIERS + MIN_CLIENTS
"""Najmniejsza dopuszczalna liczba kontrahentów."""

COMPANY_NAMES = {
    "SUPPLIER": ["{} Dystrybucja Sp. z o.o.", "Hurtownia Elektroniczna {}", "{} Electronics S.A."],
    "CLIENT": ["{} Software Sp. z o.o.", "Serwis Komputerowy {}", "Biuro Rachunkowe {}", "{} Logistyka Sp. z o.o."],
    "BOTH": ["{} Systemy IT Sp. z o.o.", "{} Technologie S.A."],
}
"""Wzorce nazw firm dla każdego typu kontrahenta; ``{}`` zastępowane jest nazwiskiem."""

MAILBOXES = {"SUPPLIER": "sprzedaz", "CLIENT": "biuro", "BOTH": "kontakt"}
"""Nazwa skrzynki w adresie e-mail firmy dla każdego typu kontrahenta."""


@dataclass
class Contractor:
    """Jeden wiersz tabeli ``contractors``."""

    id: int
    """Identyfikator kontrahenta."""

    name: str
    """Nazwa firmy albo imię i nazwisko osoby prywatnej."""

    tax_id: str | None
    """Numer NIP; ``None`` dla osoby prywatnej."""

    contractor_type: str
    """``SUPPLIER``, ``CLIENT`` albo ``BOTH``."""

    email: str
    """Adres e-mail kontrahenta."""


def generate_contractors_data(rng: Random, count: int) -> list[Contractor]:
    """Tworzy dostawców, klientów i firmy, które są jednym i drugim.

    Liczbę dostawców wyznacza ``SUPPLIER_SHARE``, ale nigdy nie jest mniejsza
    niż ``MIN_SUPPLIERS``. Liczbę firm typu ``BOTH`` wyznacza ``BOTH_SHARE``,
    a pozostali kontrahenci to klienci. Część klientów, określona przez
    ``PRIVATE_CLIENT_SHARE``, to osoby prywatne bez numeru NIP.

    Args:
        rng: Generator liczb losowych współdzielony przez wszystkie skrypty.
        count: Liczba kontrahentów, co najmniej ``MIN_CONTRACTORS``.

    Returns:
        Lista kontrahentów z identyfikatorami od 1.
    """
    fake = Faker("pl_PL")
    fake.seed_instance(rng.randrange(2**32))

    suppliers = max(MIN_SUPPLIERS, int(count * SUPPLIER_SHARE))
    both = int(count * BOTH_SHARE)
    types = ["SUPPLIER"] * suppliers + ["BOTH"] * both + ["CLIENT"] * (count - suppliers - both)
    rng.shuffle(types)

    contractors = []

    for contractor_id, contractor_type in enumerate(types, start=1):
        if contractor_type == "CLIENT" and rng.random() < PRIVATE_CLIENT_SHARE:
            contractors.append(_private_client(fake, rng, contractor_id))
        else:
            contractors.append(_company(fake, rng, contractor_id, contractor_type))

    return contractors


def _company(fake: Faker, rng: Random, contractor_id: int, contractor_type: str) -> Contractor:
    """Tworzy firmę z nazwą, numerem NIP i adresem e-mail w domenie firmy."""
    surname = fake.unique.last_name_male()

    return Contractor(
        id=contractor_id,
        name=rng.choice(COMPANY_NAMES[contractor_type]).format(surname),
        tax_id=fake.unique.company_vat(),
        contractor_type=contractor_type,
        email=f"{MAILBOXES[contractor_type]}@{_slugify(surname)}.pl",
    )


def _private_client(fake: Faker, rng: Random, contractor_id: int) -> Contractor:
    """Tworzy osobę prywatną bez numeru NIP, z adresem w darmowej poczcie."""
    if rng.random() < 0.5:
        first_name, last_name = fake.first_name_male(), fake.last_name_male()
    else:
        first_name, last_name = fake.first_name_female(), fake.last_name_female()

    return Contractor(
        id=contractor_id,
        name=f"{first_name} {last_name}",
        tax_id=None,
        contractor_type="CLIENT",
        email=f"{_slugify(first_name)}.{_slugify(last_name)}@{fake.free_email_domain()}",
    )


def _slugify(text: str) -> str:
    """Zamienia tekst na małe litery bez polskich znaków, np. ``Łuczak`` na ``luczak``."""
    ascii_text = unicodedata.normalize("NFKD", text.replace("ł", "l").replace("Ł", "L"))
    ascii_text = ascii_text.encode("ascii", "ignore").decode()

    return re.sub(r"[^a-z0-9]+", "-", ascii_text.lower()).strip("-")
