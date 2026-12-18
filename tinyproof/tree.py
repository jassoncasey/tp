"""Tree: a theorem's derivation, drawn as an ASCII tree.

Each row is an equation and how the kernel got it. Named facts (axioms
and theorems in scope) are leaves. A step used twice is drawn once;
later uses point back to it.
"""

from dataclasses import dataclass, replace
from functools import reduce

from .kernel import App
from .syntax import show, show_eq


@dataclass(frozen=True)
class _Ctx:
    sig: object
    names: dict         # id(theorem) -> (kind, name): drawn as leaves
    steps: dict         # id(theorem) -> step number, for labels


def names(env) -> dict:
    """The facts in env, for draw: id(theorem) -> (kind, name). A
    theorem that only cites a fact is that fact's own object; the
    first name it was given wins."""
    return {id(th): ('axiom' if th.by.rule == 'axiom' else 'theorem', n)
            for n, th in reversed(env.items())}


def numbers(steps) -> dict:
    """id(theorem) -> step number, for draw; steps maps step number
    -> theorem. A step that only cites another shares its object;
    the earliest number wins."""
    return {id(th): k for k, th in sorted(steps.items(), reverse=True)}


def draw(sig, th, facts, steps=None, expand=True) -> list:
    """Rows for th's derivation. facts is names(env); steps maps
    id(theorem) -> step number. With expand, a named th is drawn
    from its own derivation rather than as a leaf."""
    c = _Ctx(sig, facts, steps or {})
    return _align(_node(c, th, '', '', frozenset(), expand)[0])


def forest(sig, steps, facts) -> list:
    """Rows for a proof in progress: one tree per step that no later
    step uses yet. steps maps step number -> theorem."""
    used = {id(p) for th in steps.values() for p in th.by.premises}
    c = _Ctx(sig, facts, numbers(steps))
    roots = [kt for kt in sorted(steps.items()) if id(kt[1]) not in used]
    return _align(reduce(lambda acc, kt: _root(c, acc, kt), roots,
                         ((), frozenset()))[0])


def _root(c, acc, kt):
    """A root carries its own step number, whatever it shares."""
    rows, seen = acc
    k, th = kt
    own = replace(c, steps={**c.steps, id(th): k})
    more, seen = _node(own, th, '', '', seen, False)
    return rows + more, seen


def _node(c, th, lead, pad, seen, expand):
    leaf = _leaf(c, th, seen, expand)
    row = (lead + show_eq(c.sig, th.concl), _tag(c, th) + (leaf or
                                                          _rule(c, th)))
    kids = () if leaf else th.by.premises
    start = ((row,), seen | {id(th)})
    return reduce(lambda acc, ik: _child(c, acc, ik, pad, len(kids)),
                  enumerate(kids), start)


def _child(c, acc, ik, pad, n):
    rows, seen = acc
    i, kid = ik
    more = pad + ('    ' if i == n - 1 else '|   ')
    sub, seen = _node(c, kid, pad + '+-- ', more, seen, False)
    return rows + sub, seen


def _leaf(c, th, seen, expand):
    if not expand and id(th) in c.names:
        return ' '.join(c.names[id(th)])
    if id(th) in seen:
        return 'as above'
    return None


def _tag(c, th):
    k = c.steps.get(id(th))
    return f"{k}. " if k else ''


def _rule(c, th):
    d = th.by
    match d.rule:
        case 'cong':
            return f"cong {show(c.sig, App(d.arg))}"
        case 'subst':
            pairs = ', '.join(f"{x} := {show(c.sig, t)}"
                              for x, t in d.arg.items())
            return f"subst [{pairs}]"
        case rule:
            return rule


def _align(rows):
    width = max((len(left) for left, _ in rows), default=0)
    return [f"{left:<{width}}  {label}" for left, label in rows]
