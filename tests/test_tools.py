import pytest
from conftest import RECORDINGS
from dify_plugin.errors.tool import ToolProviderCredentialValidationError
from mpdata import ApiError, AuthenticationError, NotFoundError, UnavailableError

CALLS = {
    "search_products": {"marketplace": "ozon", "query": "наушники", "limit": 7},
    "get_prices": {"marketplace": "ozon", "product_ids": "6216642010"},
    "get_products": {"marketplace": "wb", "product_ids": "152540730"},
    "get_reviews": {"marketplace": "wb", "product_id": "152540730"},
    "get_questions": {"marketplace": "wb", "product_id": "152540730"},
    "get_sellers": {"marketplace": "wb", "seller_ids": "1418867"},
}
NO_CREDITS = {
    "status": 402,
    "code": "insufficient_credits",
    "detail": "The account has not enough credits.",
    "credits_required": 1,
}
NOT_FOUND = {"status": 404, "code": "not_found", "detail": "Ozon has no product with this id."}
LIMIT = {
    "status": 429,
    "code": "rate_limited",
    "detail": "A rate limit is reached.",
    "retry_after_seconds": 60,
}


def body(name):
    return RECORDINGS[name]["body"]


@pytest.mark.parametrize(
    ("recording", "tool", "rows", "path", "extra"),
    [
        ("search", "search_products", "products", "/v1/ozon/products", {}),
        ("wb_search", "search_products", "products", "/v1/wb/products", {}),
        ("reviews", "get_reviews", "reviews", "/v1/ozon/products/643726547/reviews", {}),
        (
            "reviews_comments",
            "get_reviews",
            "reviews",
            "/v1/ozon/products/643726547/reviews",
            {"seller_reply": True},
        ),
        ("wb_reviews", "get_reviews", "reviews", "/v1/wb/products/152540730/reviews", {}),
        ("questions", "get_questions", "questions", "/v1/ozon/products/643726547/questions", {}),
        ("wb_questions", "get_questions", "questions", "/v1/wb/products/152540730/questions", {}),
    ],
)
def test_a_list_gives_the_recorded_rows(api, invoke, recording, tool, rows, path, extra):
    recorded = body(recording)
    api.gives(recorded)
    parameters = {name: one for name, one in RECORDINGS[recording]["params"].items()}
    include = parameters.pop("include", None)
    answer = invoke(tool, **parameters | extra)
    assert [row["id"] for row in answer[rows]] == [row["id"] for row in recorded[rows]]
    assert (answer["complete"], answer["incomplete_reason"]) == (False, "not_loaded")
    assert answer["credits_charged"] == recorded["meta"]["credits_charged"]
    assert answer["total"] == recorded.get("total")
    sent = {
        name: one for name, one in parameters.items() if name not in ("marketplace", "product_id")
    }
    assert api.asked == [(path, sent | ({"include": "seller_reply"} if include else {}))]


@pytest.mark.parametrize(
    ("recording", "tool", "rows", "ids", "errors"),
    [
        (
            "prices",
            "get_prices",
            "products",
            "product_ids",
            {"1": "not_found", "abc": "invalid_request"},
        ),
        ("wb_prices", "get_prices", "products", "product_ids", {"50000000": "not_found"}),
        ("product", "get_products", "products", "product_ids", {}),
        ("wb_product", "get_products", "products", "product_ids", {}),
        ("seller", "get_sellers", "sellers", "seller_ids", {}),
        ("wb_seller", "get_sellers", "sellers", "seller_ids", {}),
    ],
)
def test_ids_give_the_recorded_rows_and_why_the_rest_has_none(
    api, invoke, recording, tool, rows, ids, errors
):
    params, recorded = RECORDINGS[recording]["params"], body(recording)
    api.gives(recorded)
    asked = params[ids] if isinstance(params[ids], str) else ", ".join(params[ids])
    answer = invoke(tool, marketplace=params["marketplace"], **{ids: asked})
    assert [row["id"] for row in answer[rows]] == [row["id"] for row in recorded[rows]]
    assert {row["id"]: row["code"] for row in answer["errors"]} == errors
    assert answer["credits_charged"] == recorded["meta"]["credits_charged"]


