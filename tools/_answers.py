import math
import re
from collections.abc import Generator, Iterator
from contextlib import contextmanager
from typing import Any

from dify_plugin import Tool
from dify_plugin.entities.tool import ToolInvokeMessage
from mpdata import ApiError, Batch, Client, Row, Rows, Search, Unknown, parse_link

MARKETPLACES = {"ozon": "Ozon", "wb": "Wildberries"}
BETWEEN_IDS = re.compile(r"[\s,，]+")
PRODUCT_ID = re.compile(r"[1-9][0-9]{0,18}")


def open_client(marketplace: str, credentials: dict[str, Any]) -> Client:
    key = credentials.get("api_key") or ""
    visible = "".join(one for one in key if one.isprintable() and not one.isspace())
    return Client(marketplace, api_key=visible, timeout=30)


def reason(error: ApiError) -> str:
    if not error.retry_after_seconds:
        return str(error)
    return f"{error} Wait {math.ceil(error.retry_after_seconds)} seconds and retry."


@contextmanager
def connect(tool: Tool, parameters: dict[str, Any]) -> Iterator[Client]:
    with open_client(parameters["marketplace"], tool.runtime.credentials) as client:
        try:
            yield client
        except ApiError as error:
            error.args = (reason(error),)
            raise


def whole_number(parameters: dict[str, Any], name: str) -> int | None:
    value = parameters.get(name)
    return None if value in (None, "") else int(value)


def id_of(product: str, marketplace: str) -> str:
    try:
        link = parse_link(product)
    except ValueError:
        return product
    if link.marketplace != marketplace:
        raise ValueError(
            f"This is a link to {MARKETPLACES[link.marketplace]}, "
            f"but the marketplace is {MARKETPLACES[marketplace]}: {product}"
        )
    return link.product_id


def product_id(parameters: dict[str, Any]) -> str:
    product = parameters["product_id"].strip()
    number = id_of(product, parameters["marketplace"])
    if not PRODUCT_ID.fullmatch(number):
        raise ValueError(f"Not a product ID or a link to a product: {product}")
    return number


def product_ids(parameters: dict[str, Any]) -> list[str]:
    products = filter(None, BETWEEN_IDS.split(parameters["product_ids"]))
    return [id_of(product, parameters["marketplace"]) for product in products]


def stop_at_an_empty_answer(found: Search) -> None:
    load = found._load

    def load_or_stop() -> None:
        before = found.returned_count
        load()
        if found.returned_count == before:
            found._done = True

    found._load = load_or_stop
    if not found.returned_count:
        found._done = True


def with_unknown(row: Row) -> dict[str, Any]:
    return row.to_dict() | ({"unknown": row.unknown} if row.unknown else {})


def read_list(name: str, found: Rows) -> dict[str, Any]:
    rows, error = [], None
    try:
        for row in found:
            rows.append(with_unknown(row))
    except ApiError as stopped:
        if not rows:
            raise
        error = reason(stopped)
    return {
        name: rows,
        "total": None if isinstance(found.total, Unknown) else found.total,
        "complete": found.complete,
        "incomplete_reason": found.incomplete_reason,
        "error": error,
        "credits_charged": found.credits_charged,
    }


def read_batch(name: str, found: Batch) -> dict[str, Any]:
    return {
        name: [with_unknown(row) for row in found],
        "errors": [{"id": one, "code": code} for one, code in found.errors.items()],
        "credits_charged": found.credits_charged,
    }


def messages(tool: Tool, answer: dict[str, Any]) -> Generator[ToolInvokeMessage, None, None]:
    yield tool.create_json_message(answer)
    for name, value in answer.items():
        yield tool.create_variable_message(name, value)
