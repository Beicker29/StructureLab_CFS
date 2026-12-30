"""In-memory execution for the CLI and a future web app. Nothing is written to disk here.

A template is a member plus its `etabs` block (ET-1): the load cases are read from the ETABS workbooks, whose paths
are relative to the template's folder.
"""
from pathlib import Path
from typing import Any

import pydantic

from .engine import run_member
from .errors import ValidationError
from .etabs import load_cases
from .models import MemberInput


def parse_member(payload: dict[str, Any]) -> MemberInput:
    try:
        return MemberInput.model_validate(payload)
    except pydantic.ValidationError as error:
        issues = [{"loc": ".".join(str(p) for p in e["loc"]), "msg": e["msg"]} for e in error.errors()]
        raise ValidationError("invalid member input", details={"issues": issues}) from None


def execute_template(payload: dict[str, Any], folder: Path) -> dict[str, Any]:
    """Validate one template, read its ETABS load cases and return the JSON-ready result.
    Raises CfsDesignError on invalid input."""
    member = parse_member(payload)
    if member.etabs is None:
        raise ValidationError("a template needs the etabs block: the loads come only from ETABS (ET-1)",
                              code="ETABS_TEMPLATE_REQUIRED")
    cases, summary = load_cases(member, folder)
    return run_member(member, cases, summary).model_dump(mode="json")
