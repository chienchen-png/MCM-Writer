"""Probe one selected MCP server using the optional SDK in a bounded worker."""
import asyncio
import importlib.metadata
import json
import os
import subprocess
import sys
from pathlib import Path
from process_ops import run_capture


def probe_server(server, directory):
    if not server.get("enabled", True):
        return {"connection": "disabled"}
    try:
        version = importlib.metadata.version("mcp")
    except importlib.metadata.PackageNotFoundError:
        return {"connection": "sdk_missing"}
    numbers = tuple(int(part) for part in version.split(".")[:2])
    if not (2, 3) <= numbers < (3, 0):
        return {"connection": "sdk_upgrade_required", "sdk_version": version}
    try:
        run = run_capture([sys.executable, str(Path(__file__).resolve()), "--worker"],
                             input=json.dumps({"server": server, "directory": str(directory)}),
                             timeout=35,
                             env={**os.environ, "PYTHONUTF8": "1"})
        return json.loads(run.stdout) if run.returncode == 0 else {"connection": "failed"}
    except subprocess.TimeoutExpired:
        return {"connection": "timeout"}
    except (OSError, ValueError):
        return {"connection": "failed"}


async def session_check(streams):
    from mcp import ClientSession
    async with ClientSession(streams[0], streams[1]) as session:
        initialized = await session.initialize()
        available = await session.list_tools()
        return {"connection": "connected", "protocol": initialized.protocol_version,
                "tool_count": len(available.tools), "tools": [tool.name for tool in available.tools],
                "tool_calls": 0}


async def connect(server, directory):
    transport = server.get("transport") or {}
    kind = transport.get("type")
    if kind == "stdio":
        from mcp import StdioServerParameters
        from mcp.client.stdio import stdio_client
        environment = dict(transport.get("env") or {})
        for name in transport.get("env_vars") or []:
            if name not in os.environ:
                return {"connection": "missing_environment", "variable": name}
            environment[name] = os.environ[name]
        environment.update({"PYTHONUTF8": "1", "PYTHONIOENCODING": "utf-8"})
        parameters = StdioServerParameters(command=transport["command"], args=transport.get("args") or [],
                                            env=environment, cwd=transport.get("cwd") or directory)
        with open(os.devnull, "w") as errors:
            async with stdio_client(parameters, errlog=errors) as streams:
                return await session_check(streams)
    if kind == "streamable_http":
        from mcp.client.streamable_http import create_mcp_http_client, streamable_http_client
        headers = dict(transport.get("http_headers") or {})
        for header, name in (transport.get("env_http_headers") or {}).items():
            if name not in os.environ:
                return {"connection": "missing_environment", "variable": name}
            headers[header] = os.environ[name]
        variable = transport.get("bearer_token_env_var")
        if variable:
            if variable not in os.environ:
                return {"connection": "missing_environment", "variable": variable}
            headers["Authorization"] = "Bearer " + os.environ[variable]
        if server.get("auth_status") in ("oauth", "o_auth", "oauth2") and not headers:
            return {"connection": "client_auth_required"}
        async with create_mcp_http_client(headers=headers) as client:
            async with streamable_http_client(transport["url"], http_client=client) as streams:
                return await session_check(streams)
    return {"connection": "client_check_required", "transport": kind}


if __name__ == "__main__":
    try:
        payload = json.load(sys.stdin)
        result = asyncio.run(asyncio.wait_for(connect(payload["server"], payload["directory"]), timeout=30))
    except TimeoutError:
        result = {"connection": "timeout"}
    except Exception as error:
        def causes(exception):
            nested = getattr(exception, "exceptions", ())
            return [name for part in nested for name in causes(part)] if nested else [type(exception).__name__]
        result = {"connection": "failed", "error_types": sorted(set(causes(error)))}
    print(json.dumps(result))
