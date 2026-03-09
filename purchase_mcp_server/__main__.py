"""Entry point for `python -m purchase_mcp_server`."""

from .server import mcp

mcp.run(transport="streamable-http")
