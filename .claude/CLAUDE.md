# tinyproof

Read `README.md`, then `INDEX.md` (file map) and `DESIGN.md`
(principles, architecture, milestones) before changing anything.

## Style

- Minimalism: the smallest design and the fewest words that do the
  job. No speculative features.
- Functional: immutable data (frozen dataclasses, tuples; a dict
  is never mutated, an update builds a new one), pure functions,
  errors as values. Side effects only in `tp`.
- Python 3.10+, stdlib only. Function bodies <= 10 lines, lines
  <= 80 columns; the style hook checks every edit. Dispatch
  (`match`/`case`) and data literals are exempt from the body limit.

## Invariants

- Only `tinyproof/kernel.py` constructs a `Theorem`. Nothing outside
  the kernel builds or alters theorems; new rules go in the kernel,
  conveniences (derived rules, tactics) call it. A new rule records
  its `Derivation`, which trees are drawn from.
- Kernel names are `path:name`; source names are qualified by module.
- Diagnostics are `file:line:col: message` on stderr; exit 0 / 1 / 2
  as in `man/tp.1`.
- Input is untrusted: a check reports, never raises (`_line` turns
  deep nesting into a diagnostic), and imports read only `.tp` files
  (`_load` in `tp`).
- `tinyproof/view.py` output is parsed by `editor/vim/autoload/tp.vim`
  (the `errors` section, ending at a blank line); change both
  together.

## Workflow

- `tests/run` after every change; it must print `all tests passed`.
  It needs `data/etp/`; `scripts/fetch-etp` creates it. It also runs
  the Vim panel test (`tests/panel.vim`) when Vim is installed.
- A new behavior gets a test: a passing file in `tests/ok/`, a
  failing file in `tests/fail/` with a `# expect: CODE LINE` header,
  or a unit test in `tests/test_kernel.py`.
- Language changes update `man/tp.1`, `DESIGN.md`,
  `editor/vim/syntax/tp.vim` (keywords, rules), and `INDEX.md` when
  files move.
- Library additions go in `theories/`; every worked proof must check.
- No long-lived branches: once work is accepted, fast-forward
  `main`, push, and delete the branch.
- `tmp/` is throwaway: never committed, not reported on.
- Proof corpora for comparison are in `data/external/`
  (`scripts/fetch-corpora`); findings are in `notes/`.
