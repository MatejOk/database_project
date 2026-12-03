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
    sku             VARCHAR(50) NOT NULL UNIQUE,
    name            VARCHAR(150) NOT NULL,
    category        VARCHAR(50),
    unit            VARCHAR(20) NOT NULL,
    unit_weight_kg  DECIMAL(10, 3),
    min_stock       DECIMAL(12, 3),
    created_at      TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at      TIMESTAMP
);

-- 2. Fizyczne miejsca składowania w magazynie
CREATE TABLE locations (
    id              INTEGER PRIMARY KEY,
    code            VARCHAR(30) NOT NULL UNIQUE,
    zone            VARCHAR(30),
    max_weight_kg   DECIMAL(12, 3),
    is_active       BOOLEAN DEFAULT TRUE
);

-- 3. Kontrahenci (dostawcy i odbiorcy)
CREATE TABLE contractors (
    id              INTEGER PRIMARY KEY,
    name            VARCHAR(150) NOT NULL,
    tax_id          VARCHAR(20),
    contractor_type VARCHAR(20),
    email           VARCHAR(120)
);

-- 4. Aktualny stan produktów w lokalizacjach (relacja N:M: products <-> locations)
CREATE TABLE stock_levels (
    product_id      INTEGER NOT NULL,
    location_id     INTEGER NOT NULL,
    quantity        DECIMAL(12, 3) NOT NULL,
    updated_at      TIMESTAMP,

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
    movement_type     VARCHAR(10) NOT NULL,
    quantity          DECIMAL(12, 3) NOT NULL,
    unit_price        DECIMAL(12, 2),
    document_ref      VARCHAR(60),
    created_at        TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    FOREIGN KEY (product_id) REFERENCES products(id),
    FOREIGN KEY (contractor_id) REFERENCES contractors(id),
    FOREIGN KEY (from_location_id) REFERENCES locations(id),
    FOREIGN KEY (to_location_id) REFERENCES locations(id)
);
