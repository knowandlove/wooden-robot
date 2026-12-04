import io
import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from unittest.mock import patch
from http.client import IncompleteRead
from email.message import Message
from benchmark import missing_workload
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from face import events, snapshot, geometry, StateFeed


def state(phase="idle", mood="companion", revision=1, rotation=0):
    return {
        "revision": revision,
        "state": phase,
        "devices": {"screen": {"mood": mood, "rotation": rotation}},
    }


class Tests(unittest.TestCase):
    def test_truncated_http_reconnects(self):
        feed = StateFeed("http://brain")

        class Response:
            headers = Message()
            headers["Content-Type"] = "text/event-stream"

            def __init__(self, lines):
                self.lines = iter(lines)

            def __enter__(self):
                return self

            def __exit__(self, *args):
                pass

            def readline(self, limit):
                item = next(self.lines)
                if isinstance(item, Exception):
                    raise item
                return item

        first = Response(
            [
                ("data: " + json.dumps(state("speaking", revision=99)) + "\n").encode(),
                b"\n",
                IncompleteRead(b"truncated"),
            ]
        )
        second = Response(
            [
                ("data: " + json.dumps(state("thinking", revision=0)) + "\n").encode(),
                b"\n",
                b"data: {}\n",
                b"\n",
            ]
        )

        class Stop:
            reconnect = False

            def is_set(self):
                return self.reconnect and feed.read()[0][0] == "thinking"

            def wait(self, seconds):
                self.reconnect = True
                self_test.assertEqual(feed.read(), (("idle", "companion", 0), False))

        self_test = self
        feed.stop = Stop()
        with patch("urllib.request.urlopen", side_effect=[first, second]) as request:
            feed.run()
            self.assertEqual(request.call_count, 2)
            self.assertEqual(feed.read(), (("thinking", "companion", 0), True))

    def test_benchmark_rejects_offline_or_missing_workload(self):
        self.assertTrue(
            missing_workload(
                {
                    "groups": {
                        "idle/companion/offline": {"frames": 10000, "seconds": 255}
                    }
                }
            )
        )
        required = missing_workload({})
        good = {"groups": {key: {"frames": 60, "seconds": 1} for key in required}}
        self.assertEqual(missing_workload(good), [])
        del good["groups"]["speaking/music/connected"]
        self.assertEqual(missing_workload(good), ["speaking/music/connected"])

    def test_sse_bounds_and_heartbeat(self):
        value = state()
        raw = b": heartbeat\n\ndata: " + json.dumps(value).encode() + b"\n\n"
        self.assertEqual(list(events(io.BytesIO(raw))), [value])
        with self.assertRaises(ValueError):
            list(events(io.BytesIO(b"x" * 262145)))
        with self.assertRaises(ValueError):
            snapshot(state(rotation=90))

    def test_web_timing_and_geometry(self):
        gaze, blink, height, eyes = geometry(
            0.075, 1 / 60, (0, 0), (0, 0), "idle", "companion"
        )
        self.assertAlmostEqual(blink, 1)
        self.assertEqual(height, 8)
        self.assertEqual(eyes, [(322, 300), (702, 300)])
        self.assertEqual(
            geometry(1, 1 / 60, (0, 0), (0, 0), "thinking", "focus")[2], 70
        )
        self.assertEqual(
            geometry(1, 1 / 60, (0, 0), (0, 0), "thinking", "focus")[3][0][1], 280
        )

    def test_stream_reconnect_offline_and_renderer(self):
        class Handler(BaseHTTPRequestHandler):
            connections = 0

            def log_message(self, *args):
                pass

            def do_GET(self):
                Handler.connections += 1
                self.send_response(200)
                self.send_header("Content-Type", "text/event-stream")
                self.end_headers()
                try:
                    for i in range(30):
                        value = state(
                            ["idle", "listening", "thinking", "speaking", "muted"][
                                i % 5
                            ],
                            ["companion", "focus", "music"][i % 3],
                            i,
                            180 if i % 2 else 0,
                        )
                        self.wfile.write(
                            ("data: " + json.dumps(value) + "\n\n").encode()
                        )
                        self.wfile.flush()
                        time.sleep(0.05)
                except (BrokenPipeError, ConnectionResetError):
                    pass

        server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        origin = f"http://127.0.0.1:{server.server_port}"
        feed = StateFeed(origin)
        threading.Thread(target=feed.run, daemon=True).start()
        try:
            deadline = time.monotonic() + 3
            while not feed.read()[1] and time.monotonic() < deadline:
                time.sleep(0.02)
            self.assertTrue(feed.read()[1])
            with tempfile.TemporaryDirectory(dir=Path(__file__).parent) as tmp:
                config, report = Path(tmp) / "config.json", Path(tmp) / "report.json"
                config.write_text(
                    json.dumps(
                        {
                            "renderer": "native",
                            "video_driver": "dummy",
                            "brain_url": origin,
                        }
                    )
                )
                subprocess.run(
                    [
                        sys.executable,
                        str(Path(__file__).with_name("face.py")),
                        "--config",
                        str(config),
                        "--seconds",
                        "4",
                        "--report",
                        str(report),
                    ],
                    check=True,
                    timeout=10,
                )
                result = json.loads(report.read_text())
                self.assertGreater(result["frames"], 30)
                for phase in ("idle", "listening", "thinking", "speaking", "muted"):
                    self.assertTrue(
                        any(k.startswith(phase + "/") for k in result["groups"])
                    )
                self.assertGreater(Handler.connections, 2)
            # Disconnect: animation fallback must not leave speaking/listening stuck.
            server.shutdown()
            deadline = time.monotonic() + 3
            while feed.read()[1] and time.monotonic() < deadline:
                time.sleep(0.02)
            self.assertFalse(feed.read()[1])
            self.assertIn(feed.read()[0][0], ("idle", "muted"))
        finally:
            feed.stop.set()
            server.server_close()


if __name__ == "__main__":
    unittest.main()
