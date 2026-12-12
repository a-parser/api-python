import asyncio
import json
import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer
from typing import Any, Dict, List

from a_parser import (
    ALL_API_V2_ACTIONS,
    AParser,
    AParserError,
    AsyncAParser,
    resolve_api_v2_endpoint,
)


class _MockServer:
    def __init__(self) -> None:
        self.seen: List[Dict[str, Any]] = []
        seen = self.seen

        class Handler(BaseHTTPRequestHandler):
            def do_POST(self) -> None:
                length = int(self.headers.get("Content-Length", "0"))
                body = json.loads(self.rfile.read(length).decode("utf-8"))
                seen.append(
                    {
                        "path": self.path,
                        "auth": self.headers.get("Authorization"),
                        "api_key": self.headers.get("X-API-Key"),
                        "body": body,
                    }
                )
                if body.get("action") == "config.update" and "password" in (body.get("data") or {}):
                    raw = json.dumps(
                        {
                            "success": False,
                            "error": {
                                "code": "PASSWORD_CHANGE_FORBIDDEN",
                                "message": "Forbidden",
                            },
                        }
                    ).encode("utf-8")
                    self.send_response(403)
                    self.send_header("Content-Type", "application/json")
                    self.send_header("Content-Length", str(len(raw)))
                    self.end_headers()
                    self.wfile.write(raw)
                    return

                raw = json.dumps(
                    {
                        "success": True,
                        "data": {"status": "completed", "echo": body.get("action")},
                    }
                ).encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(raw)))
                self.end_headers()
                self.wfile.write(raw)

            def log_message(self, format: str, *args: Any) -> None:
                return

        self._server = HTTPServer(("127.0.0.1", 0), Handler)
        self.url = f"http://127.0.0.1:{self._server.server_port}"
        self._thread = threading.Thread(target=self._server.serve_forever, daemon=True)

    def __enter__(self) -> "_MockServer":
        self._thread.start()
        return self

    def __exit__(self, *args: Any) -> None:
        self._server.shutdown()
        self._server.server_close()


class TestAParserV2Client(unittest.TestCase):
    def test_resolve_endpoint(self) -> None:
        self.assertEqual(resolve_api_v2_endpoint("http://127.0.0.1:9091"), "http://127.0.0.1:9091/API/v2")
        self.assertEqual(resolve_api_v2_endpoint("http://127.0.0.1:9091/API"), "http://127.0.0.1:9091/API/v2")
        self.assertEqual(resolve_api_v2_endpoint("http://127.0.0.1:9091/API/v2"), "http://127.0.0.1:9091/API/v2")

    def test_auth_modes_and_errors(self) -> None:
        with _MockServer() as mock:
            c1 = AParser(mock.url, "pw1")
            res = c1.server.ping()
            self.assertTrue(res["success"])
            self.assertEqual(mock.seen[0]["path"], "/API/v2")
            self.assertEqual(mock.seen[0]["body"]["password"], "pw1")

            c2 = AParser(mock.url, "pw2", auth_mode="bearer")
            c2.server.ping()
            self.assertEqual(mock.seen[1]["auth"], "Bearer pw2")
            self.assertNotIn("password", mock.seen[1]["body"])

            c3 = AParser(mock.url, "pw3", auth_mode="x-api-key", raise_on_error=True)
            c3.server.ping()
            self.assertEqual(mock.seen[2]["api_key"], "pw3")

            with self.assertRaises(AParserError) as ctx:
                c3.config.update({"password": "nope"})
            self.assertEqual(ctx.exception.code, "PASSWORD_CHANGE_FORBIDDEN")
            self.assertEqual(ctx.exception.http_status, 403)

    def test_all_56_v2_actions_sync_and_async(self) -> None:
        with _MockServer() as mock:
            c = AParser(mock.url, "pw")
            # server (4)
            c.server.ping()
            c.server.info()
            c.server.update()
            c.server.restart()
            # config (3)
            c.config.get()
            c.config.update({"threadsLimit": 200})
            c.config.update_advanced({"crlf": 1})
            # requests (2)
            c.requests.run("SE::Google", "a-parser")
            c.requests.batch("SE::Google", ["q1", "q2"], threads=2)
            # parserTest (3)
            c.parser_test.start("SE::Google", "q1")
            c.parser_test.get_state("uid-1")
            c.parser_test.stop("uid-1")
            # templates (3)
            c.templates.test("[% a %]", '{"a":1}', timing=True)
            c.templates.get_tools()
            c.templates.set_tools("function f() {}")
            # tasks (14)
            c.tasks.list(status="active")
            c.tasks.create(parsers=[{"parser": "SE::Google"}], queries=["q1"])
            c.tasks.get(10, include_config=True)
            c.tasks.get_batch([10, 11])
            c.tasks.get_config(10)
            c.tasks.update(10, {"prio": 3})
            c.tasks.control(10, "pause")
            c.tasks.move(10, "up")
            c.tasks.clear_completed()
            c.tasks.get_results(10, max_lines=20)
            c.tasks.get_results_link(10)
            c.tasks.delete_results(10)
            c.tasks.list_logged()
            c.tasks.get_logs(10, limit=20)
            # parsers (8)
            c.parsers.list(editable_only=True)
            c.parsers.get_info("SE::Google")
            c.parsers.get_accounts()
            c.parsers.list_files("JS::Custom")
            c.parsers.read_file("JS::Custom", "Custom.ts")
            c.parsers.write_file("JS::Custom", "Custom.ts", "export {}")
            c.parsers.create("JS::New", parser_type="ts_v2")
            c.parsers.delete("JS::New")
            # presets (6)
            c.presets.list("parser", parser="SE::Google")
            c.presets.get("parser", "default", parser="SE::Google")
            c.presets.set("parser", "fast", {"pagecount": "1"}, parser="SE::Google")
            c.presets.delete("parser", "fast", parser="SE::Google")
            c.presets.rename("Old", "New")
            c.presets.set_category("New", [{"text": "SEO", "expanded": True}])
            # proxies (6)
            c.proxies.list(checkers=["default"])
            c.proxies.list_checkers()
            c.proxies.set_checker_enabled("default", True)
            c.proxies.restart_checker("default")
            c.proxies.set_checker_preset("default", {"sources": "http://u:p@1.2.3.4:8080"})
            c.proxies.delete_checker_preset("temp")
            # scheduler (4)
            c.scheduler.list()
            c.scheduler.upsert(
                schedule_id=0,
                name="Hourly",
                config="default",
                next_run=1700000000,
                interval=3600,
                limit=0,
                active=True,
                unique=True,
            )
            c.scheduler.set_active(1, False)
            c.scheduler.delete(1)
            # files (3)
            c.files.list("queries")
            c.files.write_query("batch.txt", "a\nb\n")
            c.files.read_result("out.txt", max_lines=10)

            actions = [entry["body"]["action"] for entry in mock.seen]
            self.assertEqual(len(actions), 56)
            self.assertEqual(sorted(actions), sorted(ALL_API_V2_ACTIONS))

            waited = c.wait_for_task(10, interval=0.001)
            self.assertEqual(waited["data"]["status"], "completed")

            async def run_async() -> None:
                ac = AsyncAParser(mock.url, "pw", auth_mode="bearer")
                r = await ac.server.ping()
                self.assertTrue(r["success"])
                w = await ac.wait_for_task(10, interval=0.001)
                self.assertEqual(w["data"]["status"], "completed")

            asyncio.run(run_async())


if __name__ == "__main__":
    unittest.main()
