"""Help epilogs for the CLI subcommands.

The text is kept apart from the parser module so the legacy parser file does
not grow when the help is refreshed.
"""

from __future__ import annotations

from mailquery.config import DEFAULT_SEARCH_LIMIT
from mailquery.search import SEARCH_MAX_LIMIT_BODY, SEARCH_MAX_LIMIT_METADATA

SEARCH_LIMIT_HELP = (
    f"maximum number of results (default: {DEFAULT_SEARCH_LIMIT}, configurable with "
    "[commands.search].default_limit in config.toml; fixed maximum: "
    f"{SEARCH_MAX_LIMIT_METADATA} on metadata or {SEARCH_MAX_LIMIT_BODY} when bodies are read, "
    "that is, with --text, --text-any or --fields including snippet, body or all)"
)

_DOCTOR_EPILOG = """\
Examples:
  mailquery doctor
  mailquery doctor --json
  mailquery doctor --json --failures
  mailquery --log-level debug doctor

Notes:
  Prints a human-readable report by default; --json emits the machine-readable
  payload. Always exits 0 when the diagnosis can run; failures are reported as
  checks with ok = false, plus a Result line with the failed count. With
  --failures only the checks that fail (and the ones not evaluated) are shown.
  Every declared plugin adds its own checks under a Plugins section.
"""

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
  history. The window is limited by [commands.search].max_age in ~/.mailquery/config.toml
  (default "1y"; "none" disables the limit). A --since or --until that resolves
  before now - [commands.search].max_age fails with E_TIME_OUT_OF_RANGE (exit 4) before
  the client is opened. Start with --since 3mo and do not go further than 3
  months without checking with the user first; to allow older windows, raise
  [commands.search].max_age in ~/.mailquery/config.toml.
  --to and --cc narrow on macOS but not on Windows, where checking them opens
  every message (they are validated like --text). An empty value does not
  narrow. With more than [commands.search].max_scan candidates after the filters the
  query fails with E_SCAN_TOO_LARGE (exit 4).
  --include-mailbox takes folders of declared accounts; INBOX is the inbox of the
  first declared account. It is disabled by default ([commands.search].allow_include_mailbox
  = false, failing with E_INCLUDE_MAILBOX_DISABLED, exit 4, before opening the
  client); when enabled, adding extra folders emits W_SCOPE_EXPANDED and must only
  be used when the user explicitly asks to search outside ~/.mailquery/config.toml.
  URLs in the subject, the names, the headers and the body are neutralized by
  default ([commands].url_display = "keep" keeps the exact text); --strip-links
  replaces every URL with [link omitted]. The filters always compare the original
  text, so the results are the same in every mode.
  --fields adds fields to the default row (uid, subject, from, date_received,
  is_read, has_attachments), comma-separated or with the option repeated; --fields
  all returns the full row.
  --group-by groups the results by one or two keys (from, domain, mailbox, account,
  day, week, month, thread) and returns groups[] instead of messages[]; each group
  has its keys, count and newest messages. With --group-by, --limit is the messages per
  group (0 to 50, 5 by default) and at most 100 groups are returned.
  --count returns only the number of matching messages, without messages or
  truncated; it cannot be combined with --fields, --group-by, --limit or
  --max-bytes.
  --max-bytes caps the UTF-8 size of the response: the leading complete rows that
  fit are delivered and the hint says how to continue with --cursor.
  A truncated search carries next_cursor: pass it in --cursor to continue without
  duplicates or gaps, or use --raw-cursor to read the raw JSON form while debugging.
  --cursor and --raw-cursor cannot be combined with --count or --group-by.
  --matches adds a context snippet and a hit count for every --text pattern to
  each delivered row, so a row explains why it matched in the same call
  instead of one show per row or a repeated search; it requires --text and
  cannot be combined with --count.
  Use --text-any to cover synonyms and spelling variants in one call: one scan
  covers all of them. Keep --limit small in exploratory searches or use --count
  or --group-by to size the result first, and call show once only a few
  candidates are left instead of widening the scan.
  When search finds no messages, hint says how many folders and accounts were
  searched and reminds the caller to stay within config.toml (or ask the user
  before searching other folders when allow_include_mailbox = true).
"""

_ATTACHMENT_EPILOG = """\
Examples:
  mailquery show <driver>:<native_id>
  mailquery attachment <driver>:<native_id> --index 1
  mailquery attachment <driver>:<native_id> --all

