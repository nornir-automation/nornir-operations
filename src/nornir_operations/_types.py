"""Annotated types that enforce the rules for every output model.

See the section "Rules for every output model" of ``docs/design/getter-operations.md``.
The models reject a value that breaks a rule, and never convert it.
"""

from __future__ import annotations

from typing import Annotated

from pydantic import AfterValidator, Field, StringConstraints


def _reject_blank(value: str) -> str:
    """Reject an empty or blank string.

    Returns:
        The value, unchanged.

    Raises:
        ValueError: The value is empty or contains only whitespace.

    """
    if not value.strip():
        msg = "must not be empty or blank"
        raise ValueError(msg)
    return value


Text = Annotated[str, AfterValidator(_reject_blank)]
"""A text that is not empty or blank. A text that is not reported is ``None``, never ``""``."""

MacAddress = Annotated[str, StringConstraints(pattern=r"^[0-9A-F]{2}(:[0-9A-F]{2}){5}$")]
"""A MAC address in the format ``FA:16:3E:57:33:61``: upper case, colon-separated."""

Percent = Annotated[float, Field(ge=0, le=100)]
"""A percentage, from 0 to 100."""
