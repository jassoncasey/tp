"""Kernel: terms, formulas, theorems, and the rules of inference.

This is the trusted core. A Theorem is made only by the functions in
this module; everything else (the checker, later tactics) builds
theorems by calling them. Every theorem is therefore rooted in the
rules below and the axioms admitted through `axiom`.

A theorem is a sequent: hypotheses |- conclusion. Hypotheses are
always empty in equational logic; the field is there for the
connectives and rules to come.

The key that marks a kernel-made Theorem guards against accident,
not against deliberate Python: `dataclasses.replace` copies it.

Each theorem also records its derivation: the rule that made it,
its premises (theorems), and the rule's argument. Since only the
kernel makes theorems, the derivation is the kernel's own record,
a proof object that can be shown as a tree or exported.
"""

from dataclasses import dataclass, field
from typing import Mapping


@dataclass(frozen=True)
class Var:
    name: str


@dataclass(frozen=True)
class App:
    """Function application. A constant is an App with no args."""
    fn: str
    args: tuple = ()


Term = Var | App


@dataclass(frozen=True)
class Eq:
    lhs: Term
    rhs: Term


Formula = Eq


class KernelError(Exception):
    """A Theorem was constructed outside the kernel."""


@dataclass(frozen=True)
class Refusal:
    """A rule was applied to premises it does not accept."""
    msg: str
    terms: tuple = ()


_KEY = object()


@dataclass(frozen=True)
class Derivation:
    rule: str           # 'axiom' or one of the five rules
    premises: tuple     # Theorems
    arg: object = None  # refl: term, cong: function, subst: sigma


@dataclass(frozen=True)
class Theorem:
    hyps: frozenset
    concl: Formula
    key: object = field(default=None, repr=False, compare=False)
    by: Derivation | None = field(default=None, repr=False, compare=False)

    def __post_init__(self):
        if self.key is not _KEY:
            raise KernelError("a theorem is made only by kernel rules")


def _thm(concl, rule, premises=(), arg=None):
    hyps = frozenset().union(*(p.hyps for p in premises))
    return Theorem(hyps, concl, _KEY, Derivation(rule, premises, arg))


def substitute(t: Term, sigma: Mapping[str, Term]) -> Term:
    """Simultaneous substitution of terms for variables."""
    match t:
        case Var(name):
            return sigma.get(name, t)
        case App(fn, args):
            return App(fn, tuple(substitute(a, sigma) for a in args))


def _substitute_eq(eq: Eq, sigma) -> Eq:
    return Eq(substitute(eq.lhs, sigma), substitute(eq.rhs, sigma))


# -- axioms -----------------------------------------------------------

def axiom(eq: Eq) -> Theorem:
    """Admit eq without proof."""
    return _thm(eq, 'axiom')


# -- the five rules ---------------------------------------------------

def refl(t: Term) -> Theorem:
    """|- t = t"""
    return _thm(Eq(t, t), 'refl', (), t)


def symm(th: Theorem) -> Theorem:
    """s = t |- t = s"""
    return _thm(Eq(th.concl.rhs, th.concl.lhs), 'symm', (th,))


def trans(a: Theorem, b: Theorem) -> Theorem | Refusal:
    """s = t, t = u |- s = u"""
    if a.concl.rhs != b.concl.lhs:
        return Refusal("trans: middle terms differ",
                       (a.concl.rhs, b.concl.lhs))
    return _thm(Eq(a.concl.lhs, b.concl.rhs), 'trans', (a, b))


def cong(fn: str, ths: tuple) -> Theorem:
    """s1 = t1, ..., sn = tn |- fn(s1..sn) = fn(t1..tn)"""
    return _thm(Eq(App(fn, tuple(th.concl.lhs for th in ths)),
                   App(fn, tuple(th.concl.rhs for th in ths))),
                'cong', tuple(ths), fn)


def subst(th: Theorem, sigma: Mapping[str, Term]) -> Theorem:
    """s = t |- s[sigma] = t[sigma]"""
    return Theorem(frozenset(_substitute_eq(h, sigma) for h in th.hyps),
                   _substitute_eq(th.concl, sigma), _KEY,
                   Derivation('subst', (th,), dict(sigma)))
