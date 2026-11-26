"""Integration tests for the installed runtime's CLI, HTTP API, and SQLite state."""

from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from copy import deepcopy
import errno
import http.client
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import signal
import socket
import sqlite3
import subprocess
import sys
from tempfile import TemporaryDirectory
import threading
import unittest
from urllib.parse import urlsplit

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "learning.py"
MATERIAL = {
    "schema_version": 1,
    "title": "SQL の JOIN",
    "blocks": [
        {
            "id": "intro",
            "type": "reading",
            "heading": "はじめに",
            "paragraphs": [[{"text": "JOIN", "term_id": "join"}]],
            "terms": [{"id": "join", "definition": "テーブルを結合する。"}],
        },
        {
            "id": "q1",
            "type": "quiz",
            "question": "一致した行だけを返すのは？",
            "choices": [{"id": "inner", "text": "INNER JOIN"}, {"id": "left", "text": "LEFT JOIN"}],
            "correct_choice_id": "inner",
            "explanation": "INNER JOIN は一致した行だけを返します。",
            "reading_id": "intro",
        },
    ],
}


def request(url, *, method="GET", body=None, origin=None, headers=None):
    address = urlsplit(url)
    headers = dict(headers or {})
    if origin is not None:
        headers["Origin"] = origin
    if body is not None:
        headers["Content-Type"] = "application/json"
        body = json.dumps(body)
    connection = http.client.HTTPConnection(address.hostname, address.port, timeout=3)
    try:
        connection.request(method, address.path, body, headers)
        response = connection.getresponse()
        data = response.read()
        if response.headers.get_content_type() == "application/json":
            data = json.loads(data)
        return response.status, data
    finally:
        connection.close()


