"""ComfyUI API 클라이언트 (agents.md 7번: 생성 엔진도 API로만 접근)."""
from __future__ import annotations

import os
import time
import uuid

import httpx


class ComfyUIService:
    """ComfyUI /prompt 제출 + /history 폴링. 워크플로 JSON은 env에서 지정."""

    def __init__(self, base_url: str | None = None, timeout: float = 60.0):
        self.base_url = (base_url or os.getenv("COMFYUI_BASE_URL", "http://127.0.0.1:8188")).rstrip("/")
        self.timeout = timeout

    def _workflow(self, kind: str) -> dict:
        import json
        env_key = f"COMFYUI_WORKFLOW_{kind.upper()}"
        raw = os.getenv(env_key)
        if not raw:
            raise RuntimeError(f"{env_key} 환경변수(워크플로 JSON)가 설정되어 있지 않습니다.")
        return json.loads(raw)

    def generate(self, kind: str, prompt_text: str, negative_prompt: str = "",
                 width: int = 1024, height: int = 576, seed: int | None = None) -> dict:
        """워크플로에 프롬프트를 주입해 이미지/영상 생성. 결과 파일 경로 목록 반환."""
        wf = self._workflow(kind)
        # 워크플로 내 텍스트 노드(클래스명 TextMultiline 등)에 프롬프트 삽입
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
        # 해상도/시드 주입 (있을 때만)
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
        prompt_id = str(uuid.uuid4())
        resp = httpx.post(f"{self.base_url}/prompt",
                          json={"prompt": wf, "client_id": "aidramaagent"},
                          timeout=self.timeout)
        resp.raise_for_status()
        history = self._wait_history(prompt_id)
        files: list[str] = []
        for node_out in history.get("outputs", {}).values():
            for item in node_out.get("images", []) + node_out.get("gifs", []):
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