Notes:
  - The command is gated by [commands.attachments].enabled and bounded by the
    limits of the [commands.attachments] section in ~/.mailquery/config.toml.
  - If any attachment of the message matches a dangerous filename pattern, a blocked
    extension or executable content, the whole message is blocked: the command fails
    with E_ATTACHMENT_BLOCKED (exit 4) and no file is written (both --index and --all).
  - Attachments that cannot be recovered fail with E_ATTACHMENT_UNAVAILABLE (exit 3);
    corrupt or S/MIME attachments fail with E_ATTACHMENT_UNREADABLE (exit 3).
  - Files are saved with mode 0600 under
    ~/.mailquery/attachments/<driver>/<native_id>/<index:02d>_<sanitized_name>.
"""

_NEW_EPILOG = """\
Examples:
  mailquery new
  mailquery new --peek
  mailquery new --limit 200

Notes:
  The first run (no saved cursor) emits, oldest first, the messages received in the
  last [commands.new].lookback before the newest message of the scope (at least that one) and
  adds W_FIRST_RUN; with a smaller --limit, the most recent ones. Later runs emit what
  arrived after the cursor. --peek never writes the state.
  Messages with a null, invalid or future date are ignored until their date is valid.
  Accounts or folders added to config.toml do not emit their history: use search.
  URLs and link signals follow the message processing of search: the URLs are
  neutralized by default ([commands].url_display = "keep" keeps the exact text) and
  --strip-links replaces them with [link omitted].
  --fields adds fields to the default row (uid, subject, from, date_received,
  is_read, has_attachments), comma-separated or with the option repeated; --fields
  all returns the full row.
  --max-bytes caps the UTF-8 size of the response: a truncated run advances the
  cursor and the ring only through the delivered messages, and the hint says how
  to continue.
"""

_MCP_EPILOG = """\
Examples:
  mailquery mcp serve
  mailquery mcp install
  mailquery mcp install --json

Notes:
  Starts a JSON-RPC server on stdin and stdout and serves the read commands as
  MCP tools. `mailquery mcp install` prints registration instructions and the
  JSON specification without writing any file. Register it once with Claude
  Code:
    claude mcp add --scope user mailquery -- mailquery mcp serve
  Generic mcpServers entry:
    {"mailquery": {"command": "mailquery", "args": ["mcp", "serve"]}}
  Each call runs one child `mailquery` process with empty stdin; the server
  never reads mail, state or drivers itself. Every child runs with `--compact`
  and delivers its JSON in compact form, on success and on error. The server
  applies commands.mcp.max_bytes = 40000 by default to every search without
  count: true, new and show call that omits max_bytes; raw_cursor is not part
  of the search tool schema, and a truncated search carries next_cursor, which
  the tool takes back as cursor. The server writes its own events to the active
  log file and never lets a log failure reach stdout or stderr.
"""

_MCP_SERVE_EPILOG = """\
Examples:
  mailquery mcp serve

Notes:
  Serves initialize, ping, tools/list and tools/call over stdin and stdout.
  The tools are search, new, show, attachment, mailboxes and doctor; each call
  is one `mailquery` child process that runs with `--compact`, and the JSON of
  the tool is delivered in compact form (one line, no indentation), on success
  and on error. `compact` is not a tool parameter: the server always sets it.
  A truncated search carries next_cursor and the tool takes it back as cursor;
  raw_cursor stays out of the schema. The server applies
  commands.mcp.max_bytes = 40000 by default to every search without count: true,
  new and show call that omits max_bytes.
  Register it once with Claude Code:
    claude mcp add --scope user mailquery -- mailquery mcp serve
  Generic mcpServers entry:
    {"mailquery": {"command": "mailquery", "args": ["mcp", "serve"]}}
  The harness closes stdin to stop the server. Registration and permissions
  are documented in README.md.
"""

_MCP_INSTALL_EPILOG = """\
Examples:
  mailquery mcp install
  mailquery mcp install --json
  mailquery --compact mcp install --json

Notes:
  The command only prints instructions: it writes no file, takes no run lock,
  reads no configuration and opens no mail backend. Register the server
  yourself with the prompt or the JSON specification; it is not exposed as a
  tool of `mailquery mcp serve`.
"""

_SKILL_EPILOG = """\
Examples:
  mailquery skill install
  mailquery skill install --json
  mailquery skill install --print

Notes:
  The skill is delivered as text: no file, directory or configuration is
  written. The command is read-only and takes no run lock.
"""

_SKILL_INSTALL_EPILOG = """\
Examples:
  mailquery skill install
  mailquery skill install --json
  mailquery skill install --print

Notes:
  The command only prints: it writes no file, takes no run lock, reads no
  configuration and opens no mail backend. --json and --print are mutually
  exclusive and fail with E_USAGE. The skill is not exposed as a tool of
  `mailquery mcp serve`.
"""
