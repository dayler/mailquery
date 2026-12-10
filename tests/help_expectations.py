"""Literal help texts the CLI contract compares byte for byte."""

from __future__ import annotations

ATTACHMENT_HELP_EXPECTED = "\n".join(
    (
        "usage: mailquery attachment [-h] (--index N | --all) [--force] <uid>",
        "",
        "Recover local attachments of one message into ~/.mailquery/attachments/.",
        "",
        "Positional arguments:",
        "  <uid>          message uid (as returned by search, new or show, e.g. apple_mail:83143;",
        "                 the legacy unprefixed uid is accepted for the native driver)",
        "",
        "Options:",
        "  -h, --help     show this help message and exit",
        "  --index N      1-based attachment index to recover (as shown by `mailquery show <uid>`)",
        "  --all          recover all attachments of the message; if any is blocked the whole message fails",
        "  --force        re-extract from the driver and overwrite existing cached files",
        "",
        "Examples:",
        "  mailquery show apple_mail:83143",
        "  mailquery attachment apple_mail:83143 --index 1",
        "  mailquery attachment apple_mail:83143 --all",
        "",
        "Notes:",
        "  - The command is gated by [commands.attachments].enabled and bounded by the",
        "    limits of the [commands.attachments] section in ~/.mailquery/config.toml.",
        "  - If any attachment of the message matches a dangerous filename pattern, a blocked",
        "    extension or executable content, the whole message is blocked: the command fails",
        "    with E_ATTACHMENT_BLOCKED (exit 4) and no file is written (both --index and --all).",
        "  - Attachments that cannot be recovered fail with E_ATTACHMENT_UNAVAILABLE (exit 3);",
        "    corrupt or S/MIME attachments fail with E_ATTACHMENT_UNREADABLE (exit 3).",
        "  - Files are saved with mode 0600 under",
        "    ~/.mailquery/attachments/<driver>/<native_id>/<index:02d>_<sanitized_name>.",
    )
) + "\n"