#!/usr/bin/env python3
"""SDL2 presentation client. No core, browser, GPIO, or Node runtime required."""
import argparse
import colorsys
from collections import deque
from functools import lru_cache
import json
from http.client import HTTPException
import math
import os
from pathlib import Path
import signal
import threading
import time
import urllib.request
from urllib.parse import urlsplit

STATES = {"idle", "listening", "thinking", "speaking", "muted"}
MODES = {"companion", "focus", "music"}


def snapshot(value):
    screen = value["devices"]["screen"]
    state, mood, rotation = value["state"], screen["mood"], screen["rotation"]
    if state not in STATES or mood not in MODES or rotation not in (0, 180):
        raise ValueError("Invalid face state")
    return state, mood, rotation


def events(response):
    """Bounded SSE decoder; comments are heartbeats, not state changes."""
    data = []
    size = 0
    while True:
        line = response.readline(262145)
        if not line:
            return
        size += len(line)
        if size > 262144:
            raise ValueError("Oversized SSE event")
        line = line.decode("utf-8").rstrip("\r\n")
        if not line:
            if data:
                yield json.loads("\n".join(data))
            data, size = [], 0
        elif line.startswith("data:"):
            data.append(line[5:].lstrip(" "))


class StateFeed:
    def __init__(self, origin):
        self.origin = origin
        self.lock = threading.Lock()
        self.value = ("idle", "companion", 0)
        self.connected = False
        self.stop = threading.Event()

    def read(self):
        with self.lock:
            return self.value, self.connected

    def run(self):
        # Never queue snapshots: keep only the newest. A reconnect accepts a new
        # core epoch, including a lower revision following a brain restart.
        while not self.stop.is_set():
            try:
                request = urllib.request.Request(
                    self.origin + "/api/events", headers={"Accept": "text/event-stream"}
                )
                with urllib.request.urlopen(request, timeout=20) as response:
                    if response.headers.get_content_type() != "text/event-stream":
                        raise ValueError("Expected SSE")
                    revision = -1
                    for value in events(response):
                        if self.stop.is_set():
                            return
                        parsed = snapshot(value)
                        current = value["revision"]
                        if not isinstance(current, int) or current < revision:
                            continue
                        revision = current
                        with self.lock:
                            self.value, self.connected = parsed, True
            except (OSError, HTTPException, ValueError, KeyError, TypeError):
                pass
            with self.lock:
                # Stop stale speaking/listening but retain mute, mood, rotation.
                state, mood, rotation = self.value
                self.value = ("muted" if state == "muted" else "idle", mood, rotation)
                self.connected = False
            self.stop.wait(1.5)


def geometry(t, delta, gaze, pointer, state, mood):
    target = (
        pointer
        if pointer is not None
        else (math.sin(t * 0.45) * 0.35, math.cos(t * 0.3) * 0.16)
    )
    follow = 1 - math.exp(-5 * min(0.1, delta))
    gaze = tuple(a + (b - a) * follow for a, b in zip(gaze, target))
    phase = t % 4.4
    blink = math.sin(phase / 0.15 * math.pi) if phase < 0.15 else 0
    height = max(
        8, (70 if mood == "focus" else 78 if state == "thinking" else 104) * (1 - blink)
    )
    eyes = []
    for side in (-1, 1):
        bob = math.sin(t * 5) * 8 * side if mood == "music" else 0
        eyes.append(
            (
                512 + side * 190 + gaze[0] * 65,
                300 + gaze[1] * 40 + bob - (20 if state == "thinking" else 0),
            )
        )
    return gaze, blink, height, eyes


