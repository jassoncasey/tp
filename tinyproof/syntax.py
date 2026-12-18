"""Syntax: lexer, statement grouping, parser, and printer.

A parser is a function (toks, i) -> (value, i) | Err. Parsers are
built from smaller parsers with the combinators below.

A statement starts on a line that is not indented deeper than the
statement before it, or that starts with a keyword or a step number
(a number and a '.'). A constant may be named by a numeral, which
has no built-in meaning.
Any other line continues the statement above it.

A Signature maps the names a file can write to the kernel's names.
A kernel name is "path:name", so symbols from different modules
never collide; the printer maps kernel names back. Variables are
bound by the statement that lists them, as in `axiom a (x y): ...`,
and are in scope in that statement and its proof.
"""

import re
from dataclasses import dataclass, field, replace
from functools import reduce

from .kernel import App, Eq, Var

KEYWORDS = frozenset({'const', 'fun', 'axiom', 'theorem', 'proof', 'qed',
                      'by', 'infix', 'infixl', 'infixr', 'prefix',
                      'conjecture', 'import', 'as', 'hiding'})
# subst is written as a bracket after its premise, P[x := t]; the
# word is reserved so that a theorem cannot be named after the rule.
RULES = frozenset({'refl', 'symm', 'trans', 'cong', 'subst'})
_STARTERS = KEYWORDS - {'by', 'as', 'hiding', 'infix', 'infixl', 'infixr',
                        'prefix'}

_TOKEN = re.compile(r'''
    (?P<ws>\s+) | (?P<comment>\#.*)
  | (?P<int>\d+) | (?P<id>[A-Za-z_][A-Za-z0-9_]*'*)
  | (?P<str>"[^"]*") | (?P<punct>:=|[()\[\],:.=])
  | (?P<op>[^\sA-Za-z0-9_()\[\],:.=\#"']+) | (?P<bad>.)
''', re.X)
IDENT = re.compile(r"[A-Za-z_][A-Za-z0-9_]*'*")
_OP = re.compile(r'''[^\sA-Za-z0-9_()\[\],:.=#"']+''')


@dataclass(frozen=True)
class Err:
    line: int
    col: int
    msg: str


@dataclass(frozen=True)
class Tok:
    kind: str
    text: str
    line: int
    col: int


@dataclass(frozen=True)
class Signature:
    vars: frozenset = frozenset()               # variables in scope
    funs: dict = field(default_factory=dict)    # name -> (kernel, arity)
    infix: dict = field(default_factory=dict)   # sym -> (kernel, prec, assoc)
    prefix: dict = field(default_factory=dict)  # sym -> kernel


# -- statements -------------------------------------------------------

@dataclass(frozen=True)
class Const:
    names: tuple


@dataclass(frozen=True)
class Fun:
    name: str
    arity: int
    fixity: tuple       # () or (assoc, prec, sym)


@dataclass(frozen=True)
class Axiom:
    name: str
    vars: tuple         # binders
    eq: Eq


@dataclass(frozen=True)
class Claim:
    name: str
    vars: tuple         # binders
    eq: Eq


@dataclass(frozen=True)
class Conjecture:
    name: str
    vars: tuple         # binders
    eq: Eq


@dataclass(frozen=True)
class Import:
    path: str
    alias: str | None
    hiding: tuple       # operator symbols left behind


@dataclass(frozen=True)
class Proof:
    target: str | None = None   # the conjecture it proves, if named


@dataclass(frozen=True)
class Qed:
    pass


@dataclass(frozen=True)
class Step:
    num: int
    eq: Eq
    rule: str           # a member of RULES, or 'cite'
    refs: tuple         # step numbers (int), theorem names (str)
    sigma: tuple        # ((var, term), ...)
    line: int           # position of the justification
    col: int


# -- lexer and grouping -----------------------------------------------

def tokenize(text: str, n: int = 1) -> tuple | Err:
    toks = tuple(Tok(m.lastgroup, m.group(), n, m.start() + 1)
                 for m in _TOKEN.finditer(text)
                 if m.lastgroup not in ('ws', 'comment'))
    bad = [t for t in toks if t.kind == 'bad']
    if bad:
        return Err(n, bad[0].col, f"unexpected character {bad[0].text!r}")
    return toks


def statements(text: str) -> tuple:
    """Group lines into statements: ((first line, toks | Err), ...)."""
    lines = enumerate(text.expandtabs(8).splitlines(), 1)
    physical = ((n, len(s) - len(s.lstrip()), tokenize(s, n))
                for n, s in lines)
    return tuple((n, toks) for n, _, toks in reduce(_group, physical, ()))


