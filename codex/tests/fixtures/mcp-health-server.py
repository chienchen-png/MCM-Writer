import argparse
from mcp.server import MCPServer

server = MCPServer("mcm-health-fixture")


@server.tool()
def fixture_ping() -> str:
    raise RuntimeError("Health checks must not call a tool")


parser = argparse.ArgumentParser()
parser.add_argument("--port", type=int)
args = parser.parse_args()
if args.port:
    server.run(transport="streamable-http", host="127.0.0.1", port=args.port)
else:
    server.run(transport="stdio")
