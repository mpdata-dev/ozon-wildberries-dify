import json
import threading
from contextlib import chdir
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

import pytest
from dify_plugin import DifyPluginEnv
from dify_plugin.core.plugin_registration import PluginRegistration

KEY = "good-key"
RECORDINGS = json.loads((Path(__file__).parent / "recordings.json").read_text(encoding="utf-8"))
WRONG_KEY = {"status": 401, "code": "unauthorized", "detail": "The API key is not valid."}


class Api:
    def __init__(self):
        self.answers = []
        self.asked = []

    def gives(self, *answers):
        self.answers = list(answers)


@pytest.fixture
def api(monkeypatch):
    stand = Api()

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            address = urlsplit(self.path)
            query = {name: ",".join(values) for name, values in parse_qs(address.query).items()}
            stand.asked.append((address.path, query))
            wrong_key = self.headers["Authorization"] != f"Bearer {KEY}"
            answer = WRONG_KEY if wrong_key else stand.answers.pop(0)
            if "code" in answer:
                answer = {"type": "about:blank", "credits_charged": 0} | answer
            self.send_response(answer.get("status", 200))
            if "retry_after_seconds" in answer:
                self.send_header("Retry-After", str(answer["retry_after_seconds"]))
            self.end_headers()
            self.wfile.write(json.dumps(answer).encode())

        def log_message(self, *_):
            pass

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, kwargs={"poll_interval": 0.01}).start()
    monkeypatch.setenv("MPDATA_BASE_URL", f"http://127.0.0.1:{server.server_port}")
    yield stand
    server.shutdown()
    server.server_close()


@pytest.fixture(scope="session")
def plugin():
    with chdir(Path(__file__).resolve().parents[1]):
        return PluginRegistration(DifyPluginEnv())


@pytest.fixture
def save_key(plugin):
    return plugin.get_tool_provider_cls("mpdata")().validate_credentials


@pytest.fixture
def invoke(plugin):
    def run(name, key=KEY, **parameters):
        config, tool = plugin.tools_mapping["mpdata"][2][name]
        first, *variables = tool.from_credentials({"api_key": key}).invoke(parameters)
        answer = first.message.json_object
        named = {one.message.variable_name: one.message.variable_value for one in variables}
        assert named == answer
        assert set(answer) == set(config.output_schema["properties"])
        return answer

    return run