def _group(groups, line):
    n, indent, toks = line
    if toks == ():
        return groups
    if groups and indent > groups[-1][1] and not _starts(toks):
        return groups[:-1] + (_extend(groups[-1], toks),)
    return groups + ((n, indent, toks),)


def _starts(toks):
    """True if toks begin a statement: a keyword or a step number."""
    if isinstance(toks, Err):
        return True
    step = toks[0].kind == 'int' and _is(toks, 1, '.')
    return step or toks[0].text in _STARTERS


def _extend(group, toks):
    n, indent, prev = group
    if isinstance(prev, Err):
        return group
    return n, indent, toks if isinstance(toks, Err) else prev + toks


# -- combinators ------------------------------------------------------

def _bind(r, f):
    return r if isinstance(r, Err) else f(*r)


def _ok(v):
    return lambda toks, i: (v, i)


def _map(p, f):
    return lambda toks, i: _bind(p(toks, i), lambda v, j: (f(v), j))


def _seq(*ps):
    def run(toks, i):
        if not ps:
            return (), i
        return _bind(ps[0](toks, i), lambda v, j:
                     _map(_seq(*ps[1:]), lambda vs: (v,) + vs)(toks, j))
    return run


def _many(p):
    """A loop, not recursion: a long list is not deep nesting."""
    def run(toks, i):
        vs = ()
        while not isinstance(r := p(toks, i), Err):
            vs, i = vs + (r[0],), r[1]
        return vs, i
    return run


def _many1(p):
    return _map(_seq(p, _many(p)), lambda v: (v[0],) + v[1])


def _sep1(p, sep):
    rest = _many(_map(_seq(sep, p), lambda v: v[1]))
    return _map(_seq(p, rest), lambda v: (v[0],) + v[1])


def _alt(p, q):
    def run(toks, i):
        r = p(toks, i)
        return q(toks, i) if isinstance(r, Err) else r
    return run


def _fail(t, msg):
    return lambda toks, i: Err(t.line, t.col, msg)


def _at(toks, i):
    """The token at i, or an 'end' token just past the last one."""
    if i < len(toks):
        return toks[i]
    last = toks[-1] if toks else Tok('end', '', 1, 0)
    return Tok('end', '', last.line, last.col + len(last.text))


def _desc(t):
    return 'end of statement' if t.kind == 'end' else repr(t.text)


def _err(toks, i, msg):
    t = _at(toks, i)
    return Err(t.line, t.col, msg)


def _tok(kind, text=None, what=None):
    def run(toks, i):
        t = _at(toks, i)
        if t.kind == kind and text in (None, t.text):
            return t, i + 1
        return _err(toks, i, f"expected {what or text or kind}, "
                             f"found {_desc(t)}")
    return run


def _end(toks, i):
    if i == len(toks):
        return (), i
    return _err(toks, i, f"unexpected {toks[i].text!r}")


def _is(toks, i, text):
    return i < len(toks) and toks[i].text == text


def _kw(word):
    return _tok('id', word)


def _p(text):
    return _tok('punct', text)


_ident = _map(_tok('id', what='name'), lambda t: t.text)
_numeral = _map(_tok('int', what='numeral'), lambda t: t.text)
_part = _alt(_ident, _numeral)
_qualified = _map(_sep1(_part, _p('.')), '.'.join)
_int = _map(_tok('int', what='number'), lambda t: int(t.text))


# -- terms ------------------------------------------------------------

def term(sig, min_prec=0, outer=None):
    """outer is the operator whose right operand this term is."""
    return lambda toks, i: _bind(
        _atom(sig)(toks, i),
        lambda t, j: _infix(sig, min_prec, t, toks, j, outer))


def equation(sig):
    return _map(_seq(term(sig), _p('='), term(sig)),
                lambda v: Eq(v[0], v[2]))


def _atom(sig):
    return lambda toks, i: _atom_at(sig, _at(toks, i))(toks, i)


def _atom_at(sig, t):
    match t.kind, t.text:
        case 'punct', '(':
            return _map(_seq(_p('('), term(sig), _p(')')), lambda v: v[1])
        case 'op', s if s in sig.prefix:
            return _prefix_term(sig, sig.prefix[s])
        case ('id' | 'int'), w if w not in KEYWORDS:
            return _named_term(sig, t)
        case _:
            return _fail(t, f"expected term, found {_desc(t)}")


def _prefix_term(sig, kernel):
    arg = _seq(_tok('op'), _atom(sig))
    return _map(arg, lambda v: App(kernel, (v[1],)))


def _named_term(sig, t):
    return lambda toks, i: _bind(
        _qualified(toks, i), lambda n, j: _name(sig, t, n)(toks, j))


