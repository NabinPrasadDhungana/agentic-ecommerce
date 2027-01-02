import asyncio
import uuid
from types import SimpleNamespace
from typing import Any, cast

import pytest
from mcp.server.mcpserver import Context, MCPServer
from mcp.server.mcpserver.exceptions import ToolError

from app import mcp_server as mcp_module
from app.mcp_server import create_mcp_server
from app.services.user_service import resolve_authenticated_user


class FakeTool:
    description = "Fake test tool"

    def __init__(self, result: str = "ok"):
        self.result = result
        self.calls: list[tuple[dict[str, Any], dict[str, Any]]] = []

    async def ainvoke(
        self, arguments: dict[str, Any], config: dict[str, Any] | None = None
    ) -> str:
        self.calls.append((arguments, config or {}))
        return self.result


def _context(server: MCPServer, headers: dict[str, str] | None = None) -> Context:
    request = SimpleNamespace(headers=headers or {})
    request_context = SimpleNamespace(request=request)
    return Context(request_context=cast(Any, request_context), mcp_server=server)


def _fake_user(email: str) -> SimpleNamespace:
    return SimpleNamespace(uuid=uuid.uuid4(), email=email)


def _tool_names(server: MCPServer) -> set[str]:
    return {tool.name for tool in asyncio.run(server.list_tools())}


def test_mcp_tools_exclude_checkout_by_default():
    server = create_mcp_server(enable_checkout=False)

    names = _tool_names(server)

    assert names == {
        "search_products",
        "get_product_details",
        "view_cart",
        "add_to_cart",
        "remove_from_cart",
        "get_my_orders",
        "search_store_policies",
        "get_sales_summary",
        "get_top_selling_products",
        "get_low_stock_products",
    }


def test_mcp_checkout_can_be_enabled(monkeypatch):
    monkeypatch.setenv("MCP_ENABLE_CHECKOUT", "true")

    server = create_mcp_server()

    assert "checkout_cart" in _tool_names(server)


def test_mcp_checkout_disabled_for_non_truthy_env(monkeypatch):
    monkeypatch.setenv("MCP_ENABLE_CHECKOUT", "false")

    server = create_mcp_server()

    assert "checkout_cart" not in _tool_names(server)


def test_mcp_tool_schemas_do_not_expose_identity():
    server = create_mcp_server(enable_checkout=True)

    tools = asyncio.run(server.list_tools())

    for tool in tools:
        properties = (tool.input_schema or {}).get("properties", {})
        assert "user_id" not in properties
        assert "email" not in properties


def test_mcp_tool_requires_authentication(monkeypatch):
    server = create_mcp_server(enable_checkout=False)
    monkeypatch.setattr(mcp_module, "resolve_authenticated_user", lambda _: None)

    with pytest.raises(ToolError, match="Authentication required"):
        asyncio.run(
            server.call_tool(
                "search_products",
                {},
                _context(server, {"Authorization": "Bearer invalid"}),
            )
        )


def test_mcp_customer_tool_uses_jwt_identity(monkeypatch):
    fake_user = _fake_user("customer@example.com")
    fake_view_cart = FakeTool("Cart is empty.")
    monkeypatch.setattr(
        mcp_module,
        "resolve_authenticated_user",
        lambda auth: fake_user if auth == "Bearer valid-token" else None,
    )
    monkeypatch.setattr(mcp_module, "is_admin_user", lambda _: False)
    monkeypatch.setattr(mcp_module.agent_tools, "view_cart", fake_view_cart)
    server = create_mcp_server(enable_checkout=False)

    result = asyncio.run(
        server.call_tool(
            "view_cart",
            {},
            _context(server, {"Authorization": "Bearer valid-token"}),
        )
    )

    assert result.content[0].text == "Cart is empty."
    assert len(fake_view_cart.calls) == 1
    arguments, config = fake_view_cart.calls[0]
    assert arguments == {}
    assert config["configurable"]["user_id"] == str(fake_user.uuid)
    assert config["configurable"]["role"] == "customer"


