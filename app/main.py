from pathlib import Path

from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from decimal import Decimal

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from app.db import get_conn
from app.fees import calculate_fee

app = FastAPI(title="Wiremit Transfers Service")

MIN_AMOUNT = Decimal("10")
MAX_AMOUNT = Decimal("1000")
VALID_STATUSES = {"PENDING", "PAID", "FAILED", "CANCELLED"}


class TransferIn(BaseModel):
    customerId: int
    recipientId: int
    amount: Decimal


def error(status: int, message: str) -> JSONResponse:
    return JSONResponse(status_code=status, content={"error": message})


def serialize(row: dict) -> dict:
    return {
        "id": row["id"],
        "customerId": row["customer_id"],
        "recipientId": row["recipient_id"],
        "amount": f"{row['amount']:.2f}",
        "fee": f"{row['fee']:.2f}",
        "total": f"{row['total']:.2f}",
        "status": row["status"],
        "createdAt": row["created_at"].isoformat(),
    }


@app.exception_handler(RequestValidationError)
async def validation_handler(request: Request, exc: RequestValidationError):
    problems = [
        f"{'.'.join(str(p) for p in e['loc'] if p != 'body')}: {e['msg']}"
        for e in exc.errors()
    ]
    return error(400, "Invalid input: " + "; ".join(problems))


@app.get("/health")
def health():
    try:
        with get_conn() as conn:
            conn.execute("SELECT 1")
    except Exception:
        return error(503, "Database unreachable")
    return {"status": "ok"}


@app.post("/transfers", status_code=201)
def create_transfer(body: TransferIn):
    amount = body.amount
    if not amount.is_finite():
        return error(400, "amount must be a valid number")
    if amount.as_tuple().exponent < -2:
        return error(400, "amount must have at most 2 decimal places")
    if amount < MIN_AMOUNT or amount > MAX_AMOUNT:
        return error(400, "amount must be between 10 and 1000 USD")

    fee = calculate_fee(amount)
    total = amount + fee

    with get_conn() as conn:
        customer = conn.execute(
            "SELECT id FROM customers WHERE id = %s", (body.customerId,)
        ).fetchone()
        if not customer:
            return error(400, f"customer {body.customerId} does not exist")

        recipient = conn.execute(
            "SELECT id FROM recipients WHERE id = %s AND customer_id = %s",
            (body.recipientId, body.customerId),
        ).fetchone()
        if not recipient:
            return error(
                400,
                f"recipient {body.recipientId} does not exist or "
                f"does not belong to customer {body.customerId}",
            )

        row = conn.execute(
            """INSERT INTO transfers
                 (customer_id, recipient_id, amount, fee, total, status)
               VALUES (%s, %s, %s, %s, %s, 'PENDING')
               RETURNING *""",
            (body.customerId, body.recipientId, amount, fee, total),
        ).fetchone()
    return serialize(row)


@app.get("/transfers/{transfer_id}")
def get_transfer(transfer_id: int):
    with get_conn() as conn:
        row = conn.execute(
            "SELECT * FROM transfers WHERE id = %s", (transfer_id,)
        ).fetchone()
    if not row:
        return error(404, f"transfer {transfer_id} not found")
    return serialize(row)


@app.patch("/transfers/{transfer_id}/cancel")
def cancel_transfer(transfer_id: int):
    with get_conn() as conn:
        # One atomic statement: only cancels if still PENDING (no race condition).
        row = conn.execute(
            """UPDATE transfers SET status = 'CANCELLED'
               WHERE id = %s AND status = 'PENDING'
               RETURNING *""",
            (transfer_id,),
        ).fetchone()
        if row:
            return serialize(row)
        existing = conn.execute(
            "SELECT status FROM transfers WHERE id = %s", (transfer_id,)
        ).fetchone()
    if not existing:
        return error(404, f"transfer {transfer_id} not found")
    return error(409, f"only PENDING transfers can be cancelled (current status: {existing['status']})")


@app.get("/customers/{customer_id}/transfers")
def list_customer_transfers(customer_id: int, status: str | None = None):
    if status is not None:
        status = status.upper()
        if status not in VALID_STATUSES:
            return error(400, f"status must be one of {sorted(VALID_STATUSES)}")

    with get_conn() as conn:
        if not conn.execute(
            "SELECT 1 FROM customers WHERE id = %s", (customer_id,)
        ).fetchone():
            return error(404, f"customer {customer_id} not found")

        sql = "SELECT * FROM transfers WHERE customer_id = %s"
        params: list = [customer_id]
        if status:
            sql += " AND status = %s"
            params.append(status)
        sql += " ORDER BY created_at DESC, id DESC"
        rows = conn.execute(sql, params).fetchall()
    return [serialize(r) for r in rows]
@app.get("/customers")
def list_customers():
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT id, full_name FROM customers ORDER BY full_name"
        ).fetchall()
    return [{"id": r["id"], "fullName": r["full_name"]} for r in rows]


@app.get("/customers/{customer_id}/recipients")
def list_recipients(customer_id: int):
    with get_conn() as conn:
        if not conn.execute(
            "SELECT 1 FROM customers WHERE id = %s", (customer_id,)
        ).fetchone():
            return error(404, f"customer {customer_id} not found")
        rows = conn.execute(
            "SELECT id, full_name, account_number FROM recipients "
            "WHERE customer_id = %s ORDER BY full_name",
            (customer_id,),
        ).fetchall()
    return [
        {"id": r["id"], "fullName": r["full_name"], "accountNumber": r["account_number"]}
        for r in rows
    ]


STATIC_DIR = Path(__file__).parent / "static"
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


@app.get("/", include_in_schema=False)
def home():
    return FileResponse(STATIC_DIR / "index.html")