from collections.abc import Generator
from typing import Any

from dify_plugin import Tool
from dify_plugin.entities.tool import ToolInvokeMessage

from tools._answers import connect, messages, product_id, read_list, whole_number


class GetQuestionsTool(Tool):
    def _invoke(self, tool_parameters: dict[str, Any]) -> Generator[ToolInvokeMessage, None, None]:
        with connect(self, tool_parameters) as client:
            found = client.questions(
                product_id(tool_parameters),
                limit=whole_number(tool_parameters, "limit") or 15,
            )
            answer = read_list("questions", found)
        yield from messages(self, answer)
