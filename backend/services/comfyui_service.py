"""ComfyUI API 클라이언트 (agents.md 7번: 생성 엔진도 API로만 접근)."""
from __future__ import annotations

import os
import time
import uuid
from typing import ClassVar

import httpx


def _workflows_dir() -> str:
    return os.environ.get("COMFYUI_WORKFLOWS_DIR", "").strip() or os.path.join(
        os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "workflows")


def _load_workflow_file(name: str) -> dict:
    import json
    from pathlib import Path
    p = Path(_workflows_dir()) / f"{name}.json"
    if p.is_file():
        return json.loads(p.read_text(encoding="utf-8"))
    raise FileNotFoundError(f"워크플로 파일 {p} 이(가) 없습니다.")


class ComfyUIService:
    """ComfyUI /prompt 제출 + /history 폴링. 워크플로: env > workflows/{kind}.json."""

    def __init__(self, base_url: str | None = None, timeout: float = 60.0):
        self.base_url = (base_url or os.getenv("COMFYUI_BASE_URL", "http://127.0.0.1:8188")).rstrip("/")
        self.timeout = timeout

    # kind → 워크플로 파일명 (env가 없으면 workflows/{name}.json 로드)
    _WORKFLOW_FILE: ClassVar[dict[str, str]] = {"image": "image", "video": "wan_i2v"}

    def _workflow(self, kind: str) -> dict:
        import json
        env_key = f"COMFYUI_WORKFLOW_{kind.upper()}"
        raw = os.getenv(env_key)
        if raw:
            return json.loads(raw)
        name = self._WORKFLOW_FILE.get(kind, kind)
        return _load_workflow_file(name)

    def _inject(self, wf: dict, kind: str, prompt_text: str, negative_prompt: str,
                width: int, height: int, seed: int | None, image_url: str | None = None) -> None:
        for node in wf.values():
            cls = node.get("class_type", "")
            if "Text" in cls or "Prompt" in cls:
                params = node.setdefault("inputs", {})
                if kind == "video":
                    params["prompt"] = prompt_text
                else:
                    for key in ("text", "prompt"):
                        if key in params:
                            params[key] = prompt_text
            if "Negative" in cls and negative_prompt:
                node.setdefault("inputs", {})["text"] = negative_prompt
        for node in wf.values():
            params = node.get("inputs", {})
            if width and "width" in params:
                params["width"] = width
            if height and "height" in params:
                params["height"] = height
            if seed is not None and ("seed" in params or "noise_seed" in params):
                for k in ("seed", "noise_seed"):
                    if k in params:
                        params[k] = seed
        # I2V: 입력 이미지 URL을 LoadImage 노드에 주입
        if image_url:
            for node in wf.values():
                if "LoadImage" in node.get("class_type", ""):
                    node.setdefault("inputs", {})["image"] = image_url

    def generate(self, kind: str, prompt_text: str, negative_prompt: str = "",
                 width: int = 1024, height: int = 576, seed: int | None = None,
                 image_url: str | None = None) -> dict:
        """워크플로에 프롬프트(·입력 이미지)를 주입해 이미지/영상 생성. 결과 파일 경로 목록 반환.
        image_url: I2V(영상) 생성 시 사용할 입력 이미지 URL."""
        wf = self._workflow(kind)
        self._inject(wf, kind, prompt_text, negative_prompt, width, height, seed, image_url)
        resp = httpx.post(f"{self.base_url}/prompt",
                          json={"prompt": wf, "client_id": "aidramaagent"},
                          timeout=self.timeout)
        resp.raise_for_status()
        prompt_id = resp.json().get("prompt_id", str(uuid.uuid4()))
        history = self._wait_history(prompt_id)
        files: list[str] = []
        for node_out in history.get("outputs", {}).values():
            for item in node_out.get("images", []) + node_out.get("gifs", []) + node_out.get("videos", []):
                files.append(self._file_url(item["subfolder"], item["type"], item["filename"]))
        return {"prompt_id": prompt_id, "files": files}

    def _wait_history(self, prompt_id: str, max_wait: int = 1800) -> dict:
        deadline = time.time() + max_wait
        while time.time() < deadline:
            resp = httpx.get(f"{self.base_url}/history/{prompt_id}", timeout=self.timeout)
            resp.raise_for_status()
            hist = resp.json()
            if prompt_id in hist:
                return hist[prompt_id]
            time.sleep(3)
        raise TimeoutError(f"ComfyUI 작업 {prompt_id} 시간 초과")

    def _file_url(self, subfolder: str, ftype: str, filename: str) -> str:
        from urllib.parse import quote
        return (f"{self.base_url}/view?filename={quote(filename)}"
                f"&subfolder={quote(subfolder)}&type={ftype}")