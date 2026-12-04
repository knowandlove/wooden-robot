#!/usr/bin/env python3
"""Desktop-session benchmark. No sudo, no changes to the core's saved settings."""
import argparse
import signal
import os
import json
from pathlib import Path
import subprocess
import sys
import time
import urllib.request


def run(*args, check=True):
    return subprocess.run(
        args, check=check, text=True, capture_output=True
    ).stdout.strip()


def missing_workload(frames):
    """Require actual connected rendering of every requested state/mood."""
    required = {
        f"{state}/{mood}/connected"
        for mood in ("companion", "focus", "music")
        for state in ("idle", "listening", "thinking", "speaking")
    }
    required.add("muted/music/connected")
    groups = frames.get("groups", {})
    return sorted(
        key
        for key in required
        if groups.get(key, {}).get("frames", 0) < 2
        or groups.get(key, {}).get("seconds", 0) <= 0
    )


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", required=True)
    parser.add_argument("--memory-mib", type=int, default=384)
    parser.add_argument("--cpu-percent", type=int, default=25)
    args = parser.parse_args()
    if args.memory_mib < 1 or args.cpu_percent < 1:
        parser.error("Limits must be positive")
    config = Path(args.config).resolve()
    cfg = json.loads(config.read_text())
    if cfg["renderer"] != "native" or cfg["video_driver"] not in ("x11", "wayland"):
        parser.error(
            "This user-service harness requires native + x11/wayland in the active desktop. See README for KMS."
        )
    origin = cfg["brain_url"].rstrip("/")

    def request(path, body=None):
        req = urllib.request.Request(
            origin + path,
            data=json.dumps(body).encode() if body else None,
            headers={"Content-Type": "application/json"},
        )
        with urllib.request.urlopen(req, timeout=5) as response:
            return json.load(response)

    def command(**body):
        return request("/api/command", body)

    initial = request("/api/state")
    if (
        initial.get("simulator") is not True
        or initial["focusEndsAt"]
        or initial["state"] not in ("idle", "muted")
    ):
        raise RuntimeError("Requires idle/muted simulator, no active Focus timer")
    cartridges = {
        mode: next(c["id"] for c in initial["cartridges"] if c["mode"] == mode)
        for mode in ("companion", "focus", "music")
    }
    # Refuse parallel benchmark sessions and never stop an unrelated kiosk.
    unit = "native-face-bench-" + str(time.time_ns())
    out = Path(__file__).resolve().parent / "out" / unit
    out.mkdir(parents=True)
    report = {
        "status": "failed",
        "limits_requested": {
            "memory_mib": args.memory_mib,
            "cpu_percent": args.cpu_percent,
        },
        "scope": "Native renderer + network thread only; excludes OS/compositor and Pi 5 core/web",
        "phases": [],
    }
    active = (
        run(
            "systemctl",
            "--user",
            "is-active",
            "wooden-robot-kiosk.service",
            check=False,
        )
        == "active"
    )
    if active:
        fragment = run(
            "systemctl",
            "--user",
            "show",
            "wooden-robot-kiosk.service",
            "-p",
            "FragmentPath",
            "--value",
        )
        if (
            "# Managed by Wooden Robot install-pi-boot v1"
            not in Path(fragment).read_text()
        ):
            raise RuntimeError("Refusing to stop unowned kiosk")
    lock_path = Path.home() / ".local/share/wooden-robot/benchmark.lock"
    lock_path.parent.mkdir(parents=True, exist_ok=True)
    # Same exclusive-file convention as the existing browser benchmark.
    lock = lock_path.open("x")
    lock.write(str(os.getpid()))
    lock.flush()
    started = changed = False
    cg = None

    def interrupt(*_):
        raise KeyboardInterrupt()

    signal.signal(signal.SIGTERM, interrupt)
    try:
        if active:
            run("systemctl", "--user", "stop", "wooden-robot-kiosk.service")
        run(
            "systemd-run",
            "--user",
            "--unit=" + unit,
            "--property=MemoryMax=" + str(args.memory_mib * 1024 * 1024),
            "--property=MemorySwapMax=0",
            "--property=CPUQuota=" + str(args.cpu_percent) + "%",
            "--property=CPUQuotaPeriodSec=10ms",
            "--property=MemoryAccounting=yes",
            "--property=CPUAccounting=yes",
            "--property=RemainAfterExit=yes",
            sys.executable,
            str(Path(__file__).with_name("face.py").resolve()),
            "--config",
            str(config),
            "--report",
            str(out / "frames.json"),
        )
        started = True
        cg = Path(
            "/sys/fs/cgroup"
            + run("systemctl", "--user", "show", unit, "-p", "ControlGroup", "--value")
        )
        limits = {
            key: (cg / key).read_text().strip()
            for key in ("memory.max", "memory.swap.max", "cpu.max")
        }
        report["effective_limits"] = limits
        quota, period = map(int, limits["cpu.max"].split())
        if (
            limits["memory.max"] != str(args.memory_mib * 1024 * 1024)
            or limits["memory.swap.max"] != "0"
            or abs(quota / period - args.cpu_percent / 100) > 0.02
        ):
            raise RuntimeError("Kernel did not enforce requested limits")
        changed = True
        command(type="hub", connected=True)
        command(type="mute", muted=False)
        command(type="insert", id=cartridges["companion"])
        for name, seconds in [
            ("warmup", 15),
            ("idle", 30),
            ("companion", 60),
            ("focus", 60),
            ("music", 60),
            ("muted", 30),
        ]:
            if name in cartridges:
                command(type="insert", id=cartridges[name])
            if name == "muted":
                command(type="mute", muted=True)
            begin = time.monotonic()
            print("Measuring", name, seconds, "seconds", flush=True)
            while time.monotonic() - begin < seconds:
                if (
                    run(
                        "systemctl", "--user", "show", unit, "-p", "SubState", "--value"
                    )
                    != "running"
                ):
                    raise RuntimeError("Native renderer exited early")
                if name in cartridges and request("/api/state")["state"] == "idle":
                    command(
                        type="utterance",
                        text="Benchmark the robot face. This is a simulated conversation.",
                    )
                time.sleep(0.5)
            report["phases"].append({"name": name, "seconds": time.monotonic() - begin})
        report["status"] = "completed"
    except Exception as exc:
        report["error"] = str(exc)
    finally:
        errors = []

        def cleanup(name, action):
            try:
                action()
            except Exception as exc:
                errors.append(name + ": " + str(exc))

        if cg:
            for key in ("memory.peak", "memory.events", "cpu.stat"):
                cleanup(
                    key, lambda key=key: report.update({key: (cg / key).read_text()})
                )
        if started:
            cleanup(
                "journal",
                lambda: (out / "renderer.log").write_text(
                    run("journalctl", "--user", "-u", unit, "--no-pager", check=False)
                ),
            )
            cleanup("stop", lambda: run("systemctl", "--user", "stop", unit))
        if changed:
            cleanup("mute", lambda: command(type="mute", muted=True))
            cleanup(
                "cartridge",
                lambda: (
                    command(type="insert", id=initial["activeCartridge"])
                    if initial["activeCartridge"]
                    else command(type="eject")
                ),
            )
            cleanup(
                "hub",
                lambda: command(
                    type="hub", connected=initial["devices"]["hub"]["connected"]
                ),
            )
            cleanup(
                "mute restore",
                lambda: command(type="mute", muted=initial["state"] == "muted"),
            )
            if initial["musicPlaying"]:
                cleanup("music", lambda: command(type="music", playing=True))
        if active:
            cleanup(
                "kiosk",
                lambda: run(
                    "systemctl", "--user", "start", "wooden-robot-kiosk.service"
                ),
            )
        report["cleanup_errors"] = errors
        counts = dict(
            line.split() for line in report.get("memory.events", "").splitlines()
        )
        report["missing_workload"] = ["frame report unavailable"]
        try:
            report["missing_workload"] = missing_workload(
                json.loads((out / "frames.json").read_text())
            )
        except (OSError, ValueError, TypeError, AttributeError) as exc:
            report["frame_report_error"] = str(exc)
        if report["status"] == "completed" and report["missing_workload"]:
            report["status"] = "incomplete_workload"
        report["clean_survival"] = (
            report["status"] == "completed"
            and counts.get("oom_kill") == "0"
            and not errors
            and (out / "frames.json").exists()
        )
        (out / "summary.json").write_text(json.dumps(report, indent=2) + "\n")
        lock.close()
        lock_path.unlink()
        print(out, flush=True)
    return 0 if report["clean_survival"] else 1


if __name__ == "__main__":
    sys.exit(main())
