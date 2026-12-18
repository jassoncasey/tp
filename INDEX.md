# Index

```
tp                        CLI; the only code with side effects
tinyproof/
+-- kernel.py             terms, theorems, the five rules (trusted)
+-- syntax.py             lexer, statement grouping, parser, printer
+-- check.py              statements -> kernel calls; modules; trace
+-- view.py               the state at a line, as text (tp --at)
+-- tree.py               derivations as ASCII trees (tp --tree)
man/tp.1                  manual (mdoc)
editor/vim/               Vim and Neovim package
+-- ftdetect/, syntax/    .tp detection and highlighting
+-- ftplugin/, autoload/  :TpPanel (state panel); citation colors
theories/                 library: worked theorems + conjectures
+-- README.md             the theories and how they relate
+-- semigroup.tp, monoid.tp, comm_monoid.tp
+-- group.tp              one-sided group axioms
+-- group_more.tp         imports group.tp (module example)
+-- abelian.tp, boolean_group.tp
+-- quasigroup.tp, loop.tp, moufang_loop.tp
+-- semiring.tp, rng.tp, ring.tp, comm_ring.tp, boolean_ring.tp
+-- lie_ring.tp
+-- semilattice.tp, lattice.tp, bounded_lattice.tp
+-- modular_lattice.tp, distributive_lattice.tp
+-- boolean_algebra.tp, heyting_algebra.tp
+-- etp/                  ETP problems, one per file
    +-- eq4_eq4512.tp     worked: Equation 4 implies associativity
    +-- eq14_eq29_proof.tp
    |                     worked: proves the conjecture in eq14_eq29.tp
    +-- eqA_eqB.tp        conjecture: Equation A implies Equation B
scripts/fetch-etp         fetches data/etp at a pinned ETP commit
scripts/fetch-corpora     clones or updates data/external
notes/                    dated findings; DESIGN.md has the conclusions
+-- proof-corpora-2026-12.md
|                         depth, size, and tactics in Lean corpora
data/external/            proof corpora from OpenAI and Anthropic,
                          not in git: ORG/REPO, shallow clones
data/etp/                 ETP data, not in git (see SOURCE)
+-- equations.txt         the 4694 laws; line N is Equation N
+-- 2024-11-10-outcomes.json.zip
|                         implication matrix: outcomes[a-1][b-1]
|                         is the status of Equation a => Equation b
+-- Higman-Neumann.md, .json
|                         results of the paper's Higman-Neumann
|                         laws section
+-- most_wanted.md        upstream "most wanted" implications,
|                         as of 2024-09-26
+-- README.md, LICENSE    upstream documentation and license
+-- SOURCE                pinned commit, fetch date, license
tests/
+-- run                   all tests; exit 0 on success
+-- test_kernel.py        unit tests: kernel and parser
+-- panel.vim             Vim panel smoke test (run if Vim exists)
+-- ok/                   files that must check (exit 0)
+-- fail/                 files that must fail; first line is
|                         "# expect: CODE LINE"
+-- lib/                  modules imported by tests
DESIGN.md                 goals, principles, architecture, milestones
.claude/CLAUDE.md         instructions for Claude sessions
```

## Conventions

- `.tp` files: theory sources. A problem is a `conjecture`; to work
  it, write `proof NAME` and the steps below it, or in a file that
  imports it (`proof module.NAME`).
- ETP problem files are named `eqA_eqB.tp` for Equation A implies
  Equation B, with numbering from `data/etp/equations.txt`.
  They write the ETP's operator as `<>`, which is easy to type.
