from collections.abc import Generator
from typing import Any

from dify_plugin import Tool
from dify_plugin.entities.tool import ToolInvokeMessage
from mpdata import ApiError, Batch, Client, Row, Rows, Unknown


def connect(tool: Tool, parameters: dict[str, Any]) -> Client:
    key = tool.runtime.credentials["api_key"]
    return Client(parameters["marketplace"], api_key=key, timeout=30)


def whole_number(parameters: dict[str, Any], name: str) -> int | None:
    value = parameters.get(name)
    return None if value in (None, "") else int(value)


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
        error = str(stopped)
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
