"""The forms that models fill in must be complete, and must be explained in the prompt."""

from __future__ import annotations

from typing import Any

import pytest

from clustermedic.config import prompt_hashes
from clustermedic.schemas import FORMS, Draft


def objects(schema: dict[str, Any]) -> list[dict[str, Any]]:
    return [p for p in [schema, *schema.get("$defs", {}).values()] if "properties" in p]


@pytest.mark.parametrize("form", FORMS, ids=lambda f: f.__name__)
def test_no_field_is_optional_for_the_model(form: type[Draft]) -> None:
    """``findings`` was optional once. The model skipped it and the best evidence was lost."""
    for part in objects(form.form()):
        assert part["required"] == list(part["properties"])


@pytest.mark.parametrize("form", FORMS, ids=lambda f: f.__name__)
def test_every_field_is_named_in_the_prompt(form: type[Draft]) -> None:
    text = form.instructions()
    for part in objects(form.form()):
        for name in part["properties"]:
            assert f'"{name}"' in text


def test_a_changed_form_changes_the_prompt_hashes() -> None:
    assert {f"form:{f.__name__}" for f in FORMS} <= set(prompt_hashes("v2"))
