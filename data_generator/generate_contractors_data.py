"""Generowanie kontrahentów (tabela ``contractors``).

Nazwiska, numery NIP i domeny darmowych skrzynek pocztowych pochodzą
z biblioteki Faker w polskiej wersji językowej.
"""

import re
import unicodedata
from dataclasses import dataclass
from random import Random

from faker import Faker

PRIVATE_CLIENT_SHARE = 0.2

COMPANY_NAMES = {
    "SUPPLIER": ["{} Dystrybucja Sp. z o.o.", "Hurtownia Elektroniczna {}", "{} Electronics S.A."],
    "CLIENT": ["{} Software Sp. z o.o.", "Serwis Komputerowy {}", "Biuro Rachunkowe {}", "{} Logistyka Sp. z o.o."],
    "BOTH": ["{} Systemy IT Sp. z o.o.", "{} Technologie S.A."],
}

MAILBOXES = {"SUPPLIER": "sprzedaz", "CLIENT": "biuro", "BOTH": "kontakt"}


@dataclass
class Contractor:
    """Jeden wiersz tabeli ``contractors``.

    Attributes:
        id: Identyfikator kontrahenta.
        name: Nazwa firmy albo imię i nazwisko osoby prywatnej.
        tax_id: Numer NIP; ``None`` dla osoby prywatnej.
        contractor_type: ``SUPPLIER``, ``CLIENT`` albo ``BOTH``.
        email: Adres e-mail kontrahenta.
    """

    id: int
    name: str
    tax_id: str | None
    contractor_type: str
    email: str


def generate_contractors_data(rng: Random, count: int) -> list[Contractor]:
    """Tworzy dostawców, klientów i firmy, które są jednym i drugim.

    Około 20% dostawców, 10% firm typu ``BOTH`` i 70% klientów, przy czym zawsze
    są co najmniej dwaj dostawcy i dwaj klienci. Co piąty klient to osoba
    prywatna bez numeru NIP.

    Args:
        rng: Generator liczb losowych współdzielony przez wszystkie skrypty.
        count: Liczba kontrahentów, co najmniej 4.

    Returns:
        Lista kontrahentów z identyfikatorami od 1.
    """
    fake = Faker("pl_PL")
    fake.seed_instance(rng.randrange(2**32))

    suppliers = max(2, count // 5)
    both = count // 10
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
