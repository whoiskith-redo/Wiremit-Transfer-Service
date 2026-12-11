INSERT INTO customers (full_name, email) VALUES
  ('Tendai Moyo',    'tendai@example.com'),
  ('Rudo Chikwanha', 'rudo@example.com'),
  ('Farai Ncube',    'farai@example.com'),
  ('Nyasha Dube',    'nyasha@example.com');  -- never sends a transfer

INSERT INTO recipients (customer_id, full_name, account_number) VALUES
  (1, 'Chipo Moyo',     'ACC-1001'),
  (1, 'Tafara Moyo',    'ACC-1002'),
  (2, 'Blessing Sibanda','ACC-2001'),
  (3, 'Kudzai Ndlovu',  'ACC-3001');

INSERT INTO transfers (customer_id, recipient_id, amount, fee, total, status, created_at) VALUES
  (1, 1, 100.00,  3.00,  103.00, 'PENDING',   now() - interval '3 hours'),
  (1, 1,  50.00,  2.00,   52.00, 'PAID',      now() - interval '5 hours'),
  (1, 2, 500.00, 15.00,  515.00, 'PENDING',   now() - interval '10 minutes'),
  (1, 2,  20.00,  2.00,   22.00, 'CANCELLED', now() - interval '1 hour'),
  (2, 3, 1000.00,30.00, 1030.00, 'PAID',      now() - interval '2 hours'),
  (2, 3,  10.00,  2.00,   12.00, 'FAILED',    now() - interval '4 hours'),
  (2, 3, 200.00,  6.00,  206.00, 'PENDING',   now() - interval '26 hours'),
  (3, 4, 750.00, 22.50,  772.50, 'PAID',      now() - interval '30 minutes'),
  (3, 4, 300.00,  9.00,  309.00, 'PAID',      date_trunc('month', now()) - interval '5 days'),
  (3, 4,  80.00,  2.40,   82.40, 'PENDING',   now() - interval '90 minutes');