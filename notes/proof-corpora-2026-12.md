# Proof corpora from OpenAI and Anthropic: depth, size, tactics

Measured 2026-12-18 on shallow clones in `data/external/` (ignored by
git; 6.2 GB), which `scripts/fetch-corpora` creates and updates.
This is a dated snapshot; `DESIGN.md` (Scale and depth) holds the
conclusions.

The counts are text heuristics, not a Lean parser: a declaration is
a `theorem` or `lemma` up to the next top-level keyword, and a
tactic is the first word of a line after `:= by`. Counts are
approximate; noise tokens (`_`, `Real`) appear. The scripts that
made them are not kept.

Nothing was built or re-verified here. What each repository proves
is its README's claim, not a confirmed fact. The repository list
came from the GitHub search API; some queries were rate-limited, so
the list may be incomplete.

## Repositories

| Clone | Content (as its README states) | Size |
|---|---|---|
| openai/math | 752 manuscripts, 380 families; Lean library, "~42% top-line results formalized" | 4.2G |
| openai/ten-proofs | Lean for "Ten advances in mathematics and TCS" | 24M |
| openai/NavierStokesAndEuler | Lean for finite-time blowup results | 47M |
| openai/PrimeGaps186 | conditional Lean proof, prime gaps <= 186 | 13M |
| openai/LongGapsBetweenPrimes | Lean bound on long prime gaps | 452K |
| openai/cdc-lean | Lean project (16 files) | 540K |
| openai/lean-gym | Lean 3 proof-search environment (2023) | 276K |
| openai/miniF2F | benchmark in Lean, Metamath, Isabelle, HOL Light | 5.9M |
| anthropics/formal-math | six Lean projects (zeta23, 3sum-apsp, eth, vp-vnp, lattices, isp-hilbert-spaces) | 123M |
| anthropics/fermats-last-theorem | Lean proof of FLT; 29,511 theorem files | 1.8G |

## Measurements

Per `theorem`/`lemma`. Indent depth is leading spaces / 2 (tactic
block nesting); bracket depth is the deepest bracket nesting on one
line (term nesting).

| Corpus | Decls | Lines/decl med, p90, p99, max | Indent med, p99, max | Bracket med, p99, max |
|---|---|---|---|---|
| openai/math/lean | 2,869,332 | 3, 19, 57, 733 | 2, 6, 50 | 2, 5, 55 |
| openai/ten-proofs | 18,112 | 15, 48, 118, 392 | 4, 10, 19 | 2, 4, 6 |
| openai/NavierStokesAndEuler | 38,538 | 8, 24, 56, 185 | 3, 6, 9 | 2, 4, 9 |
| openai/PrimeGaps186 | 3,464 | 28, 131, 421, 1259 | 5, 12, 19 | 3, 6, 8 |
| anthropics FLT (P2M) | 562,605 | 7, 33, 156, 3013 | 2, 8, 32 | 2, 6, 20 |
| anthropics lattices | 61,210 | 5, 17, 40, 132 | 2, 5, 9 | 2, 5, 10 |
| anthropics eth | 7,954 | 5, 19, 53, 196 | 2, 5, 29 | 2, 6, 12 |
| anthropics zeta23 | 4,609 | 6, 37, 159, 516 | 2, 8, 14 | 2, 5, 11 |

FLT citation graph (a proof file imports exactly the theorems it
cites): 29,511 theorems, 106,897 citations. Citations per proof:
median 2, p90 9, max 91; 8,230 proofs cite only Mathlib. Graph
depth: median 4, p90 38, max 118, and `fermat_last_theorem` sits at
118. The most-cited theorem is cited 398 times.

Tactic share (first word of tactic lines), range across corpora:

| Tactic | Share |
|---|---|
| have | 14 to 31% (first in every corpus) |
| rw | 7 to 20% |
| exact | 5.5 to 15% |
| simp + simpa | 4 to 8% |
| intro, obtain, refine, apply | 2 to 9% each |
| calc | 1 to 4% |
| omega, linarith, nlinarith, ring | under 2.5% each |
| decide | 6.6% in openai/math, negligible elsewhere |

Custom tactics are rare. Lines starting `macro`, `elab`, or
`syntax`: 0 in NavierStokesAndEuler, 23 in ten-proofs, 51 in FLT,
224 in formal-math, 1,236 in openai/math (38M lines). Examples:
`light_set`, `light_facts`, `light_order` in 3sum-apsp (a
domain-specific family); `p2m_exact_reverting` in FLT, which is
glue: each statement file closes by citing a separately checked
proof term.

## What this says about depth

Three different depths, with different behavior:

1. Term nesting is shallow. Median bracket depth is 2; p99 is 4 to
   6. The maxima (20 to 55) are far below tp's limit of roughly 900
   nested applications.
2. Single proofs are short and wide, not deep. Median 3 to 15
   lines; p99 under 160 except PrimeGaps186 (421). Indent depth has
   median 2 to 4. The longest single proof is 3,013 lines.
3. Depth lives in the citation graph. FLT is 118 theorems deep, and
   that costs nothing per proof because each proof sees its
   citations as opaque facts.

Assessed consequences for tp:

- These corpora reach scale by decomposition into many small
  lemmas, not by deep proofs. tp has the same shape: a cited
  theorem is a leaf, and the checker folds statements iteratively,
  so citation depth and proof length do not recurse. Only term
  nesting (parser, `substitute`, printer) and `--tree` recurse.
- `have` is the leading tactic everywhere: forward reasoning with
  named intermediate facts. A tp numbered step is a `have`.
- `rw` and `calc` (8 to 24% together) are the equational core. One
  `rw` is several tp steps (`subst`, `cong`, `trans`). The first
  pressure on an LLM driving tp is likely step count per rewrite,
  not nesting depth. That is milestone 7 (tactics).
- Heavy automation is a small share of lines. Most of the text is
  explicit intermediate statements, which suits a checker with a
  small rule set.
- Statement and proof are split and compared by an independent
  tool: `Challenge.lean` against `Solution.lean` with
  `leanprover/comparator`, and a second kernel (`nanoda`) on an
  exported environment. tp's `conjecture` in one file and
  `proof m.NAME` in another is the same split; the DESIGN note on
  certificates for an independent checker is the same idea.
- Custom tactics are few and either domain-specific or glue.
  Tactic mining on these corpora would mostly rediscover `rw`
  chains and `calc` blocks.
