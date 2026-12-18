# Theories

Each file is a small algebraic theory: its signature, its axioms,
worked theorems, and open problems stated as conjectures. Every
worked proof checks (`tests/run`).

## Structures

The tree shows which structure refines which, in the mathematical
sense: a child has the parent's laws, or laws that imply them.

```
magma (one binary operation, no laws)
+-- etp/                         ETP problems: one law implies another
+-- semigroup.tp                 associative
|   +-- monoid.tp                two-sided identity
|   |   +-- comm_monoid.tp       commutative
|   |   +-- group.tp             inverses; one-sided axioms
|   |       +-- abelian.tp       commutative, written additively
|   |       +-- boolean_group.tp x * x = e
|   +-- semilattice.tp           commutative, idempotent
+-- quasigroup.tp                left and right division
    +-- loop.tp                  two-sided identity
        +-- moufang_loop.tp      Moufang identity
lattice.tp                       meet and join; absorption
+-- bounded_lattice.tp           least 0 and greatest 1
|   +-- heyting_algebra.tp       implication ->
+-- modular_lattice.tp           modular law
    +-- distributive_lattice.tp  meet distributes over join
        +-- boolean_algebra.tp   bounded, with complements ~
rng.tp                           abelian group +, associative *,
|                                distributive
+-- ring.tp                      identity 1
    +-- comm_ring.tp             commutative *
    +-- boolean_ring.tp          x * x = x
semiring.tp                      commutative monoid +, monoid *,
|                                distributive, 0 annihilates
+-- ring.tp                      negation
lie_ring.tp                      abelian group with a bracket br
```

Several structures have more than one parent:

- `ring.tp` is a rng with 1 and a semiring with negation, and its +
  is an abelian group (`abelian.tp`). In a ring, x * 0 = 0 follows
  from the other axioms (its problem p1); in a semiring it is an
  axiom.
- A group is a monoid with inverses and also an associative loop.
  A Boolean group is abelian (its problem p1).
- A Boolean algebra is also a bounded lattice and a Heyting
  algebra, with x -> y = ~x \/ y. Boolean rings and Boolean
  algebras are the same structures, written with different
  operations.
- A semilattice is a semigroup; a lattice is two semilattices, meet
  and join, linked by absorption.

`group.tp` states only the left identity and left inverses; the
right-hand laws, and so the monoid laws, are its problems p1 and p2.
`abelian.tp` uses the right-hand forms instead; commutativity gives
the left ones.

## The Equational Theories Project

The Equational Theories Project (ETP) is a collaborative project,
launched on 25 September 2024, on the equational theories of
magmas [1]. A magma is a set with one binary operation, written
`<>` here; a law is an equation in it, such as x = y <> (x <> y).
The project took the 4694 laws with at most four operations, up to
symmetry and relabeling, and asked of each ordered pair whether the
first law implies the second: 4694 * 4693 = 22,028,942
implications [1]. It determined every one of them, by human and
automated proofs, all checked in Lean [2].

Each file in `etp/` is one such implication: `eqA_eqB.tp` states
Equation A as an axiom and Equation B as a conjecture, numbered as
in `data/etp/equations.txt`, with the project's outcome in its
header. `scripts/fetch-etp` fetches that data at a pinned commit.

[1] https://github.com/teorth/equational_theories (README)
[2] arXiv 2512.07087, "The Equational Theories Project: Advancing
    Collaborative Mathematical Research at Scale", December 2025.

## Imports

The tree above is mathematical, not a chain of imports. Each file
declares its own operations and axioms, so each can be read and
worked alone. There are two imports: `group_more.tp` imports
`group.tp` as `g` to build on its theorems, and
`etp/eq14_eq29_proof.tp` imports the conjecture it proves.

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

Each structure here is defined by equations alone. These are not,
and wait on later milestones in `DESIGN.md`:

- Fields, integral domains, and cancellative monoids: their axioms
  have hypotheses, such as x * inv(x) = 1 for x other than 0
  (milestone 3).
- Ordered structures: they need a relation <= (milestones 3 to 5).
- Modules and vector spaces: they need a second sort of element,
  the scalars.
