from collections.abc import Generator
from typing import Any

from dify_plugin import Tool
from dify_plugin.entities.tool import ToolInvokeMessage

from tools._answers import connect, messages, read_list, whole_number


class SearchProductsTool(Tool):
    def _invoke(self, tool_parameters: dict[str, Any]) -> Generator[ToolInvokeMessage, None, None]:
        price_min = whole_number(tool_parameters, "price_min")
        price_max = whole_number(tool_parameters, "price_max")
        with connect(self, tool_parameters) as client:
            found = client.search(
                tool_parameters.get("query") or None,
                category_id=tool_parameters.get("category_id") or None,
                brand_ids=tool_parameters.get("brand_ids") or None,
                seller_ids=tool_parameters.get("seller_ids") or None,
                price_min=price_min,
                price_max=price_max,
                price_strict=price_min is not None or price_max is not None,
                sort=tool_parameters.get("sort") or None,
                limit=whole_number(tool_parameters, "limit") or 20,
            )
            answer = read_list("products", found)
            answer["corrected_query"] = found.corrected_query or None
        yield from messages(self, answer)
