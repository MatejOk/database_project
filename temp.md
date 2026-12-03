Główny opis

Baza danych składa się z pięciu tabel: products, locations, contractors, stock_movements i stock_levels.

Sklasyfikowaliśmy je pod kątem relacji i wyróżniliśmy trzy tabele nadrzędne: products, locations i contractors. Nie mają one kluczy obcych, więc dane dla nich generujemy niezależnie od siebie.

W drugiej kolejności tworzymy oś czasu złożoną z dni roboczych (bez weekendów i świąt). Dla każdego dnia generujemy operacje magazynowe zapisywane w tabeli stock_movements: przyjęcia (PZ), wydania (WZ) i przesunięcia między lokalizacjami (MM). Na początku magazyn jest pusty, więc pierwszego dnia powstaje bilans otwarcia. Skrypt na bieżąco śledzi stan magazynu, dzięki czemu żadna operacja nie wyda więcej towaru, niż leży na lokalizacji, ani nie przekroczy jej nośności.

Ostatni krok to zsumowanie operacji z całej osi czasu i wyliczenie końcowych stanów magazynowych, zapisanych w tabeli stock_levels.

Opis użytych technologii

Skrypty napisaliśmy w języku Python. Dane kontrahentów (nazwiska, numery NIP i adresy e-mail) generujemy za pomocą biblioteki Faker w polskiej wersji językowej, a polskie święta pobieramy z biblioteki holidays. Ze względu na dbałość o rzetelność danych produkty pochodzą z predefiniowanej listy, ponieważ Faker nie generuje realistycznych nazw, wag i cen sprzętu elektronicznego.

Dokumentację wygenerowaliśmy z opisów w kodzie (docstringów) za pomocą biblioteki pdoc.

Gdzie znaleźć dokumentację

Hostowaną dokumentację można znaleźć pod adresem: …

Można ją też otworzyć lokalnie: wystarczy sklonować repozytorium https://github.com/MatejOk/database_project i otworzyć w przeglądarce plik data_generator/docs/index.html.