def palette(t, state, mood):
    if state == "muted":
        return (169, 157, 141), (129, 116, 98)
    if mood == "focus":
        return (215, 220, 255), (147, 159, 224)
    if mood == "music":
        return tuple(
            tuple(
                round(c * 255)
                for c in colorsys.hls_to_rgb((t * 28 % 360) / 360, light, 0.85)
            )
            for light in (0.83, 0.65)
        )
    return (255, 233, 201), (255, 180, 90)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", default=str(Path(__file__).with_name("face.json")))
    parser.add_argument("--seconds", type=float, default=0, help="0 = run indefinitely")
    parser.add_argument(
        "--screenshot", help="Save final rendered frame for visual review"
    )
    parser.add_argument(
        "--report", help="JSON timing report, written on normal exit/SIGTERM"
    )
    args = parser.parse_args()
    cfg = json.loads(Path(args.config).read_text())
    origin = cfg.get("brain_url", "http://robot.local:3000").rstrip("/")
    url = urlsplit(origin)
    if (
        url.scheme not in ("http", "https")
        or not url.hostname
        or url.username
        or url.password
        or url.path
        or url.query
        or url.fragment
    ):
        raise ValueError("brain_url must be an HTTP(S) origin without credentials")
    mode = cfg.get("renderer", "native")
    if mode == "browser":
        os.execvp(
            cfg.get("chromium", "chromium"),
            [
                cfg.get("chromium", "chromium"),
                "--kiosk",
                "--no-first-run",
                "--password-store=basic",
                "--user-data-dir="
                + str(Path.home() / ".local/share/wooden-robot/head-browser"),
                origin + "/face",
            ],
        )
    if mode != "native":
        raise ValueError("renderer must be native or browser")
    driver = cfg.get("video_driver", "kmsdrm")
    if driver not in ("kmsdrm", "x11", "wayland", "dummy"):
        raise ValueError("Unsupported video_driver")
    os.environ["SDL_VIDEODRIVER"] = driver
    os.environ["PYGAME_HIDE_SUPPORT_PROMPT"] = "1"
    import pygame

    if pygame.get_sdl_version()[0] != 2:
        raise RuntimeError("This client requires SDL2")
    # No mixer/audio initialization. No GPU-disable or software-fallback guessing.
    pygame.display.init()
    screen = pygame.display.set_mode(
        (1024, 600), 0 if driver == "dummy" else pygame.FULLSCREEN
    )
    if screen.get_size() != (1024, 600):
        raise RuntimeError("Set the physical display to 1024x600")
    pygame.mouse.set_visible(False)
    canvas = pygame.Surface((1024, 600)).convert()
    feed = StateFeed(origin)
    threading.Thread(target=feed.run, daemon=True).start()
    running = True

    def stop(*_):
        nonlocal running
        running = False

    signal.signal(signal.SIGTERM, stop)
    signal.signal(signal.SIGINT, stop)

    @lru_cache(maxsize=32)
    def eye_sprite(state, height, blink_height):
        # Supersampled white masks retain rounded strokes; tint at draw time.
        # Bounded cache: no accumulation as hues/animation change.
        mask = pygame.Surface((320, 400), pygame.SRCALPHA)
        white = (255, 255, 255, 255)
        if state == "muted":
            pygame.draw.line(mask, white, (92, 200), (228, 200), 28)
            for x in (92, 228):
                pygame.draw.circle(mask, white, (x, 200), 14)
        elif state == "listening":
            points = [
                (
                    160 + 72 * math.cos(i * math.tau / 96),
                    200 + blink_height * 2 * math.sin(i * math.tau / 96),
                )
                for i in range(97)
            ]
            pygame.draw.lines(mask, white, True, points, 24)
        elif state == "speaking":
            points = [
                (
                    160 + 98 * math.cos(math.pi * (1.12 + 0.76 * i / 64)),
                    200 + 98 * math.sin(math.pi * (1.12 + 0.76 * i / 64)),
                )
                for i in range(65)
            ]
            pygame.draw.lines(mask, white, False, points, 38)
            for p in points:
                pygame.draw.circle(mask, white, p, 19)
        else:
            pygame.draw.rect(
                mask,
                white,
                (96, 200 - height, 128, height * 2),
                border_radius=min(64, height),
            )
        sharp = pygame.transform.smoothscale(mask, (160, 200))
        # Low-resolution soft mask approximates Canvas shadowBlur without a
        # per-frame full-panel blur. Visual parity needs physical panel review.
        small = pygame.transform.smoothscale(sharp, (20, 25))
        glow = pygame.transform.smoothscale(small, (160, 200))
        return sharp, glow

    started = previous = time.monotonic()
    gaze = (0.0, 0.0)
    pointer, pointer_at = None, -math.inf
    intervals = deque(maxlen=100000)
    groups = {}
    frames = 0
    deadline = started
    try:
        while running:
            now = time.monotonic()
            t, delta = now - started, now - previous
            previous = now
            if args.seconds and t >= args.seconds:
                break
            (state, mood, rotation), connected = feed.read()
            for event in pygame.event.get():
                if event.type == pygame.QUIT or (
                    event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE
                ):
                    running = False
                if event.type in (
                    pygame.MOUSEMOTION,
                    pygame.FINGERMOTION,
                    pygame.FINGERDOWN,
                ):
                    px, py = (
                        event.pos
                        if event.type == pygame.MOUSEMOTION
                        else (event.x * 1024, event.y * 600)
                    )
                    sign = -1 if rotation == 180 else 1
                    pointer, pointer_at = (
                        (px / 512 - 1) * sign,
                        (py / 300 - 1) * sign,
                    ), t
            gaze, blink, height, eyes = geometry(
                t, delta, gaze, pointer if t - pointer_at < 3 else None, state, mood
            )
            eye, glow_color = palette(t, state, mood)
            canvas.fill((17, 16, 15))
            sharp, glow = eye_sprite(
                state, round(height), round(max(8, 58 * (1 - blink)))
            )
            tinted = sharp.copy()
            tinted.fill((*eye, 255), special_flags=pygame.BLEND_RGBA_MULT)
            halo = glow.copy()
            halo.fill(
                (*glow_color, 100 if state == "muted" else 150),
                special_flags=pygame.BLEND_RGBA_MULT,
            )
            for cx, cy in eyes:
                if state == "speaking":
                    cy += 22 + math.sin(t * 8) * 7
                canvas.blit(halo, (round(cx - 80), round(cy - 100)))
                canvas.blit(tinted, (round(cx - 80), round(cy - 100)))

            def dim(color, alpha):
                return tuple(
                    round(bg + (v - bg) * alpha) for v, bg in zip(color, (17, 16, 15))
                )

            if state == "thinking":
                for i in range(3):
                    pygame.draw.circle(
                        canvas,
                        dim(eye, 0.35 + 0.65 * ((math.sin(t * 4 - i) + 1) / 2)),
                        (482 + i * 30, 405),
                        6,
                    )
            if state in ("listening", "speaking"):
                for i in range(-2, 3):
                    h = (
                        6
                        if state == "listening"
                        else 5 + (math.sin(t * 10 + i) + 1) * 7
                    )
                    color = dim(eye, 0.45)
                    pygame.draw.line(
                        canvas,
                        color,
                        (512 + i * 13, round(415 - h)),
                        (512 + i * 13, round(415 + h)),
                        5,
                    )
                    for y in (round(415 - h), round(415 + h)):
                        pygame.draw.circle(canvas, color, (512 + i * 13, y), 2)
            screen.blit(
                pygame.transform.rotate(canvas, 180) if rotation == 180 else canvas,
                (0, 0),
            )
            pygame.display.flip()
            if frames:
                intervals.append(delta * 1000)
                key = f'{state}/{mood}/{"connected" if connected else "offline"}'
                g = groups.setdefault(
                    key, {"frames": 0, "seconds": 0, "over_50ms": 0, "worst_ms": 0}
                )
                g["frames"] += 1
                g["seconds"] += delta
                g["over_50ms"] += delta > 0.05
                g["worst_ms"] = max(g["worst_ms"], delta * 1000)
            frames += 1
            deadline += 1 / 60
            delay = deadline - time.monotonic()
            if delay > 0:
                time.sleep(delay)
            else:
                deadline = time.monotonic()
    finally:
        feed.stop.set()
        if args.screenshot:
            pygame.image.save(canvas, args.screenshot)
        pygame.quit()
        if args.report:
            elapsed = time.monotonic() - started
            ordered = sorted(intervals)
            report = {
                "renderer": "pygame/SDL2",
                "driver": driver,
                "frames": frames,
                "seconds": elapsed,
                "fps": frames / elapsed,
                "p95_ms": (
                    ordered[math.ceil(len(ordered) * 0.95) - 1] if ordered else None
                ),
                "worst_ms": max(ordered, default=0),
                "over_50ms": sum(x > 50 for x in ordered),
                "timing": "Loop/present-call cadence, not proof of panel presentation",
                "groups": groups,
                "sample_limit": intervals.maxlen,
            }
            Path(args.report).write_text(json.dumps(report, indent=2) + "\n")


if __name__ == "__main__":
    main()
