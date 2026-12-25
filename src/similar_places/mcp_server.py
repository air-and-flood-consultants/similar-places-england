"""An MCP server, so an AI assistant can ask the same questions: similar-places-mcp"""

from __future__ import annotations

from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.exceptions import ToolError

from . import __version__, tool

server = MCPServer(
    "similar-places-england",
    version=__version__,
    instructions="Sets the claimant count of a neighbourhood in England beside a line made from places that were like it before a start year, and says how big a gap has to be before it is larger than what happens anyway. "
    "Always give the gap together with its limit, and pass on every line of 'read_this'. Never say or suggest that a scheme worked or failed: the gap does not show why the area moved. A gap under the limit does not show that nothing changed.",
)


def _ask(question, *args):
    """Pass the reason on, so the assistant can put it right instead of guessing."""
    try:
        return question(*args)
    except tool.CannotAnswer as e:
        raise ToolError(str(e)) from e


@server.tool()
def compare_with_similar_places(places: list[str], start_year: int) -> dict:
    """The claimant count of an area beside similar places, year by year from ``start_year`` (2015 to 2026), with the limit a gap has to pass. ``places``: small areas (E01...), neighbourhoods (E02... or "Birchwood West, Lincoln") or full postcodes, which together make one area."""
    return _ask(tool.compare, places, start_year)


@server.tool()
def how_big_must_a_change_be(places: list[str]) -> dict:
    """Before a scheme starts: how far the claimant count would have to move away from the comparison in its first three years before that says anything. ``places`` as above."""
    return _ask(tool.plan, places)


@server.tool()
def find_neighbourhoods(council: str) -> list[dict]:
    """The neighbourhoods of a council in England with their codes and small areas, or those with a word in their name."""
    return _ask(tool.find, council)


def main():
    server.run()


if __name__ == "__main__":
    main()
