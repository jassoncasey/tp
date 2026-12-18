"""Checker: folds a file's lines into a State.

Each proof step names a rule; the checker calls that kernel rule on
the cited premises and compares the result with the stated equation.
The checker never makes a Theorem itself, so every theorem it
records is rooted in the kernel. Failures are values: a step check
returns a Theorem or a message string.

An import checks the named module once, through the injected `load`
function, and brings in its own functions, constants, and theorems,
qualified by the module name, plus its operator notation, except the
symbols the import hides. Kernel names carry the declaring module's
path, so symbols from different modules never collide. Variables are
bound by each statement, so they are never imported.
"""

import os
from dataclasses import dataclass, field, replace
from functools import reduce
from itertools import accumulate

from . import kernel
from .kernel import App, Eq, Refusal
from .syntax import (IDENT, KEYWORDS, RULES, Axiom, Claim, Conjecture,
                     Const, Err, Fun, Import, Proof, Qed, Signature, Step,
                     parse, scope, show, show_eq, statements,
                     variables)

_RESERVED = KEYWORDS | RULES
_PREMISES = {'refl': 0, 'symm': 1, 'trans': 2, 'subst': 1, 'cite': 1}

# Names in these tables resolve when called, so the handlers they
# name may be defined further down.
_APPLY = {
    'refl': lambda sig, step, ths: kernel.refl(step.eq.lhs),
    'symm': lambda sig, step, ths: kernel.symm(*ths),
    'trans': lambda sig, step, ths: _refused(sig, kernel.trans(*ths)),
    'cong': lambda sig, step, ths: _cong(step.eq, ths),
    'subst': lambda sig, step, ths: _subst(step, *ths),
    'cite': lambda sig, step, ths: ths[0],
}

_HANDLERS = {
    Const: lambda st, n, s: _const(st, n, s),
    Fun: lambda st, n, s: _fun(st, n, s),
    Axiom: lambda st, n, s: _axiom(st, n, s),
    Claim: lambda st, n, s: _claim(st, n, s),
    Conjecture: lambda st, n, s: _conjecture(st, n, s),
    Import: lambda st, n, s: _import(st, n, s),
    Proof: lambda st, n, s: _proof(st, n, s),
    Step: lambda st, n, s: _step(st, n, s),
    Qed: lambda st, n, s: _qed(st, n, s),
}


@dataclass(frozen=True)
class Diag:
    file: str
    line: int
    col: int
    msg: str
    syntax: bool    # malformed input (exit 2), else failed proof (exit 1)


@dataclass(frozen=True)
class Goal:
    name: str
    vars: tuple
    eq: Eq
    line: int
    steps: dict = field(default_factory=dict)   # number -> Theorem
    used: frozenset = frozenset()               # steps a later step cites
    started: bool = False
    failed: bool = False


@dataclass(frozen=True)
class Module:
    sig: Signature
    env: dict                                   # name -> Theorem
    conj: dict = field(default_factory=dict)    # name -> (vars, eq)


@dataclass(frozen=True)
class State:
    path: str = '-'
    load: object = None                         # path -> str | Exception
    sig: Signature = field(default_factory=Signature)
    env: dict = field(default_factory=dict)     # name -> Theorem
    goal: Goal | None = None
    diags: tuple = ()
    proved: tuple = ()                          # ((line, name), ...)
    opened: tuple = ()                          # ((line, name, eq), ...)
    conj: dict = field(default_factory=dict)    # name -> (vars, eq)
    modules: dict = field(default_factory=dict)  # path -> Module | None
    stack: tuple = ()                           # paths being checked


def check(text: str, path: str = '-', load=None) -> State:
    """Check text read from path; load(path) reads imported modules."""
    return _check(text, _start(path, load))


def trace(text: str, path: str = '-', load=None) -> tuple:
    """((first line, state after it), ...) per statement, with line 0
    for the start, and the final state, as check returns it."""
    items = statements(text)
    states = tuple(accumulate(items, _line, initial=_start(path, load)))
    lines = (0,) + tuple(n for n, _ in items)
    return tuple(zip(lines, states)), _eof(states[-1])


def _start(path, load):
    return State(path=path, load=load or _no_load,
                 stack=(os.path.normpath(path),))


def _no_load(path):
    return OSError("no loader for imports")


def _check(text, st):
    return _eof(reduce(_line, statements(text), st))


def reason(e: Exception) -> str:
    return getattr(e, 'strerror', None) or str(e)


