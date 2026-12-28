-- Proste zapytania SELECT pokazujące działanie bazy, dane oraz relacje między tabelami
-- Uruchomienie w PostgreSQL: psql -d magazyn -f sql/demo_queries.sql

-- 1. Ile rekordów mamy w każdej tabeli
SELECT 'products' AS tabela, COUNT(*) AS liczba_wierszy FROM products
UNION ALL
SELECT 'locations', COUNT(*) FROM locations
UNION ALL
SELECT 'contractors', COUNT(*) FROM contractors
UNION ALL
SELECT 'stock_levels', COUNT(*) FROM stock_levels
UNION ALL
SELECT 'stock_movements', COUNT(*) FROM stock_movements;

-- 2. Podgląd przykładowych danych z głównych tabel (po 5 wierszy)
SELECT id, sku, name, category, unit, min_stock
FROM products
LIMIT 5;

SELECT id, code, zone, max_weight_kg, is_active
FROM locations
LIMIT 5;

SELECT id, name, contractor_type, tax_id
FROM contractors
LIMIT 5;

-- 3. Relacja N:M (products <-> locations przez tabelę łączącą stock_levels)
-- Pokazuje, jaki produkt leży w jakiej lokalizacji i w jakiej ilości
SELECT
    p.sku,
    p.name AS produkt,
    l.code AS lokalizacja,
    l.zone AS strefa,
    sl.quantity AS ilosc,
    p.unit AS jednostka
FROM stock_levels sl
JOIN products p ON p.id = sl.product_id
JOIN locations l ON l.id = sl.location_id
ORDER BY p.id, l.code
LIMIT 10;

-- 4. Produkty poniżej progu alarmowego (min_stock)
-- Sumuje ilość produktu ze wszystkich lokalizacji i porównuje z min_stock
SELECT
    p.sku,
    p.name AS produkt,
    COALESCE(SUM(sl.quantity), 0) AS stan_calkowity,
    p.min_stock AS prog_alarmowy,
    p.unit AS jednostka
FROM products p
LEFT JOIN stock_levels sl ON sl.product_id = p.id
GROUP BY p.id
HAVING COALESCE(SUM(sl.quantity), 0) < p.min_stock
ORDER BY p.sku;

-- 5. Historia ruchów jednego produktu (ostatnie 10 operacji)
-- Pokazuje relacje stock_movements z products, contractors oraz locations (skąd -> dokąd)
-- Na tym przykładzie widać wszystkie 3 typy ruchów:
--   PZ -> ma kontrahenta i lokalizację docelową (skad = NULL)
--   WZ -> ma kontrahenta i lokalizację źródłową (dokad = NULL)
--   MM -> ma obie lokalizacje, a kontrahent = NULL
SELECT
    m.document_ref AS dokument,
    m.movement_type AS typ,
    p.sku,
    c.name AS kontrahent,
    l_from.code AS skad,
    l_to.code AS dokad,
    m.quantity AS ilosc,
    m.created_at AS data_ruchu
FROM stock_movements m
JOIN products p ON p.id = m.product_id
LEFT JOIN contractors c ON c.id = m.contractor_id
LEFT JOIN locations l_from ON l_from.id = m.from_location_id
LEFT JOIN locations l_to ON l_to.id = m.to_location_id
WHERE p.sku = 'LAPTOP-THINKPAD-T16'
ORDER BY m.created_at DESC, m.id DESC
LIMIT 10;

-- 6. Ile było ruchów i dokumentów każdego typu (PZ, WZ, MM)?
SELECT
    movement_type AS typ_ruchu,
    COUNT(*) AS liczba_pozycji,
    COUNT(DISTINCT document_ref) AS liczba_dokumentow
FROM stock_movements
GROUP BY movement_type
ORDER BY typ_ruchu;

-- 7. Szczegóły jednego dokumentu przyjęcia (PZ/2026/01/001) wraz z wartością pozycji
SELECT
    m.document_ref AS dokument,
    c.name AS dostawca,
    p.sku,
    p.name AS produkt,
    l_to.code AS lokalizacja_docelowa,
    m.quantity AS ilosc,
    m.unit_price AS cena_jedn,
    ROUND(m.quantity * m.unit_price, 2) AS wartosc
FROM stock_movements m
JOIN products p ON p.id = m.product_id
JOIN contractors c ON c.id = m.contractor_id
JOIN locations l_to ON l_to.id = m.to_location_id
WHERE m.document_ref = 'PZ/2026/01/001'
ORDER BY m.id;


