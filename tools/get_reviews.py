from collections.abc import Generator
from typing import Any

from dify_plugin import Tool
from dify_plugin.entities.tool import ToolInvokeMessage

from tools._answers import connect, messages, product_id, read_list, whole_number, with_unknown


class GetReviewsTool(Tool):
    def _invoke(self, tool_parameters: dict[str, Any]) -> Generator[ToolInvokeMessage, None, None]:
        sort = tool_parameters.get("sort") or None
        if sort == "newest" and tool_parameters["marketplace"] == "ozon":
            raise ValueError(
                "Ozon has no order `newest`. Leave out `sort`: new and helpful reviews come first."
            )
        with connect(self, tool_parameters) as client:
            found = client.reviews(
                product_id(tool_parameters),
                sort=sort,
                max_rating=whole_number(tool_parameters, "max_rating"),
                with_text=bool(tool_parameters.get("with_text")),
                variant_only=bool(tool_parameters.get("variant_only")),
                include="seller_reply" if tool_parameters.get("seller_reply") else (),
                limit=whole_number(tool_parameters, "limit") or 15,
            )
            answer = read_list("reviews", found)
            answer["summary"] = with_unknown(found.summary)
        yield from messages(self, answer)
