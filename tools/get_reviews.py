from collections.abc import Generator
from typing import Any

from dify_plugin import Tool
from dify_plugin.entities.tool import ToolInvokeMessage

from tools._answers import connect, messages, read_list, whole_number, with_unknown


class GetReviewsTool(Tool):
    def _invoke(self, tool_parameters: dict[str, Any]) -> Generator[ToolInvokeMessage, None, None]:
        with connect(self, tool_parameters) as client:
            found = client.reviews(
                tool_parameters["product_id"],
                sort=tool_parameters.get("sort") or None,
                max_rating=whole_number(tool_parameters, "max_rating"),
                with_text=bool(tool_parameters.get("with_text")),
                variant_only=bool(tool_parameters.get("variant_only")),
                include="seller_reply" if tool_parameters.get("seller_reply") else (),
                limit=whole_number(tool_parameters, "limit") or 15,
            )
            answer = read_list("reviews", found)
            answer["summary"] = with_unknown(found.summary)
        yield from messages(self, answer)