def test_a_price_that_was_not_read_is_named(api, invoke):
    api.gives(body("search"))
    [first, *_] = invoke("search_products", marketplace="ozon", query="наушники", limit=7)[
        "products"
    ]
    assert "price" not in first
    assert first["unknown"]["price"] == "not_loaded"


def test_a_price_range_gives_only_products_inside(api, invoke):
    api.gives(body("search"))
    invoke(
        "search_products",
        marketplace="ozon",
        query="наушники",
        category_id="",
        price_max=5000.0,
        sort="price_asc",
        limit=7,
    )
    [(_, sent)] = api.asked
    assert sent == {
        "query": "наушники",
        "price_max": "5000",
        "price_strict": "true",
        "sort": "price_asc",
        "limit": "7",
    }


def nothing_in_range():
    return body("search") | {"products": [], "returned_count": 0}


def test_a_price_range_without_products_costs_one_request(api, invoke):
    api.gives(nothing_in_range(), body("search"))
    answer = invoke("search_products", marketplace="ozon", query="наушники", price_max=1)
    assert len(api.asked) == 1
    assert (answer["products"], answer["complete"], answer["error"]) == ([], False, None)
    assert answer["incomplete_reason"] == "not_loaded"


def test_a_price_range_stops_at_the_first_answer_without_products(api, invoke):
    more = body("wb_search") | {"next_cursor": "wb.more"}
    api.gives(body("search"), more, nothing_in_range(), body("search"))
    answer = invoke("search_products", marketplace="ozon", query="наушники", price_min=1, limit=99)
    assert len(api.asked) == 3
    assert (len(answer["products"]), answer["complete"]) == (15, False)


def test_a_search_without_a_limit_does_not_spend_the_whole_balance(api, invoke):
    api.gives(body("search") | {"next_cursor": None})
    invoke("search_products", marketplace="ozon", query="наушники")
    assert api.asked[0][1]["limit"] == "20"


def test_rows_that_were_paid_for_are_kept_when_the_list_breaks(api, invoke):
    api.gives(body("search"), NO_CREDITS)
    answer = invoke("search_products", marketplace="ozon", query="наушники", limit=8)
    assert len(answer["products"]) == 7
    assert answer["complete"] is False
    assert answer["error"] == "The account has not enough credits."


@pytest.mark.parametrize("tool", CALLS)
@pytest.mark.parametrize(("problem", "error"), [(NO_CREDITS, ApiError), (LIMIT, UnavailableError)])
def test_a_refusal_fails_the_node_with_its_reason(api, invoke, tool, problem, error):
    api.gives(problem)
    with pytest.raises(error, match=problem["detail"]):
        invoke(tool, **CALLS[tool])


@pytest.mark.parametrize("tool", CALLS)
def test_a_wrong_key_fails_the_node(api, invoke, tool):
    with pytest.raises(AuthenticationError, match="The API key is not valid."):
        invoke(tool, key="bad-key", **CALLS[tool])


def test_newest_reviews_of_ozon_are_refused_before_they_cost(api, invoke):
    with pytest.raises(ValueError, match="Ozon has no order `newest`"):
        invoke("get_reviews", marketplace="ozon", product_id="643726547", sort="newest")
    assert api.asked == []


def test_newest_reviews_of_wildberries_are_given(api, invoke):
    api.gives(body("wb_reviews"))
    invoke("get_reviews", marketplace="wb", product_id="152540730", sort="newest", limit=3)
    assert api.asked[0][1]["sort"] == "newest"


WB_LINK = "https://www.wildberries.ru/catalog/152540730/detail.aspx?size=1"
OZON_LINK = "ozon.ru/product/futbolka-happyfox-6216642010/"


@pytest.mark.parametrize(
    ("tool", "recording"), [("get_reviews", "wb_reviews"), ("get_questions", "wb_questions")]
)
def test_a_link_is_taken_for_its_product(api, invoke, tool, recording):
    api.gives(body(recording))
    invoke(tool, marketplace="wb", product_id=f" {WB_LINK} ", limit=3)
    assert "/products/152540730/" in api.asked[0][0]


