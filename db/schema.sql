CREATE TABLE customers (
  id         SERIAL PRIMARY KEY,
  full_name  TEXT NOT NULL,
  email      TEXT NOT NULL UNIQUE,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE recipients (
  id             SERIAL PRIMARY KEY,
  customer_id    INT  NOT NULL REFERENCES customers(id),
  full_name      TEXT NOT NULL,
  account_number TEXT NOT NULL,
  created_at     TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE transfers (
  id           SERIAL PRIMARY KEY,
  customer_id  INT NOT NULL REFERENCES customers(id),
  recipient_id INT NOT NULL REFERENCES recipients(id),
  amount       NUMERIC(12,2) NOT NULL CHECK (amount BETWEEN 10 AND 1000),
  fee          NUMERIC(12,2) NOT NULL CHECK (fee >= 2),
  total        NUMERIC(12,2) NOT NULL,
  status       TEXT NOT NULL DEFAULT 'PENDING'
               CHECK (status IN ('PENDING','PAID','FAILED','CANCELLED')),
  created_at   TIMESTAMPTZ NOT NULL DEFAULT now(),
  CONSTRAINT total_is_amount_plus_fee CHECK (total = amount + fee)
);

CREATE INDEX idx_transfers_customer_created ON transfers (customer_id, created_at DESC);
CREATE INDEX idx_transfers_status_created   ON transfers (status, created_at);
CREATE INDEX idx_recipients_customer        ON recipients (customer_id);