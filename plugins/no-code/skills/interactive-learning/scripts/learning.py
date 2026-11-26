"""CLI and loopback HTTP entry point for interactive learning."""

import argparse
from contextlib import contextmanager
import errno
import fcntl
import hmac
from http.client import HTTPConnection, HTTPException
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import re
import secrets
import sqlite3
import subprocess
import sys
from tempfile import NamedTemporaryFile
import threading
import time

from material import MAX_JSON_BYTES, InputError, decode_json, fields, identifier, validate_material
from storage import NotFound, Store

DEFAULT_PORT = 8765
LOOPBACK = "127.0.0.1"
DEFAULT_DIRECTORY = Path.home() / "Library" / "Application Support" / "interactive-learning"
WEB = Path(__file__).resolve().parents[1] / "web"
SESSION_ID = r"[A-Za-z0-9_-]{43}"
PAGE_ROUTE = re.compile(rf"/sessions/({SESSION_ID})")
API_ROUTE = re.compile(rf"/api/sessions/({SESSION_ID})(?:/(answers|readings)/([^/]+))?")
STATIC = {
    "/assets/styles.css": ("styles.css", "text/css"),
    "/assets/app.js": ("app.js", "text/javascript"),
    "/assets/quiz.js": ("quiz.js", "text/javascript"),
    "/assets/reading.js": ("reading.js", "text/javascript"),
}


def json_bytes(data):
    return json.dumps(data, ensure_ascii=False).encode("utf-8")


def error_body(error, code):
    detail = {"code": code, "message": str(error)}
    if isinstance(error, InputError):
        detail["field"] = error.field
    return {"error": detail}


def proof(token, purpose, challenge):
    return hmac.digest(token.encode(), f"{purpose}:{challenge}".encode(), "sha256").hex()


class Server(ThreadingHTTPServer):
    daemon_threads = False

    def __init__(self, port, store, token):
        super().__init__((LOOPBACK, port), Handler)
        self.store = store
        self.token = token
        self.host = f"{LOOPBACK}:{self.server_port}"


class HTTPError(Exception):
    def __init__(self, status, code, message):
        self.status = status
        self.code = code
        super().__init__(message)


class Handler(BaseHTTPRequestHandler):
    timeout = 3

    def log_message(self, *_):
        # Keep session URLs out of the runtime logs.
        pass

    def reply(self, status, data, media_type="application/json"):
        if media_type == "application/json":
            data = json_bytes(data)
        self.send_response(status)
        self.send_header("Content-Type", f"{media_type}; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header(
            "Content-Security-Policy",
            "default-src 'self'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'",
        )
        self.end_headers()
        self.wfile.write(data)

    def handle_request(self, route):
        try:
            if self.headers.get_all("Host") != [self.server.host]:
                raise HTTPError(403, "forbidden", "Expected the runtime host")
            route()
        except HTTPError as error:
            self.reply(error.status, error_body(error, error.code))
        except InputError as error:
            self.reply(400, error_body(error, "invalid_input"))
        except NotFound as error:
            self.reply(404, error_body(error, "not_found"))
        except (OSError, sqlite3.Error) as error:
            self.reply(500, error_body(error, "runtime_error"))

    def do_GET(self):
        self.handle_request(self.get_route)

    def do_POST(self):
        self.handle_request(self.post_route)

    def get_route(self):
        if self.path == "/_health":
            challenge = self.read_challenge()
            self.reply(200, {"proof": proof(self.server.token, "health", challenge)})
            return

        page = PAGE_ROUTE.fullmatch(self.path)
        if page:
            self.server.store.check_session(page[1])
            self.serve_asset("index.html", "text/html")
            return

        api = API_ROUTE.fullmatch(self.path)
        if api and api[2] is None:
            self.reply(200, self.server.store.result(api[1], for_browser=True))
            return

        if self.path in STATIC:
            self.serve_asset(*STATIC[self.path])
            return

        raise NotFound("Unknown route")

    def serve_asset(self, name, media_type):
        try:
            data = (WEB / name).read_bytes()
        except FileNotFoundError as error:
            raise NotFound("Unknown asset") from error
        self.reply(200, data, media_type)

    def post_route(self):
        if self.path == "/_stop":
            challenge = self.read_challenge()
            signature = self.headers.get("X-Learning-Proof", "")
            expected = proof(self.server.token, "stop", challenge)
            if not hmac.compare_digest(signature.encode(), expected.encode()):
                raise HTTPError(403, "forbidden", "Invalid stop proof")
            self.reply(200, {"stopping": True})
            threading.Thread(target=self.server.shutdown, daemon=True).start()
            return

        api = API_ROUTE.fullmatch(self.path)
        if not api or api[2] is None:
            raise NotFound("Unknown route")
        if self.headers.get_all("Origin") != [f"http://{self.server.host}"]:
            raise HTTPError(403, "forbidden", "Expected the session origin")

        session_id, action, block_id = api.groups()
        identifier(block_id, "$.block_id")
        data = self.read_json()
        if action == "answers":
            fields(data, "$", ("choice_id",))
            identifier(data["choice_id"], "$.choice_id")
            result = self.server.store.submit_answer(session_id, block_id, data["choice_id"])
        else:
            fields(data, "$", ())
            result = self.server.store.finish_reading(session_id, block_id)
        self.reply(200, result)

    def read_challenge(self):
        challenge = self.headers.get("X-Learning-Challenge", "")
        if not re.fullmatch(r"[0-9a-f]{32}", challenge):
            raise HTTPError(400, "invalid_input", "Expected a runtime challenge")
        return challenge

    def read_json(self):
        if self.headers.get_content_type() != "application/json":
            raise HTTPError(415, "invalid_input", "Expected application/json")
        length = self.headers.get("Content-Length", "")
        if self.headers.get("Transfer-Encoding") or not re.fullmatch(r"[0-9]{1,10}", length):
            raise HTTPError(400, "invalid_input", "Expected a valid Content-Length")
        if int(length) > MAX_JSON_BYTES:
            raise HTTPError(413, "invalid_input", "JSON exceeds 2 MiB")
        try:
            raw = self.rfile.read(int(length))
        except TimeoutError as error:
            raise HTTPError(408, "invalid_input", "Timed out while reading JSON") from error
        if len(raw) != int(length):
            raise HTTPError(400, "invalid_input", "Incomplete request body")
        return decode_json(raw)


