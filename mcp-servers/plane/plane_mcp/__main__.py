"""Inicia o servidor por stdio: `python -m plane_mcp`."""

from plane_mcp.server import build_server

if __name__ == "__main__":
    build_server().run("stdio")
