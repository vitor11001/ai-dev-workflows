"""O servidor como processo real, pelo protocolo stdio."""

import asyncio
import os
import sys
from pathlib import Path

from mcp import Client, StdioServerParameters, stdio_client

TOOLS = {
    "plane_context": True, "search_issues": True, "get_issue": True,
    "create_issue": False, "update_issue": False, "add_comment": False,
}


async def _session(config: Path, tool: str) -> tuple[dict[str, bool], bool, str]:
    parameters = StdioServerParameters(
        command=sys.executable, args=["-m", "plane_mcp"], env={**os.environ, "PLANE_CONFIG": str(config)}
    )
    async with Client(stdio_client(parameters)) as client:
        tools = {item.name: bool(item.annotations.read_only_hint) for item in (await client.list_tools()).tools}
        result = await client.call_tool(tool, {})
    return tools, bool(result.is_error), result.content[0].text


def test_stdio_lists_and_calls_tools(config_file: Path) -> None:
    """O processo sobe, lista as ferramentas e responde."""
    tools, failed, text = asyncio.run(_session(config_file, "plane_context"))
    assert tools == TOOLS
    assert not failed and "PROJ" in text


def test_server_starts_without_config(tmp_path: Path) -> None:
    """Sem configuração, o servidor sobe e a chamada explica como configurar."""
    tools, failed, text = asyncio.run(_session(tmp_path / "nada.env", "plane_context"))
    assert tools == TOOLS
    assert failed and "PLANE_API_TOKEN_FILE=" in text