@contextmanager
def file_lock(path, *, blocking=True):
    with path.open("a") as lock_file:
        mode = fcntl.LOCK_EX if blocking else fcntl.LOCK_EX | fcntl.LOCK_NB
        fcntl.flock(lock_file, mode)
        yield


def runtime_request(port, method, path, headers):
    connection = HTTPConnection(LOOPBACK, port, timeout=0.5)
    try:
        connection.request(method, path, headers=headers)
        response = connection.getresponse()
        if response.status == 200:
            return json.loads(response.read(1024))
    except (OSError, HTTPException, ValueError, RecursionError):
        pass
    finally:
        connection.close()
    return None


def active_runtime(directory):
    try:
        state = json.loads((directory / "runtime.json").read_text(encoding="utf-8"))
        port, token, pid = state["port"], state["token"], state["pid"]
    except (FileNotFoundError, KeyError, TypeError, ValueError):
        return None
    if type(port) is not int or not 1 <= port <= 65535:
        return None
    if not isinstance(token, str) or not re.fullmatch(r"[0-9a-f]{64}", token):
        return None
    if type(pid) is not int or pid < 1:
        return None

    challenge = secrets.token_hex(16)
    health = runtime_request(port, "GET", "/_health", {"X-Learning-Challenge": challenge})
    if health == {"proof": proof(token, "health", challenge)}:
        return port, token, pid
    return None


def serve(directory):
    with file_lock(directory / "server.lock"):
        store = Store(directory)
        store.initialize()
        token = secrets.token_hex(32)
        try:
            server = Server(DEFAULT_PORT, store, token)
        except OSError as error:
            if error.errno != errno.EADDRINUSE:
                raise
            server = Server(0, store, token)

        state = directory / "runtime.json"
        with server:
            with NamedTemporaryFile(dir=directory, prefix=".runtime-", delete=False) as file:
                temporary_state = Path(file.name)
                file.write(
                    json_bytes({"port": server.server_port, "token": token, "pid": os.getpid()})
                )
            try:
                temporary_state.replace(state)
                server.serve_forever(poll_interval=0.1)
            finally:
                temporary_state.unlink(missing_ok=True)
                state.unlink(missing_ok=True)


