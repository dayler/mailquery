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
    """Return the messages of a ``show`` payload.

    A ``show`` response always carries ``messages``; a payload without it is not
    a ``show`` response and fails here instead of being read as one.
    """
    messages = payload.get("messages")
    if messages is None:
        raise AssertionError(f"no messages in the show payload: {sorted(payload)}")
    return list(messages)


def shown_message(payload: dict) -> dict:
    """Return the only message of a successful ``show`` payload.

    Fails when the payload does not carry exactly one message or when the call
    left a uid in ``failed`` or ``not_delivered``.
    """
    messages = shown_messages(payload)
    if len(messages) != 1:
        raise AssertionError(
            f"expected exactly one message in the show payload, got {len(messages)}"
        )
    if payload.get("failed"):
        raise AssertionError(f"unexpected failures: {payload['failed']}")
    if payload.get("not_delivered"):
        raise AssertionError(f"unexpected undelivered uids: {payload['not_delivered']}")
    return messages[0]


def run_show_message(result: dict) -> dict:
    """Return the message of a ``run_show`` result."""
    return result["message"]


__all__ = ["shown_messages", "shown_message", "run_show_message"]