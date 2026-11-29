# M06 — Evidencia cruda

- **Commit base:** `f2ba2df`. **Línea base:** 1821 tests, `OK (skipped=10)`.
- **Suite completa:** `Ran 1828 tests` · `OK (skipped=10)`.
- **Grupos solos:** `-k ut_mcp_15` 7 tests `OK`; `-k ut_mcp` 79 tests `OK`.
- **Esquema de `tools/list`:** `show.uid` = `{"type": "array", "items": {"type": "string"},
  "description": "message uid (see mailquery search); up to 50 per call"}`;
  `attachment.uid` = `{"type": "string", …}`; descripción de `show` =
  `Show one or more messages by uid.`
- **argv:** `build_argv("show", {"uid": ["A", "B"], "fields": ["subject", "body_text"]})` ⇒
  `["show", "--fields=subject", "--fields=body_text", "--", "A", "B"]`.
- **`git diff --check f2ba2df`:** sin salida, exit 0. **Goldens:** ninguno.