def start_runtime(directory):
    runtime = active_runtime(directory)
    if runtime:
        return runtime[0]

    with (directory / "server.log").open("ab") as log:
        process = subprocess.Popen(
            [
                sys.executable,
                "-B",
                str(Path(__file__).resolve()),
                "--data-dir",
                str(directory),
                "_serve",
            ],
            stdin=subprocess.DEVNULL,
            stdout=log,
            stderr=log,
            start_new_session=True,
        )
    deadline = time.monotonic() + 6
    try:
        while time.monotonic() < deadline and process.poll() is None:
            runtime = active_runtime(directory)
            if runtime:
                if runtime[2] != process.pid:
                    terminate_startup(process)
                return runtime[0]
            time.sleep(0.05)
    except BaseException:
        terminate_startup(process)
        raise
    terminate_startup(process)
    raise RuntimeError(f"Server did not start. See {directory / 'server.log'}")


def terminate_startup(process):
    if process.poll() is None:
        process.terminate()
        try:
            process.wait(timeout=1)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait()


def stop_runtime(directory):
    stopping = False
    deadline = time.monotonic() + 6
    while time.monotonic() < deadline:
        try:
            with file_lock(directory / "server.lock", blocking=False):
                return {"stopped": stopping}
        except BlockingIOError:
            pass
        if not stopping:
            runtime = active_runtime(directory)
            if runtime:
                port, token, _ = runtime
                challenge = secrets.token_hex(16)
                response = runtime_request(
                    port,
                    "POST",
                    "/_stop",
                    {
                        "X-Learning-Challenge": challenge,
                        "X-Learning-Proof": proof(token, "stop", challenge),
                    },
                )
                if response != {"stopping": True}:
                    raise RuntimeError("Runtime did not acknowledge the stop request")
                stopping = True
        time.sleep(0.05)
    raise RuntimeError("Could not confirm that the runtime stopped")


class JSONArgumentParser(argparse.ArgumentParser):
    def error(self, message):
        print(json.dumps(error_body(InputError("$", message), "invalid_input"), ensure_ascii=False))
        self.exit(2)


def parser():
    cli = JSONArgumentParser(description=__doc__)
    cli.add_argument("--data-dir", type=Path, default=DEFAULT_DIRECTORY)
    commands = cli.add_subparsers(dest="command", required=True)
    commands.add_parser("start")
    commands.add_parser("stop")
    commands.add_parser("_serve")
    register = commands.add_parser("register")
    register.add_argument("material", help="UTF-8 JSON file or - for stdin")
    for command in ("open", "result", "retry"):
        subcommand = commands.add_parser(command)
        subcommand.add_argument("session_id")
        if command == "result":
            subcommand.add_argument("--question")
    return cli


def register_material(source):
    if source == "-":
        raw = sys.stdin.buffer.read(MAX_JSON_BYTES + 1)
    else:
        with Path(source).open("rb") as file:
            raw = file.read(MAX_JSON_BYTES + 1)
    material = decode_json(raw)
    validate_material(material)
    return material


def run(args, directory, store):
    if args.command == "register":
        material = register_material(args.material)
    elif args.command in ("open", "retry", "result"):
        identifier(args.session_id, "$.session_id")
        if args.command == "result":
            if args.question is not None:
                identifier(args.question, "$.question")
            store.initialize()
            return store.result(args.session_id, args.question)
        store.initialize()
        store.check_session(args.session_id)

    with file_lock(directory / "command.lock"):
        if args.command == "stop":
            return stop_runtime(directory)
        port = start_runtime(directory)
        origin = f"http://{LOOPBACK}:{port}"
        if args.command == "start":
            return {"origin": origin}
        if args.command == "register":
            session_id = store.register(material)
        elif args.command == "retry":
            session_id = store.retry(args.session_id)
        else:
            session_id = args.session_id
        return {"session_id": session_id, "url": f"{origin}/sessions/{session_id}"}


def main():
    args = parser().parse_args()
    try:
        directory = args.data_dir.expanduser().resolve()
        directory.mkdir(mode=0o700, parents=True, exist_ok=True)
        if args.command == "_serve":
            serve(directory)
            return 0
        print(json.dumps(run(args, directory, Store(directory)), ensure_ascii=False))
        return 0
    except (InputError, NotFound, RuntimeError, OSError, sqlite3.Error) as error:
        if args.command == "_serve":
            raise
        if isinstance(error, InputError):
            code = "invalid_input"
        elif isinstance(error, NotFound):
            code = "not_found"
        else:
            code = "runtime_error"
        print(json.dumps(error_body(error, code), ensure_ascii=False))
        return 1


if __name__ == "__main__":
    sys.exit(main())