def status(diags) -> int:
    """Exit status: 2 malformed input, 1 failed proof, 0 all checked."""
    if any(d.syntax for d in diags):
        return 2
    return 1 if diags else 0


# -- driver -----------------------------------------------------------

def _line(st, item):
    """One statement. Parsing and the kernel recurse on terms, so a
    term nested past Python's stack is reported, not raised."""
    try:
        return _check_line(st, item)
    except RecursionError:
        return _fail(st, item[0], 1, "statement nested too deeply",
                     syntax=True)


def _check_line(st, item):
    n, toks = item
    if _unknown_goal(st, toks):
        return st
    stmt = toks if isinstance(toks, Err) else parse(_scope(st), toks)
    if isinstance(stmt, Err):
        return _fail(st, stmt.line, stmt.col, stmt.msg, syntax=True)
    return _statement(_interrupt(st, n, stmt), n, stmt)


def _unknown_goal(st, toks):
    """A step of a proof of no known conjecture: nothing to parse in."""
    g = st.goal
    unknown = g is not None and g.eq is None
    return unknown and not isinstance(toks, Err) and toks[0].kind == 'int'


def _scope(st):
    """The signature a line parses in: the open theorem's variables."""
    return scope(st.sig, st.goal.vars if st.goal else ())


def _fail(st, n, col, msg, syntax=False):
    goal = st.goal and replace(st.goal, failed=True)
    diag = Diag(st.path, n, col, msg, syntax)
    return replace(st, goal=goal, diags=st.diags + (diag,))


def _interrupt(st, n, stmt):
    """A declaration inside an open theorem closes it as unfinished."""
    if st.goal is None or isinstance(stmt, (Step, Qed)) or stmt == Proof():
        return st
    msg = f"theorem {st.goal.name}: missing qed"
    return replace(_fail(st, n, 1, msg, syntax=True), goal=None)


def _eof(st):
    if st.goal is None:
        return st
    msg = f"theorem {st.goal.name}: missing qed"
    return replace(_fail(st, st.goal.line, 1, msg, syntax=True), goal=None)


def _statement(st, n, stmt):
    return _HANDLERS[type(stmt)](st, n, stmt)


def _const(st, n, c):
    return reduce(lambda s, x: _declare(s, n, x, 0, ()), c.names, st)


def _fun(st, n, f):
    return _declare(st, n, f.name, f.arity, f.fixity)


# -- declarations -----------------------------------------------------

def _bad_name(sig, name):
    if name in _RESERVED:
        return f"{name!r} is reserved"
    if name in sig.funs:
        return f"{name!r} is already declared"
    return None


def _taken(sym, table):
    return f"operator {sym!r} is already declared" if sym in table else None


def _bad_fixity(sig, arity, fixity):
    match fixity:
        case ():
            return None
        case ('prefix', _, sym):
            return "prefix needs arity 1" if arity != 1 else _taken(
                sym, sig.prefix)
        case (_, _, sym):
            return "infix needs arity 2" if arity != 2 else _taken(
                sym, sig.infix)


def _add_fun(sig, name, k, arity, fixity):
    s = replace(sig, funs={**sig.funs, name: (k, arity)})
    match fixity:
        case ('prefix', _, sym):
            return replace(s, prefix={**s.prefix, sym: k})
        case (assoc, prec, sym):
            return replace(s, infix={**s.infix, sym: (k, prec, assoc)})
        case _:
            return s


def _declare(st, n, name, arity, fixity):
    bad = _bad_name(st.sig, name) or _bad_fixity(st.sig, arity, fixity)
    if bad:
        return _fail(st, n, 1, bad, syntax=True)
    k = f"{st.stack[-1]}:{name}"
    return replace(st, sig=_add_fun(st.sig, name, k, arity, fixity))


def _bad_binders(sig, names):
    dup = [x for i, x in enumerate(names) if x in names[:i]]
    if dup:
        return f"variable {dup[0]!r} is listed twice"
    return next(filter(None, (_bad_name(sig, x) for x in names)), None)


def _bad_theorem_name(st, name):
    if name in _RESERVED:
        return f"{name!r} is reserved"
    taken = name in st.env or name in (m for _, m, _ in st.opened)
    return f"{name!r} is already defined" if taken else None


def _bad_statement(st, s):
    return _bad_theorem_name(st, s.name) or _bad_binders(st.sig, s.vars)


