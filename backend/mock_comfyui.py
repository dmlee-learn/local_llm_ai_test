"""Mock ComfyUI 서버 — I2V 플로우 검증용.

- POST /prompt → 즉시 200 {"prompt_id": "..."}
- GET /history/{prompt_id} → 2회 후 completed + outputs(images/videos) 반환
- GET /view → 실제 이미지/영상 파일 서빙 (PNG/MP4)

실행:
    python backend/mock_comfyui.py
    # 포트 8188, 백엔드 env: COMFYUI_BASE_URL=http://127.0.0.1:8188
"""
from __future__ import annotations

import json
import struct
import zlib
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs, urlparse

HISTORY: dict[str, dict] = {}
POLL_COUNT: dict[str, int] = {}


def make_png(width: int = 32, height: int = 32, color: tuple = (255, 0, 0)) -> bytes:
    """단일색 PNG 생성."""
    def chunk(ctype: bytes, data: bytes) -> bytes:
        return struct.pack(">I", len(data)) + ctype + data + struct.pack(">I", zlib.crc32(ctype + data) & 0xFFFFFFFF)

    sig = b"\x89PNG\r\n\x1a\n"
    ihdr = chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0))
    raw = b"".join(bytes(color) * width for _ in range(height))
    idat = chunk(b"IDAT", zlib.compress(raw))
    iend = chunk(b"IEND", b"")
    return sig + ihdr + idat + iend


class MockComfyUI(BaseHTTPRequestHandler):
    def do_POST(self) -> None:
        if self.path == "/prompt":
            body = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))))
            prompt = body.get("prompt", {})
            prompt_id = body.get("prompt_id", "mock-" + str(len(HISTORY)))
            kind = "video" if any("I2V" in str(n.get("class_type", "")) for n in prompt.values()) else "image"
            HISTORY[prompt_id] = {
                "prompt": prompt,
                "status": {"completed": False, "status": "RUNNING"},
            }
            POLL_COUNT[prompt_id] = 0
            self._json(200, {"prompt_id": prompt_id, "kind": kind})
        else:
            self._json(404, {"error": "not found"})

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        if parsed.path.startswith("/history/"):
            prompt_id = parsed.path.split("/")[-1]
            if prompt_id in HISTORY:
                POLL_COUNT[prompt_id] = POLL_COUNT.get(prompt_id, 0) + 1
                kind = "video" if "I2V" in str(HISTORY[prompt_id]["prompt"]) else "image"
                filename = f"mock_{prompt_id}.mp4" if kind == "video" else f"mock_{prompt_id}.png"
                HISTORY[prompt_id]["status"] = {"completed": True, "status": "COMPLETED"}
                HISTORY[prompt_id]["outputs"] = {
                    "3": {"images": [{"subfolder": "", "type": "output", "filename": filename}]},
                }
                self._json(200, {prompt_id: HISTORY[prompt_id]})
            else:
                self._json(404, {})
        elif parsed.path == "/view":
            q = parse_qs(parsed.query)
            filename = q.get("filename", ["mock.png"])[0]
            if filename.endswith(".mp4"):
                data = make_png(16, 16, (0, 128, 255))
                self.send_response(200)
                self.send_header("Content-Type", "video/mp4")
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)
            else:
                data = make_png(32, 32, (0, 255, 0))
                self.send_response(200)
                self.send_header("Content-Type", "image/png")
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)
        else:
            self._json(404, {"error": "not found"})

    def _json(self, code: int, data: dict) -> None:
        body = json.dumps(data).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, fmt: str, *args: object) -> None:
        print(f"[mock-comfyui] {fmt % args}")


if __name__ == "__main__":
    server = HTTPServer(("127.0.0.1", 8188), MockComfyUI)
    print("Mock ComfyUI 서버 실행: http://127.0.0.1:8188")
    server.serve_forever()
