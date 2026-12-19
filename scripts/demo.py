"""Submit three benchmark cases to the local stack, then open the web UI."""

import os
import webbrowser
from pathlib import Path

from clustermedic.cli import main

for line in (Path(__file__).resolve().parents[1] / ".env").read_text(encoding="utf-8").splitlines():
    name, _, value = line.partition("=")
    if name == "CLUSTERMEDIC_API_KEY":
        os.environ.setdefault(name, value.strip("'"))
main(["demo"])
print("\nWeb UI: http://localhost:8080   Sign in with CLUSTERMEDIC_API_KEY from .env")
print("Traces and dashboard: http://localhost:3001")
if os.environ.get("CLUSTERMEDIC_NO_BROWSER") != "1":
    webbrowser.open("http://localhost:8080")
