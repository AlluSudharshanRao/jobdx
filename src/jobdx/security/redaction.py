"""Strip secrets and personal data from tool output before a model or the database sees it."""

from __future__ import annotations

import ipaddress
import re
from collections.abc import Callable

_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    (
        "PRIVATE_KEY",
        re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----(?:.*?-----END [A-Z ]*PRIVATE KEY-----)?", re.S),
    ),
    ("JWT", re.compile(r"\beyJ[\w-]{8,}\.[\w-]{8,}\.[\w-]+")),
    (
        "TOKEN",
        re.compile(r"\b(?:hf_|ghp_|gho_|ghs_|github_pat_|glpat-|xox[abprs]-|sk-|sk_live_|wandb_v1_)[\w-]{10,}"),
    ),
    ("AWS_KEY", re.compile(r"\b(?:AKIA|ASIA)[0-9A-Z]{16}\b")),
    ("EMAIL", re.compile(r"\b[\w.+-]+@[\w-]+(?:\.[\w-]+)*\.[A-Za-z]{2,}\b")),
]
_URL_CREDS = re.compile(r"(\b[a-z][a-z0-9+.-]*://)[^/\s:@]+:[^/\s@]+@", re.I)
_BEARER = re.compile(r"(?i)\b(bearer|basic)\s+[A-Za-z0-9._~+/=-]{12,}")
# KEY=value / "key": "value" where the key name looks secret. Counters like max_tokens must survive,
# so "token" only matches as the last word of the key.
_ASSIGN = re.compile(
    r"(?i)([\"']?\b[\w.-]*(?:password|passwd|secret|api[_-]?key|access[_-]?key|(?<!max_)token)[\"']?\s*[=:]\s*)"
    r"([\"']?)([^\s\"',;]{4,})\2"
)
_IPV4 = re.compile(r"(?<![\w.])(\d{1,3}(?:\.\d{1,3}){3})(?![\w.]*\d)")
_IPV6 = re.compile(
    r"(?<![\w:])((?:[0-9a-fA-F]{1,4}:){2,7}[0-9a-fA-F]{0,4}|(?:[0-9a-fA-F]{1,4}:)*:(?::?[0-9a-fA-F]{1,4})+)(?![\w:])"
)


# NVIDIA libraries use four-part versions (cuDNN 9.1.0.70) that look exactly like IPv4 addresses, and
# they are key evidence for version mismatches. Keep one that directly follows a library's name.
_VERSION_OF = re.compile(
    r"(?i)(?:cudnn|cublas|cufft|cusolver|cusparse|cupti|cuda|nccl|nvjpeg|nvidia|tensorrt|driver|version)"
    r"[a-z0-9-]*[\"']?[\s=:(v]{1,4}$"
)


def _ip(match: re.Match[str]) -> str:
    text = match.group(1)
    if _VERSION_OF.search(match.string[max(0, match.start() - 40) : match.start()]):
        return text
    try:
        addr = ipaddress.ip_address(text)
    except ValueError:
        return text
    # Loopback and wildcard addresses are useful for diagnosis and identify nobody.
    return text if addr.is_loopback or addr.is_unspecified else "[REDACTED:IP]"


def _const(label: str) -> Callable[[re.Match[str]], str]:
    return lambda _m: f"[REDACTED:{label}]"


def redact(text: str) -> str:
    for label, pattern in _PATTERNS:
        text = pattern.sub(_const(label), text)
    text = _URL_CREDS.sub(r"\1[REDACTED:CREDS]@", text)
    text = _BEARER.sub(r"\1 [REDACTED:TOKEN]", text)
    text = _ASSIGN.sub(lambda m: f"{m.group(1)}{m.group(2)}[REDACTED:SECRET]{m.group(2)}", text)
    text = _IPV4.sub(_ip, text)
    return _IPV6.sub(_ip, text)