def _name(sig, t, name):
    if name in sig.vars:
        return _ok(Var(name))
    if name in sig.funs:
        return _call(sig, name)
    return _fail(t, f"undeclared name {name!r}")


def _call(sig, name):
    kernel, arity = sig.funs[name]
    if arity == 0:
        return _ok(App(kernel))
    args = _seq(_p('('), _sep1(term(sig), _p(',')), _p(')'))
    return _arity(name, kernel, arity, _map(args, lambda v: v[1]))


def _arity(name, kernel, arity, p):
    def run(toks, i):
        return _bind(p(toks, i), lambda args, j: (
            (App(kernel, args), j) if len(args) == arity else
            _err(toks, i, f"{name} takes {arity} argument(s), "
                          f"got {len(args)}")))
    return run


def _infix_op(sig, toks, i):
    t = _at(toks, i)
    if t.kind != 'op':
        return None
    return sig.infix.get(t.text) or Err(
        t.line, t.col, f"undeclared infix operator {t.text!r}")


def _infix(sig, min_prec, lhs, toks, i, outer):
    op = _infix_op(sig, toks, i)
    if isinstance(op, Err):
        return op
    if op is None or op[1] < min_prec:
        return lhs, i
    return _unchained(outer, op, toks, i) or _operate(
        sig, min_prec, lhs, op, toks, i, outer)


def _operate(sig, min_prec, lhs, op, toks, i, outer):
    kernel, prec, assoc = op
    rhs = term(sig, prec + (assoc != 'infixr'), op)(toks, i + 1)
    return _bind(rhs, lambda r, j: _infix_more(
        sig, min_prec, App(kernel, (lhs, r)), op, toks, j, outer))


def _infix_more(sig, min_prec, t, op, toks, j, outer):
    nxt = _infix_op(sig, toks, j)
    bad = isinstance(nxt, tuple) and _unchained(op, nxt, toks, j)
    return bad or _infix(sig, min_prec, t, toks, j, outer)


def _unchained(a, b, toks, i):
    """An Err if operator b, at i, cannot follow a without
    parentheses: they share a precedence and a is non-associative or
    associates the other way."""
    if a is None or a[1] != b[1] or a[2] == b[2] != 'infix':
        return None
    why = ("the operator before is non-associative" if a[2] == 'infix'
           else "operators of one precedence associate differently")
    return _err(toks, i, why + "; add parentheses")


# -- statements -------------------------------------------------------

def parse(sig: Signature, toks: tuple):
    """Parse one statement's tokens: a statement or Err."""
    stmt = _seq(_statement(sig, toks[0]), _end)
    return _bind(stmt(toks, 0), lambda v, _: v[0])


def _statement(sig, head):
    if head.kind == 'int':
        return _step(sig)
    other = _fail(head, f"expected a statement, found {head.text!r}")
    if head.kind != 'id':
        return other
    return _statements(sig).get(head.text, other)


def _statements(sig):
    named = {w: _named(sig, w, c) for w, c in
             (('axiom', Axiom), ('theorem', Claim),
              ('conjecture', Conjecture))}
    return {**named, 'proof': _proof, 'qed': _qed, 'const': _const,
            'fun': _fun, 'import': _import}


def _proof(toks, i):
    """proof, or proof NAME for a conjecture."""
    if i + 1 == len(toks):
        return _map(_kw('proof'), lambda _: Proof())(toks, i)
    p = _seq(_kw('proof'), _qualified)
    return _map(p, lambda v: Proof(v[1]))(toks, i)


_qed = _map(_kw('qed'), lambda _: Qed())


_const = _map(_seq(_kw('const'), _many1(_part)), lambda v: Const(v[1]))


def _named(sig, word, cls):
    head = _seq(_kw(word), _ident, _binders, _p(':'))
    return lambda toks, i: _bind(head(toks, i), lambda v, j: _map(
        equation(scope(sig, v[2])), lambda eq: cls(v[1], v[2], eq))(toks, j))


def _binders(toks, i):
    if not _is(toks, i, '('):
        return (), i
    p = _seq(_p('('), _many1(_ident), _p(')'))
    return _map(p, lambda v: v[1])(toks, i)


def scope(sig: Signature, names) -> Signature:
    """sig with exactly the variables names in scope."""
    return replace(sig, vars=frozenset(names))


def _symbol(toks, i):
    def check(t, j):
        sym = t.text[1:-1]
        if _OP.fullmatch(sym):
            return sym, j
        return Err(t.line, t.col, f"{t.text} is not an operator symbol")
    return _bind(_tok('str', what='quoted operator')(toks, i), check)


