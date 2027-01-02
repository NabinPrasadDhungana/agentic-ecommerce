import os
from collections.abc import Mapping
from typing import Any

from langchain_core.tools import BaseTool
from mcp.server.mcpserver import Context, MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from mcp.server.transport_security import TransportSecuritySettings
from mcp.types import ToolAnnotations
from starlette.applications import Starlette

from app.agent import tools as agent_tools
from app.models.sqlalchemy import User
from app.services.user_service import is_admin_user, resolve_authenticated_user

_CUSTOMER_ROLE = "customer"
_ADMIN_ROLE = "admin"
_TRUTHY_VALUES = {"1", "true", "yes", "on"}

_READ_ONLY_ANNOTATIONS = ToolAnnotations(
    read_only_hint=True,
    destructive_hint=False,
    idempotent_hint=True,
    open_world_hint=False,
)
_WRITE_ANNOTATIONS = ToolAnnotations(
    read_only_hint=False,
    destructive_hint=False,
    idempotent_hint=False,
    open_world_hint=False,
)
_DESTRUCTIVE_ANNOTATIONS = ToolAnnotations(
    read_only_hint=False,
    destructive_hint=True,
    idempotent_hint=False,
    open_world_hint=False,
)
_POLICY_ANNOTATIONS = ToolAnnotations(
    read_only_hint=True,
    destructive_hint=False,
    idempotent_hint=True,
    open_world_hint=True,
)


def _checkout_enabled_from_env() -> bool:
    return os.getenv("MCP_ENABLE_CHECKOUT", "").strip().lower() in _TRUTHY_VALUES


def _authorization_header(headers: Mapping[str, str] | None) -> str | None:
    if not headers:
        return None
    for key, value in headers.items():
        if key.lower() == "authorization":
            return value
    return None


def _authenticate_request(ctx: Context) -> tuple[User, str]:
    authorization = _authorization_header(ctx.headers)
    user = resolve_authenticated_user(authorization)
    if user is None:
        raise ToolError(
            "Authentication required: provide a valid "
            "'Authorization: Bearer <token>' header."
        )
    role = _ADMIN_ROLE if is_admin_user(user) else _CUSTOMER_ROLE
    return user, role


def _authorize_role(role: str, allowed_roles: set[str]) -> None:
    if role in allowed_roles:
        return
    if allowed_roles == {_ADMIN_ROLE}:
        raise ToolError("Admin privileges are required to use this tool.")
    raise ToolError("This tool is only available to customer accounts.")


async def _execute_tool(
    ctx: Context,
    tool: BaseTool,
    arguments: dict[str, Any],
    allowed_roles: set[str],
) -> str:
    user, role = _authenticate_request(ctx)
    _authorize_role(role, allowed_roles)
    config = {
        "configurable": {
            "user_id": str(user.uuid),
            "role": role,
        }
    }
    result = await tool.ainvoke(arguments, config=config)
    return str(result)


async def mcp_search_products(
    ctx: Context,
    query: str = "",
    category: str = "",
    max_price: float | None = None,
    color: str = "",
) -> str:
    return await _execute_tool(
        ctx,
        agent_tools.search_products,
        {
            "query": query,
            "category": category,
            "max_price": max_price,
            "color": color,
        },
        {_CUSTOMER_ROLE, _ADMIN_ROLE},
    )


async def mcp_get_product_details(ctx: Context, product_id: int) -> str:
    return await _execute_tool(
        ctx,
        agent_tools.get_product_details,
        {"product_id": product_id},
        {_CUSTOMER_ROLE, _ADMIN_ROLE},
    )


async def mcp_view_cart(ctx: Context) -> str:
    return await _execute_tool(
        ctx,
        agent_tools.view_cart,
        {},
        {_CUSTOMER_ROLE},
    )


async def mcp_add_to_cart(
    ctx: Context, product_id: int, size: str, quantity: int = 1
) -> str:
    return await _execute_tool(
        ctx,
        agent_tools.add_to_cart,
        {
            "product_id": product_id,
            "size": size,
            "quantity": quantity,
        },
        {_CUSTOMER_ROLE},
    )


async def mcp_remove_from_cart(ctx: Context, product_id: int, size: str = "") -> str:
    return await _execute_tool(
        ctx,
        agent_tools.remove_from_cart,
        {"product_id": product_id, "size": size},
        {_CUSTOMER_ROLE},
    )


async def mcp_checkout_cart(ctx: Context) -> str:
    return await _execute_tool(
        ctx,
        agent_tools.checkout_cart,
        {},
        {_CUSTOMER_ROLE},
    )


async def mcp_get_my_orders(ctx: Context) -> str:
    return await _execute_tool(
        ctx,
        agent_tools.get_my_orders,
        {},
        {_CUSTOMER_ROLE},
    )