class RuntimeTests(unittest.TestCase):
    def setUp(self):
        temporary = TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.directory = Path(temporary.name)
        self.addCleanup(self.cli, "stop")

    def cli(self, *args, data=None, status=0):
        raw = json.dumps(data, ensure_ascii=False).encode() if data is not None else None
        process = subprocess.run(
            [sys.executable, "-B", str(SCRIPT), "--data-dir", str(self.directory), *args],
            input=raw,
            capture_output=True,
            timeout=12,
        )
        log = self.directory / "server.log"
        diagnostic = log.read_text() if log.exists() else ""
        self.assertEqual(process.returncode, status, (process.stdout, process.stderr, diagnostic))
        return json.loads(process.stdout)

    def register(self, material=MATERIAL):
        session = self.cli("register", "-", data=material)
        return session["session_id"], session["url"], session["url"].split("/sessions/")[0]

    def test_persisted_session_and_material_version(self):
        session_id, url, origin = self.register()
        api = f"{origin}/api/sessions/{session_id}"
        status, page = request(url)
        self.assertEqual(status, 200)
        self.assertIn("学習セッション".encode(), page)
        self.assertEqual(self.cli("result", session_id)["status"], "not_started")
        self.assertEqual(
            self.cli("result", session_id, "--question", "q1", status=1)["error"]["code"],
            "not_found",
        )
        status, browser = request(api)
        self.assertEqual(status, 200)
        quiz = browser["material"]["blocks"][1]
        self.assertNotIn("correct_choice_id", quiz)
        self.assertNotIn("explanation", quiz)

        for rejected_origin in (None, "http://other.example"):
            with self.subTest(origin=rejected_origin):
                self.assertEqual(
                    request(
                        f"{api}/answers/q1",
                        method="POST",
                        body={"choice_id": "inner"},
                        origin=rejected_origin,
                    )[0],
                    403,
                )
        self.assertEqual(request(api, headers={"Host": "other.example"})[0], 403)
        self.assertEqual(
            request(
                f"{api}/answers/q1", method="POST", body={"choice_id": "unknown"}, origin=origin
            )[0],
            400,
        )
        self.assertEqual(self.cli("result", session_id)["status"], "not_started")

        answer_url = f"{api}/answers/q1"
        with ThreadPoolExecutor(max_workers=2) as pool:
            submissions = [
                pool.submit(
                    request, answer_url, method="POST", body={"choice_id": choice}, origin=origin
                )
                for choice in ("left", "inner")
            ]
            first, second = [submission.result() for submission in submissions]
        self.assertEqual(first[0], 200)
        self.assertEqual(first, second)
        self.assertEqual(first[1]["correct"], first[1]["choice_id"] == "inner")
        summary = self.cli("result", session_id)
        self.assertEqual(summary["status"], "in_progress")
        self.assertEqual(len(summary["answers"]), 1)
        self.assertNotIn("explanation", summary["answers"][0])
        self.assertEqual(request(api)[1]["answers"], [first[1]])

        reading_url = f"{api}/readings/intro"
        for _ in range(2):
            self.assertEqual(
                request(reading_url, method="POST", body={}, origin=origin),
                (200, {"reading_id": "intro", "completed": True}),
            )
        original = self.cli("result", session_id)
        self.assertEqual(original["status"], "completed")
        self.assertEqual(original["completed_reading_ids"], ["intro"])
        detail = self.cli("result", session_id, "--question", "q1")
        self.assertEqual(detail["explanation"], MATERIAL["blocks"][1]["explanation"])
        self.assertEqual(detail["choices"], MATERIAL["blocks"][1]["choices"])

        amended = deepcopy(MATERIAL)
        amended["blocks"][1]["explanation"] = "改訂した解説"
        material_path = self.directory / "revised.json"
        material_path.write_text(json.dumps(amended, ensure_ascii=False), encoding="utf-8")
        revised_id = self.cli("register", str(material_path))["session_id"]
        revised = self.cli("result", revised_id)
        self.assertNotEqual(revised["material_version_id"], original["material_version_id"])
        self.assertEqual(revised["status"], "not_started")
        retry = self.cli("retry", session_id)["session_id"]
        self.assertNotEqual(retry, session_id)
        self.assertEqual(
            self.cli("result", retry),
            {
                "session_id": retry,
                "material_version_id": original["material_version_id"],
                "status": "not_started",
                "answers": [],
                "completed_reading_ids": [],
            },
        )

        self.assertEqual(self.cli("stop"), {"stopped": True})
        self.assertEqual(self.cli("result", session_id), original)
        reopened = self.cli("open", session_id)
        self.assertEqual(reopened["session_id"], session_id)
        self.assertEqual(request(reopened["url"])[0], 200)
        self.assertEqual(self.cli("result", session_id, "--question", "q1"), detail)
        new_api = reopened["url"].replace("/sessions/", "/api/sessions/")
        self.assertEqual(request(new_api)[1]["answers"], [first[1]])

    def test_validation_does_not_write_partial_data(self):
        self.register()
        for block, key, value, error_path in (
            (1, "correct_choice_id", "missing", "$.blocks[1].correct_choice_id"),
            (1, "reading_id", "q1", "$.blocks[1].reading_id"),
            (1, "id", "intro", "$.blocks[1].id"),
            (1, "type", [], "$.blocks[1].type"),
            (0, "terms", [], "$.blocks[0].paragraphs[0][0].term_id"),
            (0, "heading", None, "$.blocks[0].heading"),
        ):
            with self.subTest(field=key):
                invalid = deepcopy(MATERIAL)
                invalid["blocks"][block][key] = value
                error = self.cli("register", "-", data=invalid, status=1)["error"]
                self.assertEqual(error["field"], error_path)
        with closing(sqlite3.connect(self.directory / "learning.sqlite3")) as db:
            self.assertEqual(db.execute("SELECT COUNT(*) FROM material_versions").fetchone(), (1,))
            self.assertEqual(db.execute("SELECT COUNT(*) FROM sessions").fetchone(), (1,))

    def test_concurrent_start_fallback_and_unexpected_exit(self):
        with socket.socket() as occupied:
            occupied.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            try:
                occupied.bind(("127.0.0.1", 8765))
            except OSError as error:
                if error.errno != errno.EADDRINUSE:
                    raise
            else:
                occupied.listen()
            with ThreadPoolExecutor(max_workers=4) as pool:
                starts = list(pool.map(lambda _: self.cli("start"), range(4)))
            self.assertTrue(all(result == starts[0] for result in starts))
            self.assertNotEqual(urlsplit(starts[0]["origin"]).port, 8765)
            session_id, _, origin = self.register()
            self.assertEqual(origin, starts[0]["origin"])

            state_path = self.directory / "runtime.json"
            state = json.loads(state_path.read_text())
            # This is the child launched for this test's isolated data directory.
            os.kill(state["pid"], signal.SIGKILL)
            reopened = self.cli("open", session_id)
            self.assertEqual(request(reopened["url"])[0], 200)
            self.assertNotEqual(json.loads(state_path.read_text())["pid"], state["pid"])

    def test_stop_ignores_identity_from_stale_port(self):
        class OtherHandler(BaseHTTPRequestHandler):
            def do_GET(self):
                self.send_response(200)
                self.end_headers()
                self.wfile.write(b'{"proof":"different runtime"}')

            def do_POST(self):
                self.server.posts.append(self.path)
                self.send_response(200)
                self.end_headers()

            def log_message(self, *_):
                pass

        with ThreadingHTTPServer(("127.0.0.1", 0), OtherHandler) as other:
            other.posts = []
            thread = threading.Thread(target=other.serve_forever)
            thread.start()
            try:
                state = {"port": other.server_port, "token": "0" * 64, "pid": 1}
                (self.directory / "runtime.json").write_text(json.dumps(state))
                self.assertEqual(self.cli("stop"), {"stopped": False})
                self.assertNotEqual(urlsplit(self.cli("start")["origin"]).port, other.server_port)
                self.assertEqual(other.posts, [])
            finally:
                other.shutdown()
                thread.join()


if __name__ == "__main__":
    unittest.main()
