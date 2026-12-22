"""Send a local Blender Python script to the running Blender MCP addon on localhost:9876."""
import json
import socket
import sys
from pathlib import Path


def send_script(script_path: str, host: str = "127.0.0.1", port: int = 9876) -> None:
    code = Path(script_path).read_text(encoding="utf-8")
    payload = json.dumps({"type": "execute_code", "params": {"code": code}}).encode("utf-8")

    with socket.create_connection((host, port), timeout=60) as sock:
        sock.sendall(payload)
        chunks = []
        while True:
            chunk = sock.recv(65536)
            if not chunk:
                break
            chunks.append(chunk)
            try:
                response = json.loads(b"".join(chunks).decode("utf-8"))
                break
            except json.JSONDecodeError:
                continue

    print(json.dumps(response, indent=2))
    if response.get("status") != "success":
        sys.exit(1)


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python send_to_blender.py <path-to-script.py>")
        sys.exit(1)
    send_script(sys.argv[1])
