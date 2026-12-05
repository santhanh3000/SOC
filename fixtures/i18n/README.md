# i18n / timezone test fixtures

**These are NOT replay fixtures.** Replay mode globs `*.json` from the per-source directories
(`fixtures/sentinel/`, `fixtures/aws_securityhub/`, `fixtures/microsoft/...`) — see
`connectors/base.py:66`. Nothing globs this directory, so adding files here cannot change replay
behaviour or alert counts in existing tests.

They are loaded explicitly by `tests/test_i18n_timezone_handling.py` to exercise input shapes that
real tenants emit but the replay fixtures never do: timestamps without an offset, non-UTC offsets,
vendor formats `datetime.fromisoformat` rejects, and entity values in non-Latin scripts and in
decomposed (NFD) Unicode.

Each file documents, in its own `_note` field, which production behaviour it pins.
