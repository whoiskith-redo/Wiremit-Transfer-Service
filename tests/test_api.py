import pytest
from fastapi.testclient import TestClient

from app.db import get_conn
from app.main import app

client = TestClient(app)


@pytest.fixture
def ids():
    with get_conn() as conn:
        c1 = conn.execute(
            "INSERT INTO customers (full_name, email) VALUES ('Test One', 't1@test.local') RETURNING id"
        ).fetchone()["id"]
        c2 = conn.execute(
            "INSERT INTO customers (full_name, email) VALUES ('Test Two', 't2@test.local') RETURNING id"
        ).fetchone()["id"]
        r1 = conn.execute(
            "INSERT INTO recipients (customer_id, full_name, account_number) VALUES (%s, 'R One', 'A1') RETURNING id",
            (c1,),
        ).fetchone()["id"]
        r2 = conn.execute(
            "INSERT INTO recipients (customer_id, full_name, account_number) VALUES (%s, 'R Two', 'A2') RETURNING id",
            (c2,),
        ).fetchone()["id"]
    yield {"c1": c1, "c2": c2, "r1": r1, "r2": r2}
    with get_conn() as conn:
        conn.execute("DELETE FROM transfers WHERE customer_id IN (%s, %s)", (c1, c2))
        conn.execute("DELETE FROM recipients WHERE id IN (%s, %s)", (r1, r2))
        conn.execute("DELETE FROM customers WHERE id IN (%s, %s)", (c1, c2))


def make(ids, amount=100):
    return client.post(
        "/transfers",
        json={"customerId": ids["c1"], "recipientId": ids["r1"], "amount": amount},
    )


def test_health():
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json() == {"status": "ok"}


def test_create_transfer_ok(ids):
    r = make(ids, 100)
    assert r.status_code == 201
    body = r.json()
    assert body["status"] == "PENDING"
    assert body["amount"] == "100.00"
    assert body["fee"] == "3.00"
    assert body["total"] == "103.00"


def test_minimum_fee_applied(ids):
    body = make(ids, 50).json()
    assert body["fee"] == "2.00"
    assert body["total"] == "52.00"


@pytest.mark.parametrize("amount", [9.99, 1000.01, 0, -5, "abc"])
def test_invalid_amount_returns_400(ids, amount):
    r = make(ids, amount)
    assert r.status_code == 400
    assert "error" in r.json()


def test_missing_field_returns_400(ids):
    r = client.post("/transfers", json={"customerId": ids["c1"]})
    assert r.status_code == 400


def test_recipient_of_other_customer_rejected(ids):
    r = client.post(
        "/transfers",
        json={"customerId": ids["c1"], "recipientId": ids["r2"], "amount": 100},
    )
    assert r.status_code == 400


def test_unknown_customer_rejected(ids):
    r = client.post(
        "/transfers",
        json={"customerId": 999999, "recipientId": ids["r1"], "amount": 100},
    )
    assert r.status_code == 400


def test_get_transfer_and_404(ids):
    tid = make(ids).json()["id"]
    assert client.get(f"/transfers/{tid}").status_code == 200
    assert client.get("/transfers/999999").status_code == 404


def test_cancel_then_conflict(ids):
    tid = make(ids).json()["id"]
    r = client.patch(f"/transfers/{tid}/cancel")
    assert r.status_code == 200
    assert r.json()["status"] == "CANCELLED"
    assert client.patch(f"/transfers/{tid}/cancel").status_code == 409
    assert client.patch("/transfers/999999/cancel").status_code == 404


def test_list_newest_first_and_filter(ids):
    first = make(ids, 20).json()["id"]
    second = make(ids, 30).json()["id"]
    client.patch(f"/transfers/{first}/cancel")

    rows = client.get(f"/customers/{ids['c1']}/transfers").json()
    assert [r["id"] for r in rows] == [second, first]

    pending = client.get(f"/customers/{ids['c1']}/transfers?status=PENDING").json()
    assert [r["id"] for r in pending] == [second]

    assert client.get(f"/customers/{ids['c1']}/transfers?status=NOPE").status_code == 400
    assert client.get("/customers/999999/transfers").status_code == 404