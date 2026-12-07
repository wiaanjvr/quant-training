"""Run the game server (:8765) and the client (:5173) together. Ctrl+C stops both.

    cd backend && uv run python ../tools/dev.py          (dev.cmd does this on Windows)

Works on every platform. It exists mainly for Windows, where a shell script cannot start two programs, wait
on them and then stop each one's whole tree of child processes (``npm`` starts ``node``, ``uv`` starts
``uvicorn``). Set QUANTUM_DEBUG=1 to add the developer tools to the pause menu.
"""

from __future__ import annotations

import os
import socket
import subprocess
import sys
import time
from pathlib import Path

import psutil

ROOT = Path(__file__).resolve().parent.parent
PORTS = {"the game server": 8765, "the client": 5173}


def in_use(port: int) -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
        probe.settimeout(0.3)
        return probe.connect_ex(("127.0.0.1", port)) == 0


def stop(process: subprocess.Popen) -> None:
    """Stop a process and everything it started."""
    try:
        root = psutil.Process(process.pid)
        tree = [*root.children(recursive=True), root]
    except psutil.Error:
        return
    for victim in tree:
        try:
            victim.terminate()
        except psutil.Error:
            pass
    _, alive = psutil.wait_procs(tree, timeout=3)
    for victim in alive:
        try:
            victim.kill()
        except psutil.Error:
            pass


def main() -> int:
    for what, port in PORTS.items():
        if in_use(port):
            print(f"Port {port} ({what}) is already in use: the game may already be running. Open http://localhost:5173")
            print("Close the window that is running it, or stop the process that holds the port.")
            return 1

    env = {**os.environ, "QUANTUM_DEBUG": os.environ.get("QUANTUM_DEBUG", "0")}
    npm = "npm.cmd" if os.name == "nt" else "npm"
    server = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", "8765"],
        cwd=ROOT / "backend",
        env=env,
    )
    client = subprocess.Popen([npm, "run", "dev"], cwd=ROOT / "frontend", env=env)
    code = 0
    try:
        while server.poll() is None and client.poll() is None:
            time.sleep(0.5)
        which = "The game server" if server.poll() is not None else "The client"
        print(f"{which} stopped on its own; shutting down.")
        code = 1
    except KeyboardInterrupt:
        pass
    finally:
        stop(client)
        stop(server)
    return code


if __name__ == "__main__":
    raise SystemExit(main())
