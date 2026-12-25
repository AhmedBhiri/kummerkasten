"""The manual search as MCP tools, so other AI programs can use it."""

from collections.abc import Callable

from mcp.server.fastmcp import FastMCP
from mcp.server.transport_security import TransportSecuritySettings
from psycopg_pool import ConnectionPool
from starlette.concurrency import run_in_threadpool

from .config import settings
from .search import Language, read_page, search


def build(get_pool: Callable[[], ConnectionPool]) -> FastMCP:
    server = FastMCP(
        "kummerkasten",
        instructions="Search the Nextcloud user manual in German or English. Link the url of what you use.",
        stateless_http=True,
        json_response=True,
        streamable_http_path="/",
        # Stops a web page in the user's browser from calling the tools through a made-up host name.
        transport_security=TransportSecuritySettings(
            allowed_hosts=settings.mcp_hosts, allowed_origins=[f"http://{h}" for h in settings.mcp_hosts]
        ),
    )

    @server.tool()
    async def search_manual(question: str, language: Language, limit: int = 5) -> list[dict]:
        """Find passages of the Nextcloud user manual that answer a question. Ask in full sentences."""
        limit = min(max(limit, 1), 10)
        found = await run_in_threadpool(search, get_pool(), question[:500], language, limit)
        return [p.model_dump(include={"page", "title", "heading", "text", "url"}) for p in found]

    @server.tool()
    async def read_manual_page(page: str, language: Language) -> str:
        """Read a whole page. "page" is the value from a search result, such as "files/sharing"."""
        passages = await run_in_threadpool(read_page, get_pool(), page, language)
        if not passages:
            raise ValueError(f"There is no page called {page!r}")
        return "\n\n".join(f"## {p.heading}\n{p.text}" for p in passages)

    return server
