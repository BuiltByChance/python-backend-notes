"""SQLite examples with independent in-memory databases."""

import sqlite3
from contextlib import closing


def bound_values() -> None:
    with closing(sqlite3.connect(":memory:", autocommit=False)) as db:
        db.row_factory = sqlite3.Row
        with db:
            db.execute("CREATE TABLE customer (id INTEGER PRIMARY KEY, name TEXT NOT NULL)")
            db.execute("INSERT INTO customer VALUES (?, ?)", (7, "O'Brien"))
        row = db.execute("SELECT id, name FROM customer WHERE name = ?", ("O'Brien",)).fetchone()
        assert row is not None and row["id"] == 7 and row["name"] == "O'Brien"
        print(f"binding: id={row['id']}, name={row['name']}")


def batch_transaction() -> None:
    with closing(sqlite3.connect(":memory:", autocommit=False)) as db:
        with db:
            db.execute("CREATE TABLE item (qty INTEGER NOT NULL CHECK (qty > 0))")
        try:
            with db:
                db.executemany("INSERT INTO item VALUES (?)", [(2,), (0,)])
        except sqlite3.IntegrityError as error:
            assert error.sqlite_errorcode == sqlite3.SQLITE_CONSTRAINT_CHECK
        else:
            raise AssertionError("the CHECK constraint should reject zero")
        count = db.execute("SELECT count(*) FROM item").fetchone()[0]
        assert count == 0
        with db:
            db.executemany("INSERT INTO item VALUES (?)", [(2,), (3,)])
        quantities = [row[0] for row in db.execute("SELECT qty FROM item ORDER BY qty")]
        assert quantities == [2, 3]
        print(f"transaction: after_rollback={count}, committed={quantities}")


def record_delivery(db: sqlite3.Connection, key: str, amount: int) -> str:
    with db:
        try:
            db.execute("INSERT INTO receipt VALUES (?, ?)", (key, amount))
        except sqlite3.IntegrityError as error:
            if error.sqlite_errorcode != sqlite3.SQLITE_CONSTRAINT_PRIMARYKEY:
                raise
            stored = db.execute("SELECT amount FROM receipt WHERE token = ?", (key,)).fetchone()
            if stored[0] != amount:
                raise ValueError("key reused with different amount") from error
            return "replay"
        return "created"


def idempotent_delivery() -> None:
    with closing(sqlite3.connect(":memory:", autocommit=False)) as db:
        with db:
            db.execute("CREATE TABLE receipt (token TEXT PRIMARY KEY NOT NULL, amount INTEGER NOT NULL)")
        first = record_delivery(db, "evt-9", 250)
        retry = record_delivery(db, "evt-9", 250)
        assert (first, retry) == ("created", "replay")
        try:
            record_delivery(db, "evt-9", 300)
        except ValueError as error:
            assert str(error) == "key reused with different amount"
        else:
            raise AssertionError("a conflicting payload should be rejected")
        rows = db.execute("SELECT token, amount FROM receipt").fetchall()
        assert rows == [("evt-9", 250)]
        print(f"delivery: {first}, {retry}, conflict, rows={len(rows)}")


if __name__ == "__main__":
    bound_values()
    batch_transaction()
    idempotent_delivery()
