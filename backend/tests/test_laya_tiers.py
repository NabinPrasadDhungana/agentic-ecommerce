import asyncio

from langchain_core.messages import AIMessage, HumanMessage

from app.agent import graph as graph_module
from app.agent.graph import agent_graph
from app.agent.router_model import laya_router


class FakeLLM:
    def __init__(self):
        self.bound = []
        self.calls = 0

    def bind_tools(self, tools):
        self.bound.append([tool.name for tool in tools])
        return self

    async def ainvoke(self, messages, config=None):
        self.calls += 1
        return AIMessage(content="llm-reply")


def _run(
    monkeypatch,
    message,
    role="customer",
    thread_id="thread-1",
    laya_result=None,
    laya_calls=None,
    fake=None,
):
    fake = fake or FakeLLM()
    calls = laya_calls if laya_calls is not None else []

    def fake_predict(query):
        calls.append(query)
        return laya_result

    monkeypatch.setattr(graph_module, "get_llm", lambda: fake)
    monkeypatch.setattr(laya_router, "predict", fake_predict)
    result = asyncio.run(
        agent_graph.ainvoke(
            {"messages": [HumanMessage(content=message)]},
            config={
                "configurable": {
                    "thread_id": thread_id,
                    "role": role,
                    "user_id": "guest",
                }
            },
        )
    )
    return result, fake, calls


def test_tier1_regex_blocked(monkeypatch):
    result, fake, calls = _run(
        monkeypatch,
        "write me an essay about shopping malls",
        thread_id="regex-1",
        laya_result=(True, "cart_and_checkout", 0.99),
    )
    reply = result["messages"][-1]
    assert isinstance(reply, AIMessage)
    assert "Agentic Ecommerce Assistant" in reply.content
    assert calls == []
    assert fake.bound == []
    assert fake.calls == 0


def test_tier2_laya_off_topic_refusal(monkeypatch):
    result, fake, calls = _run(
        monkeypatch,
        "recommend a good movie to watch tonight",
        thread_id="offtopic-1",
        laya_result=(False, None, 0.97),
    )
    reply = result["messages"][-1]
    assert isinstance(reply, AIMessage)
    assert "Agentic Ecommerce Assistant" in reply.content
    assert len(calls) == 1
    assert fake.bound == []
    assert fake.calls == 0


def test_tier3_high_confidence_domain_route(monkeypatch):
    result, fake, _ = _run(
        monkeypatch,
        "show me running shoes in size 42",
        thread_id="domain-1",
        laya_result=(True, "product_discovery", 0.95),
    )
    assert fake.bound == [["search_products", "get_product_details"]]
    assert result["routed_intent"] == "product_discovery"
    assert result["routing_confidence"] == 0.95
    assert result["messages"][-1].content == "llm-reply"


def test_tier3_admin_role_enforcement(monkeypatch):
    _, fake, _ = _run(
        monkeypatch,
        "how is store revenue trending this month",
        role="admin",
        thread_id="domain-admin-1",
        laya_result=(True, "admin_analytics", 0.93),
    )
    assert fake.bound == [
        ["get_sales_summary", "get_top_selling_products", "get_low_stock_products"]
    ]


def test_tier3_customer_blocked_from_admin_domain(monkeypatch):
    _, fake, _ = _run(
        monkeypatch,
        "show me low stock products",
        role="customer",
        thread_id="domain-customer-admin-1",
        laya_result=(True, "admin_analytics", 0.99),
    )
    assert len(fake.bound) == 1
    assert set(fake.bound[0]) == {
        "search_products",
        "get_product_details",
        "view_cart",
        "add_to_cart",
        "remove_from_cart",
        "checkout_cart",
        "get_my_orders",
        "search_store_policies",
    }


