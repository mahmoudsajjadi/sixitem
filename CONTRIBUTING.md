<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# Contributing

Thank you for helping. Issues and pull requests are welcome.

## Ground rules

- Numbers must stay exact. Any change to a statistical function needs a test, and
  `python tools/check_parity.py` must still reproduce every number of the paper (154 entries).
- New benchmark item counts need an official source URL (see the atlas issue template).
- Ports (JavaScript, R, Lua) must keep their parity tests green.

## Development setup

```bash
cd python
python -m pip install -e ".[dev,full]"
python -m pytest -q -m ""          # all tests, including slow ones
ruff check src tests && ruff format --check src tests && mypy src/sixitem
cd .. && node web/tests/parity.test.mjs
python tools/build_docs.py         # documentation (mkdocs --strict)
```

## Pull requests

1. Open an issue first for anything beyond a small fix, so we can agree on the approach.
2. Keep pull requests focused; update `CHANGELOG.md` under "Unreleased".
3. Describe how you tested the change.

## Reporting a numerical discrepancy

Please include the exact inputs (N, the two scores as printed, alpha, test), the output you got,
and the value you expected with its source. Discrepancies with the paper are treated as bugs.

By contributing you agree that your code is released under the MIT license and documentation
under CC BY 4.0. Please follow the [code of conduct](CODE_OF_CONDUCT.md).