def _fixity(toks, i):
    word = _at(toks, i).text
    if word in ('infix', 'infixl', 'infixr'):
        p = _seq(_kw(word), _int, _symbol)
        return _map(p, lambda v: (word, v[1], v[2]))(toks, i)
    if word == 'prefix':
        p = _seq(_kw(word), _symbol)
        return _map(p, lambda v: (word, None, v[1]))(toks, i)
    return (), i


_fun = _map(_seq(_kw('fun'), _ident, _tok('op', '/'), _int, _fixity),
            lambda v: Fun(v[1], v[3], v[4]))


def _alias(toks, i):
    if not _is(toks, i, 'as'):
        return None, i
    return _map(_seq(_kw('as'), _ident), lambda v: v[1])(toks, i)


def _hiding(toks, i):
    if not _is(toks, i, 'hiding'):
        return (), i
    return _map(_seq(_kw('hiding'), _many1(_symbol)),
                lambda v: v[1])(toks, i)


_import = _map(_seq(_kw('import'), _tok('str', what='quoted path'), _alias,
                    _hiding),
               lambda v: Import(v[1].text[1:-1], v[2], v[3]))


def _step(sig):
    p = _seq(_int, _p('.'), equation(sig), _kw('by'), _justification(sig))
    return _map(p, lambda v: Step(v[0], v[2], *v[4]))


_ref = _alt(_int, _qualified)


def _justification(sig):
    def run(toks, i):
        t = _at(toks, i)
        if t.text == 'subst':
            return _err(toks, i, "write a substitution as P[x := t, ...]")
        if t.kind == 'id' and t.text in RULES:
            return _rule(t)(toks, i + 1)
        return _cite(sig, t)(toks, i)
    return run


def _rule(t):
    return _map(_many(_ref), lambda refs: (t.text, refs, (), t.line, t.col))


def _cite(sig, t):
    """A premise by itself, or with a substitution: the subst rule."""
    return _map(_seq(_ref, _sigma(sig)), lambda v: (
        'subst' if v[1] else 'cite', (v[0],), v[1], t.line, t.col))


def _var(toks, i):
    """A variable of the cited premise, so not one in scope here."""
    return _bind(_ident(toks, i), lambda n, j: (n, j) if n not in KEYWORDS
                 else _err(toks, i, f"{n!r} is not a variable"))


def _sigma(sig):
    bind = _map(_seq(_var, _p(':='), term(sig)),
                lambda v: (v[0], v[2]))
    body = _map(_seq(_p('['), _sep1(bind, _p(',')), _p(']')),
                lambda v: v[1])
    return lambda toks, i: body(toks, i) if _is(toks, i, '[') else ((), i)


# -- printer ----------------------------------------------------------

def variables(t) -> tuple:
    """The variables of a term or equation, in order, each once."""
    match t:
        case Var(name):
            return (name,)
        case App(_, args):
            return tuple(dict.fromkeys(v for a in args
                                       for v in variables(a)))
        case Eq(lhs, rhs):
            return tuple(dict.fromkeys(variables(lhs) + variables(rhs)))


def _name_of(sig, kernel):
    names = [n for n, (k, _) in sig.funs.items() if k == kernel]
    return min(names, key=len) if names else kernel


def _infix_symbol(sig, kernel):
    return next((s for s, (k, _, _) in sig.infix.items() if k == kernel),
                None)


def _prefix_symbol(sig, kernel):
    return next((s for s, k in sig.prefix.items() if k == kernel), None)


def _symbol_of(sig, t):
    match t:
        case App(fn, (_, _)):
            return _infix_symbol(sig, fn)
        case App(fn, (_,)):
            return _prefix_symbol(sig, fn)
        case _:
            return None


def _operand(sig, t):
    s = show(sig, t)
    return f"({s})" if _symbol_of(sig, t) else s


def show(sig: Signature, t) -> str:
    match t:
        case Var(name):
            return name
        case App(fn, ()):
            return _name_of(sig, fn)
        case App(_, args) if _symbol_of(sig, t):
            return _show_op(sig, _symbol_of(sig, t), args)
        case App(fn, args):
            inner = ', '.join(show(sig, a) for a in args)
            return f"{_name_of(sig, fn)}({inner})"


def _show_op(sig, sym, args):
    if len(args) == 2:
        return f"{_operand(sig, args[0])} {sym} {_operand(sig, args[1])}"
    return f"{sym}{_operand(sig, args[0])}"


def show_eq(sig: Signature, eq: Eq) -> str:
    return f"{show(sig, eq.lhs)} = {show(sig, eq.rhs)}"
