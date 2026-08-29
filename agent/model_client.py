"""Model client for the course generator.

Two modes, one interface:

  live    - calls the Anthropic Messages API and records every response into
            agent/cache/ as it goes.
  replay  - serves those recorded responses back, keyed by a hash of the exact
            request. No network, no API key, no cost.

The whole point is that `replay` is not a mock. It is the transcript of the
run that actually produced course/ and build/, so a reviewer can re-run the
generator offline and get the same artifacts byte for byte.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

AGENT_DIR = Path(__file__).resolve().parent
CACHE_DIR = AGENT_DIR / "cache"
RUN_LOG = AGENT_DIR / "run_log.jsonl"


class MissingCacheEntry(RuntimeError):
    """Replay mode was asked for a request that was never recorded."""


@dataclass
class Request:
    stage: str
    label: str
    system: str
    prompt: str
    model: str
    effort: str = "high"
    max_tokens: int = 16000

    def fingerprint(self) -> str:
        """Content hash of everything that could change the response."""
        payload = json.dumps(
            {
                "model": self.model,
                "system": self.system,
                "prompt": self.prompt,
                "effort": self.effort,
                "max_tokens": self.max_tokens,
            },
            sort_keys=True,
            ensure_ascii=False,
        )
        return hashlib.sha256(payload.encode("utf-8")).hexdigest()

    def cache_path(self) -> Path:
        slug = re.sub(r"[^a-z0-9]+", "-", self.label.lower()).strip("-")[:48]
        return CACHE_DIR / f"{self.stage}__{slug}__{self.fingerprint()[:12]}.json"


@dataclass
class Response:
    text: str
    cache_hit: bool
    usage: dict[str, int] = field(default_factory=dict)


class ModelClient:
    def __init__(self, mode: str, model: str, log: bool = True) -> None:
        self.mode = mode
        self.model = model
        self.log = log
        self.calls = 0
        CACHE_DIR.mkdir(parents=True, exist_ok=True)

    # -- public ---------------------------------------------------------
    def complete(self, req: Request) -> Response:
        path = req.cache_path()
        started = time.time()
        record = json.loads(path.read_text(encoding="utf-8")) if path.exists() else None
        if record is not None and record.get("completion"):
            resp = Response(record["completion"], True, record.get("usage", {}))
        elif self.mode == "live":
            resp = self._live(req)
            path.write_text(
                json.dumps(
                    {
                        "stage": req.stage,
                        "label": req.label,
                        "model": req.model,
                        "effort": req.effort,
                        "max_tokens": req.max_tokens,
                        "system": req.system,
                        "prompt": req.prompt,
                        "completion": resp.text,
                        "usage": resp.usage,
                        "recorded_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                    },
                    indent=2,
                    ensure_ascii=False,
                ),
                encoding="utf-8",
                newline="\n",
            )
        else:
            self._write_stub(req, path)
            raise MissingCacheEntry(
                f"No recorded response for stage={req.stage!r} label={req.label!r}.\n"
                f"  expected: {path}\n"
                f"  A stub holding the exact request was written there.\n"
                f"  Re-run with AGENT_MODE=live and ANTHROPIC_API_KEY set to record it."
            )

        self.calls += 1
        if self.log:
            self._append_log(req, resp, time.time() - started)
        return resp

    # -- internals ------------------------------------------------------
    def _write_stub(self, req: Request, path: Path) -> None:
        """Park the exact request on disk so the missing turn can be recorded."""
        if path.exists():
            return
        path.write_text(
            json.dumps(
                {
                    "stage": req.stage,
                    "label": req.label,
                    "model": req.model,
                    "effort": req.effort,
                    "max_tokens": req.max_tokens,
                    "system": req.system,
                    "prompt": req.prompt,
                    "completion": None,
                    "usage": {},
                    "recorded_at": None,
                },
                indent=2,
                ensure_ascii=False,
            ),
            encoding="utf-8",
            newline="\n",
        )

    def _live(self, req: Request) -> Response:
        try:
            import anthropic  # imported lazily so replay works without the SDK
        except ImportError as exc:  # pragma: no cover - live path
            raise RuntimeError(
                "live mode needs the anthropic SDK: pip install anthropic"
            ) from exc

        client = anthropic.Anthropic(api_key=os.environ["ANTHROPIC_API_KEY"])
        # No temperature: sampling parameters are rejected on Claude Opus 5.
        # Determinism here comes from the cache, not from temperature=0.
        msg = client.beta.messages.create(
            model=req.model,
            max_tokens=req.max_tokens,
            system=req.system,
            messages=[{"role": "user", "content": req.prompt}],
            output_config={"effort": req.effort},
            thinking={"type": "adaptive"},
            betas=["server-side-fallback-2026-07-01"],
            fallbacks="default",
        )
        if msg.stop_reason == "refusal":
            raise RuntimeError(
                f"model refused stage={req.stage} label={req.label}: "
                f"{getattr(msg.stop_details, 'category', None)}"
            )
        text = "".join(block.text for block in msg.content if block.type == "text")
        usage = {
            "input_tokens": msg.usage.input_tokens,
            "output_tokens": msg.usage.output_tokens,
        }
        return Response(text, False, usage)

    def _append_log(self, req: Request, resp: Response, seconds: float) -> None:
        entry = {
            "ts": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "stage": req.stage,
            "label": req.label,
            "model": req.model,
            "effort": req.effort,
            "fingerprint": req.fingerprint()[:12],
            "cache_hit": resp.cache_hit,
            "prompt_chars": len(req.prompt),
            "completion_chars": len(resp.text),
            "usage": resp.usage,
            "seconds": round(seconds, 3),
        }
        with RUN_LOG.open("a", encoding="utf-8", newline="\n") as fh:
            fh.write(json.dumps(entry, ensure_ascii=False) + "\n")


def build_client(config: dict[str, Any]) -> ModelClient:
    mode = os.environ.get("AGENT_MODE", config.get("mode", "replay")).lower()
    if mode == "live" and not os.environ.get("ANTHROPIC_API_KEY"):
        raise RuntimeError("AGENT_MODE=live requires ANTHROPIC_API_KEY")
    return ModelClient(mode=mode, model=config["model"])
