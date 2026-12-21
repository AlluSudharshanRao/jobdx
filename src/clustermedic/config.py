"""Application configuration: YAML for behaviour, environment variables for secrets."""

from __future__ import annotations

import hashlib
import json
import os
import re
from pathlib import Path
from typing import Any, Literal

import yaml
from pydantic import BaseModel, ConfigDict, Field

from clustermedic.schemas import FORMS

ROOT = Path(os.environ.get("CLUSTERMEDIC_ROOT", Path(__file__).resolve().parents[2]))


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class BudgetLimits(Strict):
    max_tool_calls: int = 40
    max_llm_calls: int = 25
    max_tokens: int = 200_000
    wall_clock_s: float = 300.0
    agent_tool_calls: int = 8
    agent_timeout_s: float = 60.0
    agent_turns: int = 3
    llm_reserve: int = 3  # calls kept back so synthesis can still run after a long investigation


class BackendConfig(Strict):
    base_url: str
    api_key_env: str | None = None
    kind: Literal["vllm", "hosted", "mock"] = "vllm"
    max_concurrency: int = 16
    timeout_s: float = 60.0
    gpu_hourly_usd: float | None = None  # self-served: cost is attributed GPU time
    usd_per_mtok_in: float | None = None  # hosted: cost is the token price
    usd_per_mtok_out: float | None = None
    energy_url: str | None = None  # node agent serving the NVML energy counter
    strict_schema: bool = True


class ModelConfig(Strict):
    backend: str
    model_id: str
    revision: str | None = None


class GatewayConfig(Strict):
    backends: dict[str, BackendConfig]
    models: dict[str, ModelConfig]
    routes: dict[str, str]  # agent role -> model alias; "default" is required
    fallback: str | None = None  # model alias used when a backend is down
    max_attempts: int = 3
    backoff_base_s: float = 0.5
    max_output_tokens: int = 1200
    temperature: float = 0.0
    seed: int = 7
    cache: Literal["off", "read_write", "replay_only"] = "off"


class PipelineConfig(Strict):
    mode: Literal["multi", "single"] = "multi"
    verifier: bool = True
    knowledge: bool = True
    second_look: bool = True  # accept a doubted diagnosis when a second round confirms it
    blind_check: bool = False  # a reader who does not know the diagnosis must name the same category
    max_investigation_loops: int = 2
    max_rejects: int = 2


class ActionPolicy(Strict):
    high_risk: Literal["disabled", "two_approvals"] = "disabled"


class AppConfig(Strict):
    gateway: GatewayConfig
    budgets: BudgetLimits = Field(default_factory=BudgetLimits)
    pipeline: PipelineConfig = Field(default_factory=PipelineConfig)
    actions: ActionPolicy = Field(default_factory=ActionPolicy)
    prompts_version: str = "v3"
    prompt_overrides: dict[str, str] = Field(default_factory=dict)  # prompt name -> version, for experiments
    label: str = ""  # names a difference the config cannot express, such as a server flag
    tool_timeout_s: float = 10.0
    mcp_servers: dict[str, str] = Field(default_factory=dict)  # name -> URL; empty = in-process fakes
    worker_concurrency: int = 2
    queue_high_watermark: int = 200

    def config_hash(self) -> str:
        """Hash of everything that can change a result. Deployment URLs are excluded."""
        data = self.model_dump(mode="json", exclude={"mcp_servers", "worker_concurrency"})
        for backend in data["gateway"]["backends"].values():
            # Addresses, and the price, which changes cost and nothing else.
            for key in ("base_url", "api_key_env", "energy_url", "gpu_hourly_usd"):
                backend.pop(key, None)
        data["prompts"] = prompt_hashes(self.prompts_version)
        for name, version in self.prompt_overrides.items():
            data["prompts"][f"override:{name}"] = prompt_hashes(version)[f"{name}.{version}.md"]
        return hashlib.sha256(json.dumps(data, sort_keys=True).encode()).hexdigest()[:12]


_VARIABLE = re.compile(r"\$\{(\w+):-([^}]*)\}")


def _read_yaml(path: Path) -> dict[str, Any]:
    """``${NAME:-default}`` takes the environment variable, so that a job can move a server to a free port."""
    text = _VARIABLE.sub(lambda m: os.environ.get(m[1]) or m[2], path.read_text(encoding="utf-8"))
    data: dict[str, Any] = yaml.safe_load(text)
    return data


def load_config(path: str | Path | None = None, overrides: dict[str, Any] | None = None) -> AppConfig:
    path = Path(path or os.environ.get("CLUSTERMEDIC_CONFIG", ROOT / "configs" / "app.yaml"))
    data = _read_yaml(path)
    base = data.pop("extends", None)
    if base:
        data = _merge(_read_yaml(path.parent / base), data)
    return AppConfig.model_validate(_merge(data, overrides or {}))


def _merge(base: dict[str, Any], over: dict[str, Any]) -> dict[str, Any]:
    out = dict(base)
    for key, value in over.items():
        if isinstance(value, dict) and isinstance(out.get(key), dict):
            out[key] = _merge(out[key], value)
        else:
            out[key] = value
    return out


def load_prompt(role: str, version: str, overrides: dict[str, str] | None = None) -> str:
    folder = ROOT / "prompts"
    own = (overrides or {}).get(role, version)
    shared = (folder / f"_shared.{version}.md").read_text(encoding="utf-8")
    return shared + "\n" + (folder / f"{role}.{own}.md").read_text(encoding="utf-8")


def prompt_hashes(version: str) -> dict[str, str]:
    """Everything that a model is told: the prompt files, and the forms that are added to them."""
    texts = {f.name: f.read_text(encoding="utf-8") for f in sorted((ROOT / "prompts").glob(f"*.{version}.md"))}
    texts |= {f"form:{form.__name__}": form.instructions() for form in FORMS}
    return {name: hashlib.sha256(text.encode()).hexdigest()[:12] for name, text in texts.items()}
