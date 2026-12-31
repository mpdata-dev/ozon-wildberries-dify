from collections.abc import Generator
from typing import Any

from dify_plugin import Tool
from dify_plugin.entities.tool import ToolInvokeMessage

from tools._answers import connect, messages, read_batch


class GetProductsTool(Tool):
    def _invoke(self, tool_parameters: dict[str, Any]) -> Generator[ToolInvokeMessage, None, None]:
        with connect(self, tool_parameters) as client:
            answer = read_batch("products", client.products(tool_parameters["product_ids"]))
        yield from messages(self, answer)
