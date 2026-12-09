# tinyproof

Read `README.md`, then `INDEX.md` (file map) and `DESIGN.md`
(principles, architecture, milestones) before changing anything.

## Style

- Minimalism: the smallest design and the fewest words that do the
  job. No speculative features.
- Functional: immutable data (frozen dataclasses, tuples), pure
  functions, errors as values. Side effects only in `tp`.
- Python 3.10+, stdlib only. Function bodies <= 10 lines, lines
  <= 80 columns; the style hook checks every edit.

## Invariants

- Only `tinyproof/kernel.py` constructs a `Theorem`. Nothing outside
  the kernel builds or alters theorems; new rules go in the kernel,
  conveniences (derived rules, tactics) call it.
- Kernel names are `path:name`; source names are qualified by module.
- Diagnostics are `file:line:col: message` on stderr; exit 0 / 1 / 2
  as in `man/tp.1`.

## Workflow

- `tests/run` after every change; it must print `all tests passed`.
  It needs `data/etp/`; `scripts/fetch-etp` creates it.
- A new behavior gets a test: a passing file in `tests/ok/`, a
  failing file in `tests/fail/` with a `# expect: CODE LINE` header,
  or a unit test in `tests/test_kernel.py`.
- Language changes update `man/tp.1`, `DESIGN.md`,
  `editor/vim/syntax/tp.vim` (keywords, rules), and `INDEX.md` when
  files move.
- Library additions go in `theories/`; every worked proof must check.
