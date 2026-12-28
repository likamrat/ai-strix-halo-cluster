"""Loopback adapter for the Qwen4 35B Chat Completions example."""

import argparse
import os
import secrets
from pathlib import Path

from aiohttp import ClientError, ClientSession, ClientTimeout, web

MODEL = "qwen4-35b-a3b"
BACKEND = "http://127.0.0.1:8080"


def translate(data):
    if not isinstance(data, dict) or data.get("model") != MODEL:
        raise web.HTTPBadRequest(text=f"Select {MODEL}")
    effort = data.get("reasoning_effort", "none")
    if effort not in ("none", "off", "low", "high", "xhigh"):
        raise web.HTTPBadRequest(text="Choose None, Low, High or Extra High")
    options = data.setdefault("chat_template_kwargs", {})
    if not isinstance(options, dict):
        raise web.HTTPBadRequest(text="chat_template_kwargs must be an object")
    options.pop("reasoning_effort", None)
    thinking = effort not in ("none", "off")
    options["enable_thinking"] = thinking
    if thinking:
        data["reasoning_format"] = "deepseek"
    print(f"effort={effort} thinking={thinking}", flush=True)


def make_app(key):
    auth = f"Bearer {key}"

    async def forward(request):
        supplied = request.headers.get("Authorization", "")
        if not secrets.compare_digest(supplied.encode(), auth.encode()):
            raise web.HTTPUnauthorized(text="Invalid or missing API key")
        data = None
        if request.method == "POST":
            try:
                data = await request.json()
            except ValueError:
                raise web.HTTPBadRequest(text="Expected a JSON request body") from None
            translate(data)

        timeout = ClientTimeout(total=86400, sock_connect=5)
        response = None
        try:
            async with ClientSession(timeout=timeout) as client:
                async with client.request(
                    request.method, BACKEND + request.path, json=data,
                    headers={"Authorization": auth}, allow_redirects=False,
                ) as upstream:
                    print(f"{request.path} status={upstream.status}", flush=True)
                    response = web.StreamResponse(
                        status=upstream.status,
                        headers={"Content-Type": upstream.headers.get("Content-Type", "application/json")},
                    )
                    await response.prepare(request)
                    async for chunk in upstream.content.iter_any():
                        await response.write(chunk)
                    return response
        except (ClientError, TimeoutError) as error:
            if response is not None and response.prepared:
                raise
            raise web.HTTPBadGateway(text="Check llama-server on port 8080") from error

    app = web.Application(client_max_size=32 * 1024 * 1024)
    app.router.add_get("/v1/models", forward, allow_head=False)
    app.router.add_post("/v1/chat/completions", forward)
    return app


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("key_file", type=Path)
    args = parser.parse_args()
    info = args.key_file.stat()
    if not args.key_file.is_file() or info.st_uid != os.getuid() or info.st_mode & 0o077:
        parser.error("Use a private, owner-only key file")
    key = args.key_file.read_text(encoding="utf-8").strip()
    if not key or not key.isascii() or not key.isprintable() or " " in key:
        parser.error("Expected one printable key without whitespace")
    web.run_app(make_app(key), host="127.0.0.1", port=8081, access_log=None, handler_cancellation=True)
