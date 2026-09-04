import contextlib
from enum import IntEnum
from os import getenv

from mcp.server.fastmcp.server import FastMCP
from starlette.applications import Starlette
from starlette.authentication import (
    AuthCredentials,
    AuthenticationBackend,
    AuthenticationError,
    SimpleUser,
)
from starlette.middleware import Middleware
from starlette.middleware.authentication import AuthenticationMiddleware
from starlette.routing import Mount


class AuthError(IntEnum):
    NOT_SETUP = 0
    NO_AUTHORIZATION_HEADER = 1
    INVALID_AUTHORIZATION_HEADER = 2
    INVALID_TOKEN = 3


class BasicAuthBackend(AuthenticationBackend):
    async def authenticate(self, conn):
        configured_token = getenv("MCP_AUTH_TOKEN")
        if not configured_token:
            raise AuthenticationError(AuthError.NOT_SETUP)

        if "Authorization" not in conn.headers:
            raise AuthenticationError(AuthError.NO_AUTHORIZATION_HEADER)

        auth = conn.headers["Authorization"]
        scheme, credentials = auth.split()
        if scheme.lower() != "bearer":
            raise AuthenticationError(AuthError.INVALID_AUTHORIZATION_HEADER)

        if credentials != configured_token:
            raise AuthenticationError(AuthError.INVALID_TOKEN)

        return AuthCredentials(["authenticated"]), SimpleUser("user")


def create_starlette(mcp: FastMCP, path: str, mcp_app: Starlette) -> Starlette:
    @contextlib.asynccontextmanager
    async def lifespan(app: Starlette):
        async with contextlib.AsyncExitStack() as stack:
            await stack.enter_async_context(mcp.session_manager.run())
            yield

    return Starlette(
        routes=[
            Mount(path, mcp_app),
        ],
        middleware=[Middleware(AuthenticationMiddleware, backend=BasicAuthBackend())],
        lifespan=lifespan,
    )
