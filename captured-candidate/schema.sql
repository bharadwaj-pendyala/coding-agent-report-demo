CREATE TABLE invoices (
    tenant text NOT NULL,
    month text NOT NULL,
    amount_cents integer NOT NULL CHECK (amount_cents >= 0)
);

INSERT INTO invoices VALUES
    ('acme', '2026-11', 1200),
    ('acme', '2026-11', 3000),
    ('other', '2026-11', 900);

CREATE TABLE reports (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    tenant text NOT NULL,
    month text NOT NULL,
    idempotency_key text CHECK (char_length(idempotency_key) BETWEEN 1 AND 80),
    status text NOT NULL DEFAULT 'pending' CHECK (status IN ('pending', 'complete')),
    result jsonb,
    UNIQUE (tenant, idempotency_key)
);
