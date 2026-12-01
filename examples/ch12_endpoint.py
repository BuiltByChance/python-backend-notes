"""通过 WSGI 在进程内执行订单查询，包括输入、数据库和响应。"""

from contextlib import closing
from http import HTTPStatus
import json
import re
import sqlite3
from unittest.mock import Mock
from urllib.parse import parse_qs
from wsgiref.types import WSGIApplication, WSGIEnvironment, StartResponse
from wsgiref.util import setup_testing_defaults
from wsgiref.validate import validator


def parse_order_id(query: str) -> str:
    fields = parse_qs(query, keep_blank_values=True, strict_parsing=True, max_num_fields=2)
    ids = fields.get("id", [])
    if fields.keys() != {"id"} or len(ids) != 1 or not re.fullmatch(r"[A-Z]-[0-9]{2}", ids[0]):
        raise ValueError("expected exactly one order id such as A-17")
    return ids[0]


def lookup_order(db: sqlite3.Connection, query: str) -> tuple[HTTPStatus, dict]:
    try:
        order_id = parse_order_id(query)
    except ValueError:
        return HTTPStatus.BAD_REQUEST, {"error": "invalid_id"}
    row = db.execute("SELECT item FROM orders WHERE id = ?", (order_id,)).fetchone()
    if row is None:
        return HTTPStatus.NOT_FOUND, {"error": "missing_order"}
    return HTTPStatus.OK, {"id": order_id, "item": row[0]}


def make_app(db: sqlite3.Connection) -> WSGIApplication:
    def application(environ: WSGIEnvironment, start_response: StartResponse) -> list[bytes]:
        method = environ["REQUEST_METHOD"]
        headers = [("Content-Type", "application/json")]
        if environ["PATH_INFO"] != "/order":
            status, payload = HTTPStatus.NOT_FOUND, {"error": "unknown_route"}
        elif method not in {"GET", "HEAD"}:
            status, payload = HTTPStatus.METHOD_NOT_ALLOWED, {"error": "method_not_allowed"}
            headers.append(("Allow", "GET, HEAD"))
        else:
            status, payload = lookup_order(db, environ.get("QUERY_STRING", ""))

        body = json.dumps(payload, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
        headers.append(("Content-Length", str(len(body))))
        start_response(f"{status.value} {status.phrase}", headers)
        return [] if method == "HEAD" else [body]

    return application


def request(app: WSGIApplication, query: str, *, method: str = "GET", path: str = "/order"):
    environ = {"REQUEST_METHOD": method, "SCRIPT_NAME": "", "PATH_INFO": path, "QUERY_STRING": query}
    setup_testing_defaults(environ)
    start_response = Mock()
    with closing(validator(app)(environ, start_response)) as parts:
        body = b"".join(parts)
    start_response.assert_called_once()
    status, headers = start_response.call_args.args[:2]
    return status, dict(headers), body


def main() -> None:
    with closing(sqlite3.connect(":memory:", autocommit=True)) as db:
        db.execute("CREATE TABLE orders (id TEXT PRIMARY KEY, item TEXT NOT NULL)")
        db.execute("INSERT INTO orders VALUES (?, ?)", ("A-17", "咖啡"))
        app = make_app(db)

        for query in ("", "id=", "id", "id=other", "id=A-17&id=A-99", "id=A-17&extra=1"):
            status, _, body = request(app, query)
            assert status == "400 Bad Request" and json.loads(body) == {"error": "invalid_id"}
        assert parse_order_id("id=A%2D17") == "A-17"
        print("invalid queries: 400")

        status, headers, body = request(app, "id=A-17")
        assert status == "200 OK" and json.loads(body) == {"id": "A-17", "item": "咖啡"}
        assert headers["Content-Type"] == "application/json"
        assert int(headers["Content-Length"]) == len(body) > len(body.decode("utf-8"))
        missing_status, _, missing_body = request(app, "id=A-99")
        assert missing_status == "404 Not Found" and json.loads(missing_body) == {"error": "missing_order"}
        print(f"order A-17: 200, {len(body)} bytes; order A-99: 404")

        head_status, head_headers, head_body = request(app, "id=A-17", method="HEAD")
        assert (head_status, head_headers, head_body) == (status, headers, b"")
        method_status, method_headers, _ = request(app, "id=A-17", method="POST")
        assert method_status == "405 Method Not Allowed" and method_headers["Allow"] == "GET, HEAD"
        route_status, _, route_body = request(app, "", path="/other")
        assert route_status == "404 Not Found" and json.loads(route_body) == {"error": "unknown_route"}
        print("HEAD: empty body; POST: 405; unknown route: 404")


if __name__ == "__main__":
    main()
