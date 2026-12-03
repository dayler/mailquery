"""Help epilogs for the CLI subcommands.

The text is kept apart from the parser module so the legacy parser file does
not grow when the help is refreshed.
"""

from __future__ import annotations

_SEARCH_EPILOG = """\
Matching:
  Patterns are case- and accent-insensitive; * matches any sequence and ? one
  character; without wildcards the value is matched as a substring anywhere in
  the text. A pattern is not anchored: invoice* also matches "the invoice".
  --subject: words separated by spaces are AND terms, with or without wildcards.
  --text, --text-any, --from, --to and --cc: the whole value is one pattern,
  spaces included.
  Repeating a positive filter is AND too, except --text-any: its values are OR and
  a message matches when its body matches at least one of them. Combined with
  --text, every --text value must also match (AND). Use --text-any to group
  synonyms or variants in one call instead of separate searches.
  --not-from excludes messages whose sender name or address matches the value; the
  whole value is one pattern. --not-subject excludes messages whose subject matches
  every term of the value. Repeating an exclusion drops a message that matches any
  of its values. An empty value does not filter.

Examples:
  mailquery search --since 1w
  mailquery search --since 2w --unread
  mailquery search --from "*@bank.com*" --since 2mo
  mailquery search --text "*invoice*" --since 1mo --has-attachments
  mailquery search --since 2mo --text "*admin.webcasts.com*" --matches
  mailquery search --since 2mo --text "*example.com*" --text-any password --text-any contrase
  mailquery search --since 6mo --subject factura --group-by domain,month --limit 1
  mailquery search --since 3mo --unread --count
  mailquery search --since 2w --not-from "*@jira.*" --not-subject statuspage

Notes:
  --since is mandatory: every search asks for a window inside the allowed
  history. The window is limited by [search].max_age in ~/.mailquery/config.toml
  (default "1y"; "none" disables the limit). A --since or --until that resolves
  before now - [search].max_age fails with E_TIME_OUT_OF_RANGE (exit 4) before
  the client is opened. Start with --since 3mo and do not go further than 3
  months without checking with the user first; to allow older windows, raise
  [search].max_age in ~/.mailquery/config.toml.
  --to and --cc narrow on macOS but not on Windows, where checking them opens
  every message (they are validated like --text). An empty value does not
  narrow. With more than [search].max_scan candidates after the filters the
  query fails with E_SCAN_TOO_LARGE (exit 4).
  --include-mailbox takes folders of declared accounts; INBOX is the inbox of the
  first declared account.
  URLs in the subject, the names, the headers and the body are neutralized by
  default ([content].url_display = "keep" keeps the exact text); --strip-links
  replaces every URL with [link omitted]. The filters always compare the original
  text, so the results are the same in every mode.
  --fields adds fields to the default row (uid, subject, from, date_received,
  is_read, has_attachments), comma-separated or with the option repeated; --fields
  all returns the full row.
  --group-by groups the results by one or two keys (from, domain, mailbox, account,
  day, week, month, thread) and returns groups[] instead of messages[]; each group
  has its keys, count and newest messages. With --group-by, --limit is the messages per
  group (0 to 50, 5 by default) and at most 50 groups are returned.
  --count returns only the number of matching messages, without messages or
  truncated; it cannot be combined with --fields, --group-by, --limit or
  --max-bytes.
  --max-bytes caps the UTF-8 size of the response: the leading complete rows that
  fit are delivered and the hint says how to continue with --until.
  --matches adds a context snippet and a hit count for every --text pattern to
  each delivered row, so a row explains why it matched in the same call
  instead of one show per row or a repeated search; it requires --text and
  cannot be combined with --count.
  Use --text-any to cover synonyms and spelling variants in one call: one scan
  covers all of them. Keep --limit small in exploratory searches or use --count
  or --group-by to size the result first, and call show once only a few
  candidates are left instead of widening the scan.
  When search finds no messages, hint says how many folders and accounts were
  searched and how to widen the scope.
"""