def test_links_and_ids_can_be_mixed(api, invoke):
    api.gives(body("prices"))
    invoke("get_prices", marketplace="ozon", product_ids=f"{OZON_LINK},5745760413，1\n")
    assert api.asked == [("/v1/ozon/prices", {"product_ids": "6216642010,5745760413,1"})]


def test_a_link_of_a_product_page_is_taken_for_its_product(api, invoke):
    api.gives(body("product"))
    invoke("get_products", marketplace="ozon", product_ids=OZON_LINK)
    assert api.asked[0][0] == "/v1/ozon/products/6216642010"


@pytest.mark.parametrize(
    ("tool", "name"),
    [
        ("get_reviews", "product_id"),
        ("get_questions", "product_id"),
        ("get_prices", "product_ids"),
        ("get_products", "product_ids"),
    ],
)
def test_a_link_to_the_other_marketplace_is_refused(api, invoke, tool, name):
    with pytest.raises(ValueError, match="link to Wildberries, but the marketplace is Ozon"):
        invoke(tool, marketplace="ozon", **{name: WB_LINK})
    assert api.asked == []


@pytest.mark.parametrize("product", ["https://ozon.ru/t/abc", "headphones", ""])
def test_what_is_not_a_product_is_refused_in_plain_words(api, invoke, product):
    with pytest.raises(ValueError, match="Not a product ID or a link to a product"):
        invoke("get_reviews", marketplace="ozon", product_id=product)
    assert api.asked == []


def test_a_long_limit_says_how_long_to_wait(api, invoke):
    api.gives(LIMIT | {"retry_after_seconds": 36})
    with pytest.raises(UnavailableError, match="reached. Wait 36 seconds and retry.$"):
        invoke("get_sellers", **CALLS["get_sellers"])
    assert len(api.asked) == 1


def test_a_long_limit_after_some_rows_says_how_long_to_wait(api, invoke):
    api.gives(body("search"), LIMIT)
    answer = invoke("search_products", marketplace="ozon", query="наушники", limit=8)
    assert answer["error"] == "A rate limit is reached. Wait 60 seconds and retry."


@pytest.mark.parametrize("tool", ["get_reviews", "get_questions"])
def test_no_such_product_fails_the_node(api, invoke, tool):
    api.gives(NOT_FOUND)
    with pytest.raises(NotFoundError, match="Ozon has no product with this id."):
        invoke(tool, marketplace="ozon", product_id="1")


@pytest.mark.parametrize(
    ("tool", "rows", "ids"),
    [("get_products", "products", "product_ids"), ("get_sellers", "sellers", "seller_ids")],
)
def test_one_id_without_an_answer_is_named(api, invoke, tool, rows, ids):
    api.gives(NOT_FOUND)
    answer = invoke(tool, marketplace="ozon", **{ids: "1"})
    assert answer[rows] == []
    assert answer["errors"] == [{"id": "1", "code": "not_found"}]


def test_a_short_limit_is_waited_out(api, invoke):
    api.gives(LIMIT | {"retry_after_seconds": 0}, body("wb_seller"))
    assert invoke("get_sellers", **CALLS["get_sellers"])["sellers"][0]["name"] == "JOYCITY"


def test_a_good_key_is_saved(api, save_key):
    api.gives(body("wb_categories"))
    save_key({"api_key": "good-key"})


DIRTY_KEY = " good\x00-\u200bk ey\r\n"


def test_invisible_characters_of_a_key_are_dropped(api, save_key, invoke):
    api.gives(body("wb_categories"), body("wb_seller"))
    save_key({"api_key": DIRTY_KEY})
    invoke("get_sellers", key=DIRTY_KEY, **CALLS["get_sellers"])
    assert len(api.asked) == 2


def test_the_error_of_a_wrong_key_does_not_show_it(api, save_key):
    with pytest.raises(ToolProviderCredentialValidationError) as refused:
        save_key({"api_key": "SECRET\x00key"})
    assert "SECRET" not in str(refused.value)


@pytest.mark.parametrize("key", ["bad-key", "", "ключ"])
def test_a_wrong_key_is_not_saved(api, save_key, key):
    with pytest.raises(ToolProviderCredentialValidationError):
        save_key({"api_key": key})
