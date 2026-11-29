"""Readers of the ``show`` output shared by the test suite.

The output of ``show`` changes shape over the 3.0.0 series, so the tests read
the delivered messages through these functions instead of indexing the payload
directly. ``shown_messages`` and ``shown_message`` accept the payload of
``cli.main`` or of an MCP call; ``run_show_message`` accepts the result of a
direct call to ``mailquery.search.run_show``.
"""

from __future__ import annotations

from typing import Any


def shown_messages(payload: dict) -> list[dict]:
    """Return the messages of a ``show`` payload, whatever its shape.

    The current shape carries a single ``message`` object; the shape with
    several uids carries a ``messages`` list. The list form wins when both
    keys are present.
    """
    messages = payload.get("messages")
    if messages is not None:
        return list(messages)
    return [payload["message"]]


def shown_message(payload: dict) -> dict:
    """Return the only message of a ``show`` payload.

    Fails when the payload does not carry exactly one message.
    """
    messages = shown_messages(payload)
    if len(messages) != 1:
        raise AssertionError(
            f"expected exactly one message in the show payload, got {len(messages)}"
        )
    return messages[0]


def run_show_message(result: dict) -> dict:
    """Return the message of a ``run_show`` result."""
    return result["message"]


__all__ = ["shown_messages", "shown_message", "run_show_message"]