def test_mcp_admin_tool_uses_jwt_identity(monkeypatch):
    fake_user = _fake_user("admin@example.com")
    fake_sales = FakeTool("Revenue: $100.00")
    monkeypatch.setattr(
        mcp_module,
        "resolve_authenticated_user",
        lambda auth: fake_user if auth == "Bearer admin-token" else None,
    )
    monkeypatch.setattr(mcp_module, "is_admin_user", lambda _: True)
    monkeypatch.setattr(mcp_module.agent_tools, "get_sales_summary", fake_sales)
    server = create_mcp_server(enable_checkout=False)

    result = asyncio.run(
        server.call_tool(
            "get_sales_summary",
            {},
            _context(server, {"authorization": "Bearer admin-token"}),
        )
    )

    assert result.content[0].text == "Revenue: $100.00"
    _, config = fake_sales.calls[0]
    assert config["configurable"]["user_id"] == str(fake_user.uuid)
    assert config["configurable"]["role"] == "admin"


def test_mcp_customer_cannot_call_admin_tool(monkeypatch):
    fake_user = _fake_user("customer@example.com")
    fake_sales = FakeTool("should not run")
    monkeypatch.setattr(mcp_module, "resolve_authenticated_user", lambda _: fake_user)
    monkeypatch.setattr(mcp_module, "is_admin_user", lambda _: False)
    monkeypatch.setattr(mcp_module.agent_tools, "get_sales_summary", fake_sales)
    server = create_mcp_server(enable_checkout=False)

    with pytest.raises(ToolError, match="Admin privileges"):
        asyncio.run(
            server.call_tool(
                "get_sales_summary",
                {},
                _context(server, {"Authorization": "Bearer customer-token"}),
            )
        )
    assert fake_sales.calls == []


def test_mcp_admin_cannot_call_customer_tool(monkeypatch):
    fake_user = _fake_user("admin@example.com")
    fake_add_to_cart = FakeTool("should not run")
    monkeypatch.setattr(mcp_module, "resolve_authenticated_user", lambda _: fake_user)
    monkeypatch.setattr(mcp_module, "is_admin_user", lambda _: True)
    monkeypatch.setattr(mcp_module.agent_tools, "add_to_cart", fake_add_to_cart)
    server = create_mcp_server(enable_checkout=False)

    with pytest.raises(ToolError, match="customer accounts"):
        asyncio.run(
            server.call_tool(
                "add_to_cart",
                {"product_id": 1, "size": "M"},
                _context(server, {"Authorization": "Bearer admin-token"}),
            )
        )
    assert fake_add_to_cart.calls == []


def test_mcp_checkout_disabled_returns_unknown_tool():
    server = create_mcp_server(enable_checkout=False)

    with pytest.raises(ToolError, match="Unknown tool"):
        asyncio.run(
            server.call_tool(
                "checkout_cart",
                {},
                _context(server, {"Authorization": "Bearer token"}),
            )
        )


def test_mcp_checkout_enabled_uses_jwt_identity(monkeypatch):
    fake_user = _fake_user("customer@example.com")
    fake_checkout = FakeTool("Order #1 placed.")
    monkeypatch.setattr(mcp_module, "resolve_authenticated_user", lambda _: fake_user)
    monkeypatch.setattr(mcp_module, "is_admin_user", lambda _: False)
    monkeypatch.setattr(mcp_module.agent_tools, "checkout_cart", fake_checkout)
    server = create_mcp_server(enable_checkout=True)

    result = asyncio.run(
        server.call_tool(
            "checkout_cart",
            {},
            _context(server, {"Authorization": "Bearer customer-token"}),
        )
    )

    assert result.content[0].text == "Order #1 placed."
    _, config = fake_checkout.calls[0]
    assert config["configurable"]["user_id"] == str(fake_user.uuid)


def test_resolve_authenticated_user_rejects_missing_or_invalid_token():
    assert resolve_authenticated_user(None) is None
    assert resolve_authenticated_user("Basic abc") is None
    assert resolve_authenticated_user("Bearer not-a-jwt") is None
