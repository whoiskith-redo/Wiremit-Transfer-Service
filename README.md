# Wiremit Transfers Service

A small transfers API (FastAPI + PostgreSQL) with Docker and CI.

## Focus
I focused on the backend: input validation, money handled with `Decimal`, and automated tests.

## Run it
```bash
cp .env.example .env
docker compose up --build
```
API: http://localhost:8000 (interactive docs at /docs). The database schema and sample data load automatically on first start. To reset the data, run `docker compose down -v`.

## Run the tests
Start the database, apply the schema, then run pytest:
```bash
docker compose up -d db
export DATABASE_URL=postgresql://wiremit:change_me@localhost:5432/transfers
pip install -r requirements.txt
python -m pytest
```

## Example requests
```bash
curl localhost:8000/health
curl -X POST localhost:8000/transfers -H "Content-Type: application/json" \
  -d '{"customerId":1,"recipientId":1,"amount":100}'
curl -X PATCH localhost:8000/transfers/1/cancel
curl "localhost:8000/customers/1/transfers?status=PENDING"
```
SQL queries are in `queries.sql`.

## Fee bugs fixed
Rate was 0.3 instead of 0.03, `fee == 2` was a comparison instead of an assignment, `round()` dropped the cents, and floats were used for money.

## Assumptions
- Amounts have at most 2 decimal places; fees round half-up to the cent.
- Query (b) counts transfers of all statuses.
- Invalid input, including unknown customer or a recipient that belongs to someone else, returns 400. Unknown transfers return 404.
- No authentication, since this is a first version.

## Not finished / next steps
- Database migrations (for example Alembic) instead of init scripts.
- Authentication and idempotency keys on POST /transfers.
- Pagination on the list endpoint.
- A simple web page for creating and viewing transfers.