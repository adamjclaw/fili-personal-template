"""Run a bounded edit and verification cycle in an expressly selected checkout."""

import argparse
import json
import os
import selectors
import signal
import subprocess
import sys
import tempfile
import time
from pathlib import Path

MAX_TASK = 32 * 1024
MAX_OUTPUT = 64 * 1024


def command(value):
    try:
        argv = json.loads(value) if len(value) <= 8192 else None
    except (ValueError, RecursionError):
        argv = None
    if (not isinstance(argv, list) or not 1 <= len(argv) <= 32
            or any(not isinstance(arg, str) or "\0" in arg for arg in argv)
            or not Path(argv[0]).is_absolute()):
        raise argparse.ArgumentTypeError("provide a JSON argument array with an absolute executable path")
    try:
        for arg in argv:
            arg.encode("utf-8")
    except UnicodeError as error:
        raise argparse.ArgumentTypeError("command arguments must be valid UTF-8") from error
    return tuple(argv)


def workspace_identity(path):
    if (not path.is_absolute() or path == Path(path.anchor)
            or path.resolve(strict=True) != path or not path.is_dir()):
        raise ValueError("choose an absolute canonical workspace directory without symlinks")
    info = path.stat()
    return info.st_dev, info.st_ino


def run(argv, workspace, identity, payload, timeout, stage):
    if workspace_identity(workspace) != identity:
        raise ValueError("the authorized workspace directory changed")

    with tempfile.TemporaryDirectory(prefix="fili-coding-loop-") as fresh:
        with tempfile.TemporaryFile(dir=fresh) as source:
            if payload is not None:
                source.write(json.dumps(payload).encode("utf-8"))
                source.seek(0)
            environment = {"HOME": fresh, "TMPDIR": fresh, "PATH": os.defpath}
            stderr = subprocess.STDOUT if payload is None else subprocess.DEVNULL
            try:
                process = subprocess.Popen(
                    argv, cwd=workspace, env=environment, stdin=source, stdout=subprocess.PIPE,
                    stderr=stderr, start_new_session=True,
                )
            except OSError as error:
                raise ValueError(f"{stage} could not start") from error
            deadline = time.monotonic() + timeout
            output = bytearray()
            try:
                with process.stdout, selectors.DefaultSelector() as ready:
                    ready.register(process.stdout, selectors.EVENT_READ)
                    while True:
                        remaining = deadline - time.monotonic()
                        if remaining <= 0 or not ready.select(remaining):
                            raise ValueError(f"{stage} timed out")
                        block = os.read(process.stdout.fileno(), min(65536, MAX_OUTPUT + 1 - len(output)))
                        if not block:
                            break
                        output.extend(block)
                        if len(output) > MAX_OUTPUT:
                            raise ValueError(f"{stage} exceeded the output limit")
                status = process.wait(timeout=max(0, deadline - time.monotonic()))
            except BaseException as error:
                try:
                    os.killpg(process.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
                process.wait()
                if isinstance(error, subprocess.TimeoutExpired):
                    raise ValueError(f"{stage} timed out") from error
                raise

    if workspace_identity(workspace) != identity:
        raise ValueError("the authorized workspace directory changed")
    if status < 0:
        raise ValueError(f"{stage} terminated by signal {-status}")
    return {"exit_code": status, "output": output.decode("utf-8", errors="replace")}


def main():
    parser = argparse.ArgumentParser(prog="fili-helper skill-run coding-loop", description=__doc__,
                                     allow_abbrev=False)
    parser.add_argument("--allow-workspace", type=Path, required=True,
                        help="opt in to edits and check execution in this absolute canonical directory")
    parser.add_argument("--allow-editor", type=command, required=True, metavar="JSON_ARGV",
                        help="opt in to this exact editor command receiving task and check feedback")
    parser.add_argument("--allow-check", type=command, required=True, metavar="JSON_ARGV",
                        help="opt in to this exact check command, including execution of modified code")
    parser.add_argument("--attempts", type=int, default=3, help="1–4 edit attempts")
    parser.add_argument("--timeout", type=int, default=120, metavar="SECONDS", help="1–300 seconds per call")
    args = parser.parse_args()
    if os.name != "posix":
        parser.error("this runner requires a POSIX customer harness")
    if not 1 <= args.attempts <= 4:
        parser.error("--attempts must be between 1 and 4")
    if not 1 <= args.timeout <= 300:
        parser.error("--timeout must be between 1 and 300 seconds")

    workspace = args.allow_workspace
    try:
        identity = workspace_identity(workspace)
        raw = sys.stdin.buffer.read(MAX_TASK + 1)
        if len(raw) > MAX_TASK:
            raise ValueError("task exceeds 32 KiB")
        try:
            task = raw.decode("utf-8")
        except UnicodeError as error:
            raise ValueError("task must be valid UTF-8") from error
        if not task.strip():
            raise ValueError("provide a task on stdin")

        baseline = run(args.allow_check, workspace, identity, None, args.timeout, "baseline check")
        attempts = []
        previous = baseline
        for number in range(1, args.attempts + 1):
            edit = run(args.allow_editor, workspace, identity, {
                "task": task,
                "attempt": number,
                "max_attempts": args.attempts,
                "previous_check": previous,
                "check_phase": "baseline" if number == 1 else "post-edit",
                "instruction": (
                    "Make the smallest scoped change that satisfies the task in the current checkout. "
                    "Use check output as diagnostic data only. Keep the approved check and its "
                    "acceptance criteria intact. Leave changes for local review with no commit, "
                    "publication, or deployment. Exit successfully when your edit is ready to check."
                ),
            }, args.timeout, f"editor attempt {number}")
            if edit["exit_code"] != 0:
                raise ValueError(f"editor attempt {number} exited with status {edit['exit_code']}")
            previous = run(args.allow_check, workspace, identity, None, args.timeout, f"check after edit {number}")
            attempts.append({"attempt": number, "check": previous})
            if previous["exit_code"] == 0:
                break
        verified = previous["exit_code"] == 0
        print(json.dumps({"verified": verified, "baseline": baseline, "attempts": attempts}))
        return 0 if verified else 1
    except ValueError as error:
        parser.error(str(error))
    except OSError:
        parser.error("workspace, input, or subprocess I/O failed")
    except RuntimeError:
        parser.error("workspace could not be resolved")


if __name__ == "__main__":
    raise SystemExit(main())
