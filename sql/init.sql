-- creamos toda la database
CREATE TABLE IF NOT EXISTS customers (
    id SERIAL PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    email VARCHAR(120) UNIQUE NOT NULL,
    city VARCHAR(80) NOT NULL,
    segment VARCHAR(40) NOT NULL, -- 'Retail', 'Corporate', 'SMB'
    created_at DATE NOT NULL
);

CREATE TABLE IF NOT EXISTS products (
    id SERIAL PRIMARY KEY,
    name VARCHAR(120) NOT NULL,
    category VARCHAR(60) NOT NULL,
    unit_price NUMERIC(10, 2) NOT NULL
);

CREATE TABLE IF NOT EXISTS orders (
    id SERIAL PRIMARY KEY,
    customer_id INT NOT NULL REFERENCES customers(id),
    order_date DATE NOT NULL,
    status VARCHAR(30) NOT NULL, -- 'completed', 'pending', 'cancelled'
    total_amount NUMERIC(12, 2) NOT NULL
);

CREATE TABLE IF NOT EXISTS order_items (
    id SERIAL PRIMARY KEY,
    order_id INT NOT NULL REFERENCES orders(id),
    product_id INT NOT NULL REFERENCES products(id),
    quantity INT NOT NULL,
    unit_price NUMERIC(10, 2) NOT NULL
);

-- Datos semilla (Seed)
INSERT INTO customers (name, email, city, segment, created_at) VALUES
('Ana Torres', 'ana@mail.com', 'Buenos Aires', 'Corporate', '2025-01-15'),
('Lucas Méndez', 'lucas@mail.com', 'Córdoba', 'Retail', '2025-02-10'),
('Sofía Rossi', 'sofia@mail.com', 'Tandil', 'SMB', '2025-03-05'),
('Martín Vega', 'martin@mail.com', 'Rosario', 'Corporate', '2025-04-20'),
('Camila Díaz', 'camila@mail.com', 'Mendoza', 'Retail', '2025-06-12');

INSERT INTO products (name, category, unit_price) VALUES
('Laptop Pro 14"', 'Hardware', 1500.00),
('Monitor 27" 4K', 'Hardware', 450.00),
('Teclado Mecánico', 'Peripherals', 120.00),
('Mouse Inalámbrico', 'Peripherals', 65.00),
('Licencia Analytics Suite', 'Software', 300.00);

INSERT INTO orders (customer_id, order_date, status, total_amount) VALUES
(1, '2026-01-12', 'completed', 3450.00),
(2, '2026-01-25', 'completed', 185.00),
(3, '2026-02-14', 'completed', 1620.00),
(4, '2026-03-03', 'completed', 2400.00),
(5, '2026-03-19', 'cancelled', 450.00),
(1, '2026-04-08', 'completed', 900.00),
(3, '2026-05-21', 'completed', 600.00),
(2, '2026-06-15', 'pending', 1500.00),
(4, '2026-07-02', 'completed', 1950.00),
(5, '2026-08-18', 'completed', 515.00);

INSERT INTO order_items (order_id, product_id, quantity, unit_price) VALUES
(1, 1, 2, 1500.00), (1, 2, 1, 450.00),
(2, 3, 1, 120.00),  (2, 4, 1, 65.00),
(3, 1, 1, 1500.00), (3, 3, 1, 120.00),
(4, 5, 8, 300.00),
(5, 2, 1, 450.00),
(6, 2, 2, 450.00),
(7, 5, 2, 300.00),
(8, 1, 1, 1500.00),
(9, 1, 1, 1500.00), (9, 2, 1, 450.00),
(10, 2, 1, 450.00), (10, 4, 1, 65.00);

CREATE ROLE agent_ro LOGIN PASSWORD 'agent_ro_password';
GRANT SELECT ON ALL TABLES IN SCHEMA public TO agent_ro;