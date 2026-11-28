"""Wire adapters against a local fake HTTP server (no network, no real provider)."""

from __future__ import annotations

import json
import threading
import time
from collections.abc import Callable, Iterator
from http.server import BaseHTTPRequestHandler, HTTPServer
from typing import Any

import pytest

from backend.modules.ai_intelligence.infrastructure.providers import (
    AIConfig,
    AnthropicModel,
    OpenAICompatibleModel,
    build_model,
)
from backend.modules.ai_intelligence.ports.provider import (
    ProviderTimeoutError,
    ProviderUnavailableError,
)

Reply = Callable[[dict[str, Any], dict[str, str]], tuple[int, Any]]


class FakeServer:
    def __init__(self) -> None:
        self.requests: list[tuple[str, dict[str, str], dict[str, Any]]] = []
        self.reply: Reply = lambda body, headers: (500, {})
        self.delay = 0.0
        fake = self

        class Handler(BaseHTTPRequestHandler):
            def do_POST(self) -> None:
                length = int(self.headers["Content-Length"])
                body = json.loads(self.rfile.read(length))
                headers = {k.lower(): v for k, v in self.headers.items()}
                fake.requests.append((self.path, headers, body))
                time.sleep(fake.delay)
                status, payload = fake.reply(body, headers)
                data = json.dumps(payload).encode()
                self.send_response(status)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)

            def log_message(self, *args: Any) -> None:
                pass

        self.httpd = HTTPServer(("127.0.0.1", 0), Handler)
        self.url = f"http://127.0.0.1:{self.httpd.server_port}"
        threading.Thread(target=self.httpd.serve_forever, daemon=True).start()


@pytest.fixture
def server() -> Iterator[FakeServer]:
    fake = FakeServer()
    yield fake
    fake.httpd.shutdown()


def openai(server: FakeServer, **kw: Any) -> OpenAICompatibleModel:
    return OpenAICompatibleModel(
        AIConfig(
            provider="openai_compatible",
            base_url=server.url + "/v1/",
            model="m",
            api_key="sk-test",
            **kw,
        )
    )


def test_build_model_is_off_unless_configured() -> None:
    assert build_model(AIConfig()) is None
    assert build_model(AIConfig(provider="openai_compatible", base_url="http://x")) is None
    assert isinstance(build_model(AIConfig(provider="anthropic", model="m")), AnthropicModel)


def test_openai_compatible_request_and_response(server: FakeServer) -> None:
    server.reply = lambda body, headers: (200, {"choices": [{"message": {"content": "{}"}}]})
    assert openai(server).complete("sys", "user") == "{}"
    path, headers, body = server.requests[0]
    assert path == "/v1/chat/completions"
    assert headers["authorization"] == "Bearer sk-test"
    assert body["model"] == "m"
    assert body["messages"] == [
        {"role": "system", "content": "sys"},
        {"role": "user", "content": "user"},
    ]
    assert body["response_format"] == {"type": "json_object"}


def test_openai_compatible_retries_without_json_mode_when_unsupported(
    server: FakeServer,
) -> None:
    def reply(body: dict[str, Any], headers: dict[str, str]) -> tuple[int, Any]:
        if "response_format" in body:
            return 400, {"error": "response_format not supported"}
        return 200, {"choices": [{"message": {"content": "ok"}}]}

    server.reply = reply
    model = openai(server)
    assert model.complete("s", "u") == "ok"
    assert model.complete("s", "u") == "ok"
    assert len(server.requests) == 3  # one rejected attempt, then JSON mode stays off


def test_local_servers_need_no_key(server: FakeServer) -> None:
    server.reply = lambda body, headers: (200, {"choices": [{"message": {"content": "x"}}]})
    model = OpenAICompatibleModel(
        AIConfig(provider="openai_compatible", base_url=server.url, model="llama")
    )
    model.complete("s", "u")
    assert "authorization" not in server.requests[0][1]


def test_anthropic_request_and_response(server: FakeServer) -> None:
    server.reply = lambda body, headers: (
        200,
        {"content": [{"type": "text", "text": '{"a":'}, {"type": "text", "text": "1}"}]},
    )
    model = AnthropicModel(
        AIConfig(provider="anthropic", base_url=server.url, model="claude", api_key="k")
    )
    assert model.complete("sys", "user") == '{"a":1}'
    path, headers, body = server.requests[0]
    assert path == "/v1/messages"
    assert headers["x-api-key"] == "k"
    assert headers["anthropic-version"] == "2023-06-01"
    assert body["system"] == "sys"
    assert body["messages"] == [{"role": "user", "content": "user"}]


@pytest.mark.parametrize(
    "reply",
    [
        lambda body, headers: (500, {"error": "boom"}),
        lambda body, headers: (401, {"error": "bad key"}),
        lambda body, headers: (200, {"unexpected": True}),
        lambda body, headers: (200, {"choices": [{"message": {"content": None}}]}),
    ],
)
def test_provider_errors_become_unavailable(server: FakeServer, reply: Reply) -> None:
    server.reply = reply
    with pytest.raises(ProviderUnavailableError):
        openai(server).complete("s", "u")


def test_slow_provider_times_out(server: FakeServer) -> None:
    server.delay = 1.5
    server.reply = lambda body, headers: (200, {"choices": [{"message": {"content": "x"}}]})
    with pytest.raises(ProviderTimeoutError):
        openai(server, timeout_seconds=0.3).complete("s", "u")


def test_unreachable_provider_is_unavailable() -> None:
    model = OpenAICompatibleModel(
        AIConfig(provider="openai_compatible", base_url="http://127.0.0.1:9", model="m")
    )
    with pytest.raises(ProviderUnavailableError):
        model.complete("s", "u")
