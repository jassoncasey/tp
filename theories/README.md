# Theories

Each file is a small algebraic theory: its signature, its axioms,
worked theorems, and open problems stated as conjectures. Every
worked proof checks (`tests/run`).

## Structures

The tree shows which structure refines which, in the mathematical
sense: a child has the parent's laws, or laws that imply them.

```
magma (one binary operation, no laws)
+-- etp/                 ETP problems: one law implies another
+-- monoid.tp            associative, two-sided identity
    +-- group.tp         one-sided axioms: left identity, left inverse
        +-- abelian.tp   commutative, written additively
            +-- ring.tp  abelian under +, monoid under *, distributive
lattice.tp               two operations, meet and join; absorption
```

`group.tp` states only the left identity and left inverses; the
right-hand laws, and so the monoid laws, are its problems p1 and p2.
`abelian.tp` uses the right-hand forms instead; commutativity gives
the left ones.

## Imports

The tree above is mathematical, not a chain of imports. Each file
declares its own operations and axioms, so each can be read and
worked alone. The one import is `group_more.tp`, which imports
`group.tp` as `g` to build on its theorems.

```
group_more.tp
+-- import "group.tp" as g
etp/eq14_eq29_proof.tp
+-- import "eq14_eq29.tp" as p
```

## Working a problem

A conjecture is proved by name, below it or in a file that imports
it, without restating it:

```
proof p1
  1. ...
qed
```

## Not here

- Fields: the axiom x * inv(x) = 1 holds only for x other than 0,
  which needs hypotheses (milestone 3 in `DESIGN.md`).
- Semirings and other structures without inverses: not yet written.
