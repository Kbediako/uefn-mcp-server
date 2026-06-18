import importlib
import json
import os
import sys
import threading
import unittest
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def import_mcp_server(**env):
    for name in ["UEFN_MCP_PORT", "UEFN_MCP_READ_ONLY", "UEFN_MCP_DISABLE_HEARTBEAT"]:
        os.environ.pop(name, None)
    os.environ.update(env)
    os.environ["UEFN_MCP_DISABLE_HEARTBEAT"] = "1"
    sys.modules.pop("mcp_server", None)
    if str(ROOT) not in sys.path:
        sys.path.insert(0, str(ROOT))
    return importlib.import_module("mcp_server")


class FakeUEFNHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        body = json.dumps({"status": "ok", "port": self.server.server_port}).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        length = int(self.headers.get("Content-Length", "0"))
        payload = json.loads(self.rfile.read(length).decode())
        result = {
            "success": True,
            "result": {
                "command": payload["command"],
                "params": payload.get("params", {}),
            },
        }
        body = json.dumps(result).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, fmt, *args):
        pass


@contextmanager
def fake_uefn_listener():
    server = None
    for port in range(8765, 8771):
        try:
            server = HTTPServer(("127.0.0.1", port), FakeUEFNHandler)
            break
        except OSError:
            continue
    if server is None:
        raise unittest.SkipTest("No free UEFN MCP test port in 8765-8770")

    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield server.server_port
    finally:
        server.shutdown()
        thread.join(timeout=3)
        server.server_close()


class MCPServerTests(unittest.TestCase):
    def tearDown(self):
        sys.modules.pop("mcp_server", None)

    def test_send_command_discovers_listener_and_posts_command(self):
        with fake_uefn_listener() as port:
            server = import_mcp_server(UEFN_MCP_PORT=str(port))
            result = server._send_command("ping", {"probe": True})

        self.assertEqual(result["command"], "ping")
        self.assertEqual(result["params"], {"probe": True})

    def test_read_only_blocks_project_mutating_commands_before_network(self):
        server = import_mcp_server(UEFN_MCP_READ_ONLY="1")

        with self.assertRaises(PermissionError):
            server._send_command("spawn_actor", {"actor_class": "PointLight"})

    def test_read_only_allows_inspection_commands(self):
        with fake_uefn_listener() as port:
            server = import_mcp_server(UEFN_MCP_PORT=str(port), UEFN_MCP_READ_ONLY="1")
            result = server._send_command("get_project_info")

        self.assertEqual(result["command"], "get_project_info")

    def test_server_settings_report_safety_mode(self):
        server = import_mcp_server(UEFN_MCP_READ_ONLY="1")

        settings = server._server_settings()

        self.assertTrue(settings["read_only"])
        self.assertIn("execute_python", settings["project_mutating_commands"])


if __name__ == "__main__":
    unittest.main()