def _axiom(st, n, a):
    bad = _bad_statement(st, a)
    if bad:
        return _fail(st, n, 1, bad, syntax=True)
    return replace(st, env={**st.env, a.name: kernel.axiom(a.eq)})


def _claim(st, n, c):
    bad = _bad_statement(st, c)
    goal = Goal(c.name, c.vars, c.eq, n, failed=bool(bad))
    if bad:
        return replace(_fail(st, n, 1, bad, syntax=True), goal=goal)
    return replace(st, goal=goal)


def _conjecture(st, n, c):
    bad = _bad_statement(st, c)
    if bad:
        return _fail(st, n, 1, bad, syntax=True)
    return replace(st, opened=st.opened + ((n, c.name, c.eq),),
                   conj={**st.conj, c.name: (c.vars, c.eq)})


# -- modules ----------------------------------------------------------

def _import(st, n, imp):
    path = os.path.normpath(os.path.join(os.path.dirname(st.path), imp.path))
    alias = imp.alias or os.path.splitext(os.path.basename(path))[0]
    bad = _bad_alias(st, alias) or _cycle(st, path)
    if bad:
        return _fail(st, n, 1, bad, syntax=True)
    mod, st = _module_at(st, n, path)
    return st if mod is None else _use(st, n, alias, _hide(mod, imp.hiding))


def _bad_alias(st, alias):
    if not IDENT.fullmatch(alias) or alias in _RESERVED:
        return f"{alias!r} is not a module name; add 'as NAME'"
    if any(k.startswith(alias + '.') for k in [*st.env, *st.sig.funs]):
        return f"module {alias!r} is already imported"
    return None


def _cycle(st, path):
    if path in st.stack:
        return f"import cycle: {' -> '.join(st.stack + (path,))}"
    return None


def _module_at(st, n, path):
    """The checked module at path, or None; checks it at most once."""
    if path not in st.modules:
        st = _check_module(st, n, path)
    mod = st.modules[path]
    if mod is None:
        return None, _fail(st, n, 1, f"cannot import {path}")
    return mod, st


def _check_module(st, n, path):
    text = st.load(path)
    if isinstance(text, Exception):
        failed = replace(st, modules={**st.modules, path: None})
        return _fail(failed, n, 1, f"{path}: {reason(text)}", syntax=True)
    sub = _check(text, State(path=path, load=st.load, modules=st.modules,
                             stack=st.stack + (path,)))
    return replace(st, modules={**sub.modules, path: _exports(sub)},
                   diags=st.diags + sub.diags)


def _exports(st):
    """The module's own declarations and theorems; None if it failed."""
    if st.diags:
        return None
    sig = st.sig
    funs = {n: v for n, v in sig.funs.items() if '.' not in n}
    own = {k for k, _ in funs.values()}
    infix = {s: v for s, v in sig.infix.items() if v[0] in own}
    prefix = {s: k for s, k in sig.prefix.items() if k in own}
    env = {n: th for n, th in st.env.items() if '.' not in n}
    return Module(Signature(frozenset(), funs, infix, prefix), env,
                  _open_conjectures(st))


def _open_conjectures(st):
    """The module's own conjectures, less those it proves."""
    return {n: c for n, c in st.conj.items()
            if '.' not in n and n not in st.env}


def _hide(mod, syms):
    """mod without the notation syms, or a message naming one it lacks."""
    sig = mod.sig
    missing = [s for s in syms if s not in sig.infix and s not in sig.prefix]
    if missing:
        return f"the module has no operator {missing[0]!r}"
    keep = lambda table: {s: v for s, v in table.items() if s not in syms}
    return Module(replace(sig, infix=keep(sig.infix),
                          prefix=keep(sig.prefix)), mod.env, mod.conj)


def _use(st, n, alias, mod):
    sig = mod if isinstance(mod, str) else _merge(st.sig, alias, mod.sig)
    if isinstance(sig, str):
        return _fail(st, n, 1, sig, syntax=True)
    named = lambda d: {f"{alias}.{k}": v for k, v in d.items()}
    return replace(st, sig=sig, env={**st.env, **named(mod.env)},
                   conj={**st.conj, **named(mod.conj)})


def _merge(a, alias, b):
    funs = {f"{alias}.{n}": v for n, v in b.funs.items()}
    clash = _clash(a, b)
    if clash:
        return f"{clash!r} is declared differently in the import"
    return Signature(a.vars, {**a.funs, **funs},
                     {**a.infix, **b.infix}, {**a.prefix, **b.prefix})