async def mcp_search_store_policies(ctx: Context, question: str) -> str:
    return await _execute_tool(
        ctx,
        agent_tools.search_store_policies,
        {"question": question},
        {_CUSTOMER_ROLE},
    )


async def mcp_get_sales_summary(ctx: Context) -> str:
    return await _execute_tool(
        ctx,
        agent_tools.get_sales_summary,
        {},
        {_ADMIN_ROLE},
    )


async def mcp_get_top_selling_products(ctx: Context, limit: int = 5) -> str:
    return await _execute_tool(
        ctx,
        agent_tools.get_top_selling_products,
        {"limit": limit},
        {_ADMIN_ROLE},
    )


async def mcp_get_low_stock_products(ctx: Context, threshold: int = 5) -> str:
    return await _execute_tool(
        ctx,
        agent_tools.get_low_stock_products,
        {"threshold": threshold},
        {_ADMIN_ROLE},
    )


def _register_tool(
    server: MCPServer,
    fn: Any,
    source_tool: BaseTool,
    name: str,
    annotations: ToolAnnotations,
) -> None:
    server.add_tool(
        fn,
        name=name,
        description=source_tool.description or "",
        annotations=annotations,
    )


def create_mcp_server(*, enable_checkout: bool | None = None) -> MCPServer:
    server = MCPServer(
        name="agentic-ecommerce",
        title="Agentic E-commerce MCP Server",
        description=(
            "Authenticated MCP access to the Agentic E-commerce catalog, cart, "
            "orders, store policies, and admin analytics."
        ),
        instructions=(
            "Authenticate every request with an Authorization: Bearer <JWT> "
            "header. Customer accounts can browse products, manage their cart, "
            "check out when enabled, and view orders. Admin accounts can access "
            "store analytics and low-stock inventory tools."
        ),
        version="1.0.0",
    )

    _register_tool(
        server,
        mcp_search_products,
        agent_tools.search_products,
        "search_products",
        _READ_ONLY_ANNOTATIONS,
    )
    _register_tool(
        server,
        mcp_get_product_details,
        agent_tools.get_product_details,
        "get_product_details",
        _READ_ONLY_ANNOTATIONS,
    )
    _register_tool(
        server,
        mcp_view_cart,
        agent_tools.view_cart,
        "view_cart",
        _READ_ONLY_ANNOTATIONS,
    )
    _register_tool(
        server,
        mcp_add_to_cart,
        agent_tools.add_to_cart,
        "add_to_cart",
        _WRITE_ANNOTATIONS,
    )
    _register_tool(
        server,
        mcp_remove_from_cart,
        agent_tools.remove_from_cart,
        "remove_from_cart",
        _DESTRUCTIVE_ANNOTATIONS,
    )
    _register_tool(
        server,
        mcp_get_my_orders,
        agent_tools.get_my_orders,
        "get_my_orders",
        _READ_ONLY_ANNOTATIONS,
    )
    _register_tool(
        server,
        mcp_search_store_policies,
        agent_tools.search_store_policies,
        "search_store_policies",
        _POLICY_ANNOTATIONS,
    )
    _register_tool(
        server,
        mcp_get_sales_summary,
        agent_tools.get_sales_summary,
        "get_sales_summary",
        _READ_ONLY_ANNOTATIONS,
    )
    _register_tool(
        server,
        mcp_get_top_selling_products,
        agent_tools.get_top_selling_products,
        "get_top_selling_products",
        _READ_ONLY_ANNOTATIONS,
    )
    _register_tool(
        server,
        mcp_get_low_stock_products,
        agent_tools.get_low_stock_products,
        "get_low_stock_products",
        _READ_ONLY_ANNOTATIONS,
    )

    checkout_enabled = (
        _checkout_enabled_from_env() if enable_checkout is None else enable_checkout
    )
    if checkout_enabled:
        _register_tool(
            server,
            mcp_checkout_cart,
            agent_tools.checkout_cart,
            "checkout_cart",
            _DESTRUCTIVE_ANNOTATIONS,
        )

    return server


def _env_list(name: str) -> list[str]:
    return [item.strip() for item in os.getenv(name, "").split(",") if item.strip()]


def create_mcp_http_app(server: MCPServer) -> Starlette:
    allowed_hosts = _env_list("MCP_ALLOWED_HOSTS")
    allowed_origins = _env_list("MCP_ALLOWED_ORIGINS")
    if allowed_hosts:
        transport_security = TransportSecuritySettings(
            enable_dns_rebinding_protection=True,
            allowed_hosts=allowed_hosts,
            allowed_origins=allowed_origins,
            validate_origin=bool(allowed_origins),
        )
    else:
        transport_security = TransportSecuritySettings(
            enable_dns_rebinding_protection=False
        )
    return server.streamable_http_app(
        streamable_http_path="/mcp",
        transport_security=transport_security,
    )


mcp_server = create_mcp_server()
mcp_http_app = create_mcp_http_app(mcp_server)