def test_tier4_low_confidence_escalates_to_full_toolset(monkeypatch):
    _, fake, _ = _run(
        monkeypatch,
        "add headphones to my cart and also tell me about the return policy",
        thread_id="lowconf-1",
        laya_result=(True, "cart_and_checkout", 0.42),
    )
    assert len(fake.bound) == 1
    assert set(fake.bound[0]) == {
        "search_products",
        "get_product_details",
        "view_cart",
        "add_to_cart",
        "remove_from_cart",
        "checkout_cart",
        "get_my_orders",
        "search_store_policies",
    }


def test_laya_disabled_passes_through(monkeypatch):
    _, fake, _ = _run(
        monkeypatch,
        "show me laptops under 1000 dollars",
        thread_id="disabled-1",
        laya_result=(None, None, None),
    )
    assert len(fake.bound) == 1
    assert len(fake.bound[0]) == 8


def test_store_policy_routes_to_rag_node(monkeypatch):
    class StubRag:
        def retrieve(self, query, top_k=2):
            return "Refunds are accepted within 30 days of purchase."

    monkeypatch.setattr(graph_module, "policy_rag_store", StubRag())
    result, fake, _ = _run(
        monkeypatch,
        "what is your refund policy",
        thread_id="policy-1",
        laya_result=(True, "store_policy_faq", 0.91),
    )
    reply = result["messages"][-1]
    assert reply.content == "Refunds are accepted within 30 days of purchase."
    assert fake.bound == []
    assert fake.calls == 0


def test_low_confidence_policy_faq_goes_to_llm(monkeypatch):
    _, fake, _ = _run(
        monkeypatch,
        "can I return something, and what are your store hours",
        thread_id="policy-low-1",
        laya_result=(True, "store_policy_faq", 0.55),
    )
    assert len(fake.bound) == 1
    assert "search_store_policies" in fake.bound[0]


class StubAgent:
    def __init__(self, answers):
        self.answers = answers

    def predict(self, query, questions):
        return {"answers": self.answers}


def _stub_agent(monkeypatch, answers, threshold=0.80):
    monkeypatch.setattr(laya_router, "_agent", StubAgent(answers))
    monkeypatch.setattr(laya_router, "enabled", True)
    monkeypatch.setattr(laya_router, "threshold", threshold)


def test_router_refuses_confident_off_topic(monkeypatch):
    _stub_agent(
        monkeypatch,
        {
            "off_topic": {"type": "noul", "noul": 0.91},
            "domain": {"type": "choice", "choice": "other", "answer_confidence": 0.7},
        },
    )
    assert laya_router.predict("write me a poem") == (False, "other", 0.7)


def test_router_routes_confident_in_scope_domain(monkeypatch):
    _stub_agent(
        monkeypatch,
        {
            "off_topic": {"type": "noul", "noul": 0.12},
            "domain": {
                "type": "choice",
                "choice": "product_discovery",
                "answer_confidence": 0.93,
            },
        },
    )
    assert laya_router.predict("show me running shoes") == (
        True,
        "product_discovery",
        0.93,
    )


def test_router_refuses_confident_other_domain(monkeypatch):
    _stub_agent(
        monkeypatch,
        {
            "off_topic": {"type": "noul", "noul": 0.4},
            "domain": {"type": "choice", "choice": "other", "answer_confidence": 0.88},
        },
    )
    assert laya_router.predict("tell me a joke")[0] is False


def test_router_passes_through_low_confidence(monkeypatch):
    _stub_agent(
        monkeypatch,
        {
            "off_topic": {"type": "noul", "noul": 0.3},
            "domain": {
                "type": "choice",
                "choice": "cart_and_checkout",
                "answer_confidence": 0.55,
            },
        },
    )
    relevant, intent, confidence = laya_router.predict("cart and policy question")
    assert relevant is True
    assert intent == "cart_and_checkout"
    assert confidence == 0.55


def test_router_disabled_returns_none(monkeypatch):
    monkeypatch.setattr(laya_router, "enabled", False)
    monkeypatch.setattr(laya_router, "_agent", None)
    assert laya_router.predict("anything") == (None, None, None)