def _clash(a, b):
    """An operator the two declare differently, or None."""
    ops = [s for s in b.infix if a.infix.get(s, b.infix[s]) != b.infix[s]]
    pre = [s for s in b.prefix if a.prefix.get(s, b.prefix[s]) != b.prefix[s]]
    return next(iter(ops + pre), None)


# -- proofs -----------------------------------------------------------

def _proof(st, n, p):
    if p.target is not None:
        return _open(st, n, p.target)
    if st.goal is None or st.goal.started:
        return _fail(st, n, 1, "proof without a theorem", syntax=True)
    return replace(st, goal=replace(st.goal, started=True))


def _open(st, n, name):
    """proof NAME: the conjecture's equation becomes the goal."""
    vs, eq = st.conj.get(name, ((), None))
    own = name.split('.')[-1]
    bad = _bad_target(st, name, own, eq)
    goal = Goal(own, vs, eq, n, started=True, failed=bool(bad))
    if bad:
        return replace(_fail(st, n, 1, bad, syntax=True), goal=goal)
    return replace(st, goal=goal)


def _bad_target(st, name, own, eq):
    if eq is None:
        return f"no conjecture {name}"
    if own in st.env or (own != name and own in st.conj):
        return f"{own!r} is already defined"
    return None


def _step(st, n, step):
    g = st.goal
    if g is None or not g.started:
        return _fail(st, n, 1, "step outside a proof", syntax=True)
    if g.failed:
        return st
    th = _check_step(st.sig, st.env, g, step)
    if isinstance(th, str):
        return _fail(st, step.line, step.col, f"step {step.num}: {th}")
    return replace(st, goal=_extend(g, step, th))


def _extend(g, step, th):
    cited = {r for r in step.refs if isinstance(r, int)}
    return replace(g, steps={**g.steps, step.num: th}, used=g.used | cited)


def _qed(st, n, _):
    g = st.goal
    if g is None or not g.started:
        return _fail(st, n, 1, "qed outside a proof", syntax=True)
    done = replace(st, goal=None)
    return done if g.failed else _record(done, n, g, _conclude(st.sig, g))


def _record(st, n, g, th):
    if isinstance(th, str):
        return _fail(st, n, 1, f"theorem {g.name}: {th}")
    return replace(st, env={**st.env, g.name: th},
                   proved=st.proved + ((g.line, g.name),),
                   opened=tuple(o for o in st.opened if o[1] != g.name))


def _conclude(sig, g):
    last = g.steps.get(len(g.steps))
    if last is None:
        return "proof has no steps"
    if last.concl != g.eq:
        return f"proof ends with {show_eq(sig, last.concl)}"
    return last


# -- steps ------------------------------------------------------------

def _check_step(sig, env, g, step):
    if step.num != len(g.steps) + 1:
        return f"expected step {len(g.steps) + 1}"
    th = _justify(sig, env, g.steps, step)
    if isinstance(th, str) or th.concl == step.eq:
        return th
    label = step.refs[0] if step.rule == 'cite' else step.rule
    return f"{label} gives {show_eq(sig, th.concl)}"


def _justify(sig, env, steps, step):
    want = _PREMISES.get(step.rule)
    if want is not None and len(step.refs) != want:
        return f"{step.rule} takes {want} premise(s), got {len(step.refs)}"
    ths = tuple(_lookup(env, steps, r) for r in step.refs)
    missing = [r for r, th in zip(step.refs, ths) if th is None]
    if missing:
        return f"no step or proved theorem {missing[0]}"
    return _APPLY[step.rule](sig, step, ths)


def _lookup(env, steps, ref):
    return steps.get(ref) if isinstance(ref, int) else env.get(ref)


def _refused(sig, r):
    if isinstance(r, Refusal):
        return f"{r.msg}: {' vs '.join(show(sig, t) for t in r.terms)}"
    return r


def _cong(eq, ths):
    match eq.lhs:
        case App(fn, _):
            return kernel.cong(fn, ths)
        case _:
            return "cong needs a function application on the left"


def _subst(step, th):
    names = [x for x, _ in step.sigma]
    if len(set(names)) != len(names):
        return "a variable is substituted twice"
    missing = [x for x in names if x not in variables(th.concl)]
    if missing:
        return f"{step.refs[0]} has no variable {missing[0]!r}"
    return kernel.subst(th, dict(step.sigma))

