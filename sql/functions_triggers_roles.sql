-- Funkcje, wyzwalacze i role. Uruchamiać po schema.sql, a przed załadowaniem danych:
-- wyzwalacz update_stock_levels sam wypełnia tabelę stock_levels podczas wstawiania ruchów.

-- ============================================================
-- FUNKCJE
-- ============================================================

-- 1. Łączny stan produktu na wszystkich lokalizacjach
CREATE OR REPLACE FUNCTION product_stock(p_product_id INTEGER)
RETURNS NUMERIC
LANGUAGE sql
AS $$
    SELECT COALESCE(SUM(quantity), 0)
    FROM stock_levels
    WHERE product_id = p_product_id;
$$;

-- 2. Ile kilogramów zmieści się jeszcze na lokalizacji
CREATE OR REPLACE FUNCTION free_capacity_kg(p_location_id INTEGER)
RETURNS NUMERIC
LANGUAGE sql
AS $$
    SELECT l.max_weight_kg - COALESCE(SUM(s.quantity * p.unit_weight_kg), 0)
    FROM locations l
    LEFT JOIN stock_levels s ON s.location_id = l.id
    LEFT JOIN products p ON p.id = s.product_id
    WHERE l.id = p_location_id
    GROUP BY l.max_weight_kg;
$$;

-- 3. Produkty, których stan spadł poniżej progu alarmowego (funkcja zwraca tabelę)
CREATE OR REPLACE FUNCTION products_below_minimum()
RETURNS TABLE (sku VARCHAR, name VARCHAR, stock NUMERIC, min_stock NUMERIC)
LANGUAGE sql
AS $$
    SELECT p.sku, p.name, product_stock(p.id), p.min_stock
    FROM products p
    WHERE product_stock(p.id) < p.min_stock
    ORDER BY product_stock(p.id) / p.min_stock;
$$;

-- ============================================================
-- WYZWALACZE
-- ============================================================

-- 1. Data edycji produktu ustawia się sama
CREATE OR REPLACE FUNCTION set_updated_at()
RETURNS TRIGGER
LANGUAGE plpgsql
AS $$
BEGIN
    NEW.updated_at := LOCALTIMESTAMP(0);
    RETURN NEW;
END;
$$;

CREATE OR REPLACE TRIGGER products_set_updated_at
BEFORE UPDATE ON products
FOR EACH ROW
EXECUTE FUNCTION set_updated_at();

-- 2. PZ tylko od dostawcy, WZ tylko do klienta
CREATE OR REPLACE FUNCTION check_contractor_type()
RETURNS TRIGGER
LANGUAGE plpgsql
AS $$
DECLARE
    v_type VARCHAR;
BEGIN
    SELECT contractor_type INTO v_type
    FROM contractors
    WHERE id = NEW.contractor_id;

    IF NEW.movement_type = 'PZ' AND v_type NOT IN ('SUPPLIER', 'BOTH') THEN
        RAISE EXCEPTION 'Dokument PZ może pochodzić tylko od dostawcy, a kontrahent % jest typu %',
            NEW.contractor_id, v_type;
    END IF;

    IF NEW.movement_type = 'WZ' AND v_type NOT IN ('CLIENT', 'BOTH') THEN
        RAISE EXCEPTION 'Dokument WZ może trafić tylko do klienta, a kontrahent % jest typu %',
            NEW.contractor_id, v_type;
    END IF;

    RETURN NEW;
END;
$$;

CREATE OR REPLACE TRIGGER stock_movements_check_contractor_type
BEFORE INSERT ON stock_movements
FOR EACH ROW
EXECUTE FUNCTION check_contractor_type();

-- 3. Każdy ruch sam zmienia stan magazynu. SECURITY DEFINER pozwala zmienić stock_levels
--    także użytkownikowi, który nie ma do tej tabeli uprawnień, ale tylko przez ruch.
CREATE OR REPLACE FUNCTION update_stock_levels()
RETURNS TRIGGER
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = public
AS $$
DECLARE
    v_quantity NUMERIC;
    v_unit_weight NUMERIC;
BEGIN
    IF NEW.from_location_id IS NOT NULL THEN
        SELECT quantity INTO v_quantity
        FROM stock_levels
        WHERE product_id = NEW.product_id AND location_id = NEW.from_location_id;

        IF v_quantity IS NULL OR v_quantity < NEW.quantity THEN
            RAISE EXCEPTION 'Na lokalizacji % leży % jednostek produktu %, a ruch zabiera %',
                NEW.from_location_id, COALESCE(v_quantity, 0), NEW.product_id, NEW.quantity;
        END IF;

        IF v_quantity = NEW.quantity THEN
            DELETE FROM stock_levels
            WHERE product_id = NEW.product_id AND location_id = NEW.from_location_id;
        ELSE
            UPDATE stock_levels
            SET quantity = quantity - NEW.quantity, updated_at = NEW.created_at
            WHERE product_id = NEW.product_id AND location_id = NEW.from_location_id;
        END IF;
    END IF;

    IF NEW.to_location_id IS NOT NULL THEN
        SELECT unit_weight_kg INTO v_unit_weight
        FROM products
        WHERE id = NEW.product_id;

        IF NEW.quantity * v_unit_weight > free_capacity_kg(NEW.to_location_id) THEN
            RAISE EXCEPTION 'Na lokalizacji % nie zmieści się % kg',
                NEW.to_location_id, NEW.quantity * v_unit_weight;
        END IF;

        INSERT INTO stock_levels (product_id, location_id, quantity, updated_at)
        VALUES (NEW.product_id, NEW.to_location_id, NEW.quantity, NEW.created_at)
        ON CONFLICT (product_id, location_id)
        DO UPDATE SET quantity = stock_levels.quantity + EXCLUDED.quantity,
                      updated_at = EXCLUDED.updated_at;
    END IF;

    RETURN NEW;
END;
$$;

CREATE OR REPLACE TRIGGER stock_movements_update_stock_levels
AFTER INSERT ON stock_movements
FOR EACH ROW
EXECUTE FUNCTION update_stock_levels();

-- ============================================================
-- ROLE
-- ============================================================

-- Role są wspólne dla całego serwera, dlatego powstają tylko wtedy, gdy jeszcze ich nie ma
DO $$
BEGIN
    IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'administrator') THEN
        CREATE ROLE administrator;
    END IF;
    IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'warehouse_worker') THEN
        CREATE ROLE warehouse_worker;
    END IF;
    IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'analyst') THEN
        CREATE ROLE analyst;
    END IF;
END $$;

-- 1. Administrator: pełny dostęp do wszystkich tabel
GRANT ALL ON ALL TABLES IN SCHEMA public TO administrator;

-- 2. Magazynier: widzi towar i miejsca, rejestruje ruchy, z kontrahentów widzi tylko nazwę i typ
GRANT SELECT ON products, locations, stock_levels, stock_movements TO warehouse_worker;
GRANT SELECT (id, name, contractor_type) ON contractors TO warehouse_worker;
GRANT INSERT ON stock_movements TO warehouse_worker;

-- 3. Analityk: czyta wszystko, niczego nie zmienia
GRANT SELECT ON ALL TABLES IN SCHEMA public TO analyst;
