import os
from pathlib import Path

from starlette.responses import Response

state_dir = Path("/tmp/mcp-email-server")  # noqa: S108
state_dir.mkdir(mode=0o700, parents=True, exist_ok=True)

os.environ["HOME"] = str(state_dir)
os.environ["XDG_CONFIG_HOME"] = str(state_dir / "config")

from mcp.server.transport_security import TransportSecuritySettings  # noqa: E402

from mcp_email_server.app import mcp  # noqa: E402
from mcp_email_server.server_utils import create_starlette  # noqa: E402

mcp.settings.streamable_http_path = "/"
mcp.settings.stateless_http = True

allowed_hosts = ["127.0.0.1:*", "localhost:*", "[::1]:*"]
allowed_origins = ["http://127.0.0.1:*", "http://localhost:*", "http://[::1]:*"]
if vercel_url := os.getenv("VERCEL_URL"):
    allowed_hosts.append(vercel_url)
    allowed_origins.append(f"https://{vercel_url}")
if vercel_branch_url := os.getenv("VERCEL_BRANCH_URL"):
    allowed_hosts.append(vercel_branch_url)
    allowed_origins.append(f"https://{vercel_branch_url}")
if vercel_project_production_url := os.getenv("VERCEL_PROJECT_PRODUCTION_URL"):
    allowed_hosts.append(vercel_project_production_url)
    allowed_origins.append(f"https://{vercel_project_production_url}")

mcp.settings.transport_security = TransportSecuritySettings(
    enable_dns_rebinding_protection=True,
    allowed_hosts=allowed_hosts,
    allowed_origins=allowed_origins,
)

mcp_app = create_starlette(mcp, "/mcp", mcp.streamable_http_app())


class RejectStandaloneMcpGet:
    """Reject optional standalone SSE GETs to avoid idle serverless invocations."""

    def __init__(self, downstream):
        self.downstream = downstream

    async def __call__(self, scope, receive, send):
        if (
            scope["type"] == "http"
            and scope["method"] == "GET"
            and scope["path"].rstrip("/") == "/mcp"
        ):
            response = Response(status_code=405, headers={"Allow": "POST"})
            await response(scope, receive, send)
            return

        await self.downstream(scope, receive, send)


app = RejectStandaloneMcpGet(mcp_app)
