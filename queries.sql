-- (a) PENDING transfers older than 1 hour, with customer and recipient names
SELECT t.id, c.full_name AS customer, r.full_name AS recipient,
       t.amount, t.fee, t.total, t.created_at
FROM transfers t
JOIN customers  c ON c.id = t.customer_id
JOIN recipients r ON r.id = t.recipient_id
WHERE t.status = 'PENDING'
  AND t.created_at < now() - interval '1 hour'
ORDER BY t.created_at;

-- (b) Total amount and fees per customer this month, highest first
-- Assumption: all statuses count. Add AND t.status = 'PAID' to count only completed ones.
SELECT c.id, c.full_name,
       SUM(t.amount) AS total_amount,
       SUM(t.fee)    AS total_fees
FROM transfers t
JOIN customers c ON c.id = t.customer_id
WHERE t.created_at >= date_trunc('month', now())
GROUP BY c.id, c.full_name
ORDER BY total_amount DESC;

-- (c) Customers who have never sent a transfer
SELECT c.id, c.full_name, c.email
FROM customers c
WHERE NOT EXISTS (SELECT 1 FROM transfers t WHERE t.customer_id = c.id);