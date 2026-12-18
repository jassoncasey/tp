# tinyproof (tp)

A small proof assistant for learning how proof assistants work.

## Goals

- Teach the basics of a proof assistant: a small trusted kernel,
  user-defined axioms, and checked proofs of theorems.
- Build a library of elementary theorems from minimal axiom sets.
- Work problems from the Equational Theories Project (ETP),
  arXiv 2512.07087; data fetched by `scripts/fetch-etp` into
  `data/etp/` at a pinned commit.

## Principles

- Minimal. The smallest design that does the job.
- Functional. Immutable data, pure functions, errors as values;
  side effects only in the CLI (`tp`).
- Unix utility. Files or stdin in, results to stdout, diagnostics to
  stderr as `file:line:col: message`, documented exit codes, usage
  string, man page (`man/tp.1`).
- Input is untrusted. A check never raises: deep nesting is a
  diagnostic. Imports read only `.tp` files, links resolved.

## Architecture

```
tp                   CLI: arguments, I/O, exit status
tinyproof/
+-- view.py          a state -> text (tp --at)
+-- tree.py          a derivation -> ASCII tree (tp --tree, panel)
+-- syntax.py        text -> statements; printer
+-- check.py         statements -> kernel calls; diagnostics
+-- kernel.py        terms, theorems, rules (trusted)
```

- LCF-style kernel. A `Theorem` is made only by kernel rules.
  Proofs, and later tactics, call the kernel; every theorem, however
  many other theorems it builds on, is rooted in the kernel.
  Python cannot enforce this: the kernel's key stops accidental
  construction, but a copy (`dataclasses.replace`) carries the key.
- A theorem is a sequent `hyps |- formula`; `hyps` is empty until
  hypotheses arrive.
- Proof objects. Each theorem records its derivation (rule,
  premises, argument), made by the kernel with the theorem. Trees
  are drawn from it; certificates for an independent checker or for
  export come with tactics, whose proofs are not in the source.
- Operators are syntax for functions; the kernel sees only
  applications.
- Kernel names carry the declaring module's path (`path:name`), so
  symbols from different modules never collide.

## Scale and depth

From measuring the Lean corpora published by OpenAI and Anthropic
(`notes/proof-corpora-2026-12.md`):

- Depth is of three kinds. Term nesting is shallow (median bracket
  depth 2, maxima 20 to 55). Single proofs are short (median 3 to
  15 lines). Depth lives in the citation graph: one proof of
  Fermat's Last Theorem is 118 theorems deep.
- Those corpora scale by many small lemmas. tp has that shape: a
  cited theorem is a leaf, and the checker folds statements, so
  citation depth and proof length do not recurse. Only term nesting
  (parser, `substitute`, printer; about 900 applications) and
  `--tree` recurse.
- `have`, `rw`, and `exact` lead in every corpus; heavy automation
  is a few percent. A numbered step is a `have`. One `rw` is several
  steps (`subst`, `cong`, `trans`), so the first pressure on a
  program driving tp is assessed to be steps per rewrite, which
  tactics (milestone 7) address, not nesting depth.
- If term depth becomes a limit, the options are, cheapest first:
  state intermediate lemmas; raise Python's recursion limit in
  `tp`; replace recursion over terms with explicit stacks; share
  subterms. None is planned.

## Milestones

1. Equational logic: constants, variables, functions; refl, symm,
   trans, cong, subst; axioms and theorems; file and stdin input.
   Done.
2. Modules: `import "path" [as name]`. Functions, constants, and
   theorems are qualified by module (`g.inv`, `g.cancel`) and not
   re-exported; operator notation comes in unqualified unless hidden
   (`hiding "*"`). `conjecture` for stated problems. Multi-line
   statements by indentation. Done.
2a. Binders: each statement lists its variables,
   `theorem cancel (x y): ...`; no file-level `var`. A substitution
   names the cited statement's variables, so variables are never
   imported. The binder list becomes `forall` with quantification.
   Substitution is written after its premise, `comm[x := 0]`, as in
   the literature; the bracket is the subst rule.
   Numerals name constants (`const 0 1`), with no built-in meaning;
   a step starts with a number and a `.`. `proof NAME` proves a
   conjecture, local or imported, without restating it. Done.
3. Hypotheses and implication.
4. Connectives: and, or, not.
5. Quantification.
6. Induction.
7. Tactics.
8. Interactive mode. The checker folds statements into immutable
   states; `trace` keeps every state, so any point of a file can be
   shown. Working a proof means seeing the intermediate work: facts
   in scope, steps so far, and errors, without holding them in mind.
   - Editor panel: `tp --at LINE` and `:TpPanel` in Vim, showing the
     proof under construction as trees. `tp --tree NAME`. Done.
   - REPL on the same states, with undo and a simple way to exit.
