-- Włączenie sprawdzania kluczy obcych w SQLite
PRAGMA foreign_keys = ON;

-- Usunięcie tabel przed ponownym utworzeniem (najpierw tabele z kluczami obcymi)
DROP TABLE IF EXISTS stock_movements;
DROP TABLE IF EXISTS stock_levels;
DROP TABLE IF EXISTS contractors;
DROP TABLE IF EXISTS locations;
DROP TABLE IF EXISTS products;

-- 1. Kartoteka produktów (definicja towarów bez ilości)
CREATE TABLE products (
    id              INTEGER PRIMARY KEY,
    sku             VARCHAR(50) NOT NULL UNIQUE CHECK (sku <> ''),
    name            VARCHAR(150) NOT NULL CHECK (name <> ''),
    category        VARCHAR(50) CHECK (category IN ('Elektronika', 'Kable', 'Akcesoria', 'Inne')),
    unit            VARCHAR(20) NOT NULL CHECK (unit IN ('szt.', 'kg', 'm')),
    unit_weight_kg  DECIMAL(10, 3) CHECK (unit_weight_kg > 0),
    min_stock       DECIMAL(12, 3) CHECK (min_stock >= 0),
    created_at      TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at      TIMESTAMP,

    CHECK (updated_at >= created_at)
);

-- 2. Fizyczne miejsca składowania w magazynie
CREATE TABLE locations (
    id              INTEGER PRIMARY KEY,
    code            VARCHAR(30) NOT NULL UNIQUE CHECK (code <> ''),
    zone            VARCHAR(30) CHECK (zone IN ('Strefa A', 'Strefa B', 'Strefa C')),
    max_weight_kg   DECIMAL(12, 3) CHECK (max_weight_kg > 0),
    is_active       BOOLEAN NOT NULL DEFAULT TRUE CHECK (is_active IN (0, 1))
);

-- 3. Kontrahenci (dostawcy i odbiorcy)
CREATE TABLE contractors (
    id              INTEGER PRIMARY KEY,
    name            VARCHAR(150) NOT NULL CHECK (name <> ''),
    tax_id          VARCHAR(20) UNIQUE CHECK (LENGTH(tax_id) = 10),
    contractor_type VARCHAR(20) NOT NULL CHECK (contractor_type IN ('SUPPLIER', 'CLIENT', 'BOTH')),
    email           VARCHAR(120) UNIQUE CHECK (email LIKE '%@%.%')
);

-- 4. Aktualny stan produktów w lokalizacjach (relacja N:M: products <-> locations)
CREATE TABLE stock_levels (
    product_id      INTEGER NOT NULL,
    location_id     INTEGER NOT NULL,
    quantity        DECIMAL(12, 3) NOT NULL CHECK (quantity >= 0),
    updated_at      TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,

    PRIMARY KEY (product_id, location_id),
    FOREIGN KEY (product_id) REFERENCES products(id),
    FOREIGN KEY (location_id) REFERENCES locations(id)
);

-- 5. Historia ruchów magazynowych (PZ - przyjęcie, WZ - wydanie, MM - przesunięcie)
CREATE TABLE stock_movements (
    id                INTEGER PRIMARY KEY,
    product_id        INTEGER NOT NULL,
    contractor_id     INTEGER,
    from_location_id  INTEGER,
    to_location_id    INTEGER,
    movement_type     VARCHAR(10) NOT NULL CHECK (movement_type IN ('PZ', 'WZ', 'MM')),
    quantity          DECIMAL(12, 3) NOT NULL CHECK (quantity > 0),
    unit_price        DECIMAL(12, 2) CHECK (unit_price > 0),
    document_ref      VARCHAR(60) NOT NULL CHECK (document_ref <> ''),
    created_at        TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,

    FOREIGN KEY (product_id) REFERENCES products(id),
    FOREIGN KEY (contractor_id) REFERENCES contractors(id),
    FOREIGN KEY (from_location_id) REFERENCES locations(id),
    FOREIGN KEY (to_location_id) REFERENCES locations(id),

    CHECK (
        (movement_type = 'PZ' AND from_location_id IS NULL AND to_location_id IS NOT NULL AND contractor_id IS NOT NULL AND unit_price IS NOT NULL) OR
        (movement_type = 'WZ' AND from_location_id IS NOT NULL AND to_location_id IS NULL AND contractor_id IS NOT NULL AND unit_price IS NOT NULL) OR
        (movement_type = 'MM' AND from_location_id IS NOT NULL AND to_location_id IS NOT NULL AND from_location_id <> to_location_id AND contractor_id IS NULL AND unit_price IS NULL)
    )
);
