"""View: the state at a line of a file, as text for an editor panel.

The panel shows, most relevant first, the open theorem with the
proof built so far (a tree per step no later step uses yet; one tree
once the proof is done), every error in the file, the facts in scope
there, and the imported modules.
"""

from collections import Counter

from .kernel import App, Eq, Var
from .syntax import show_eq
from .tree import forest, names


def at(steps, line):
    """The state after the last statement that starts on or before
    line; steps is the first part of check.trace's result."""
    return [st for n, st in steps if n <= line][-1]


def render(st, final, name) -> str:
    """st is the state to show; final gives the file's errors."""
    sections = (_goal(st), _errors(final, name), _scope(st), _imports(st))
    return '\n\n'.join('\n'.join(s) for s in sections if s) + '\n'


def _vars(t):
    match t:
        case Var(name):
            return (name,)
        case App(_, args):
            return tuple(v for a in args for v in _vars(a))
        case Eq(lhs, rhs):
            return tuple(dict.fromkeys(_vars(lhs) + _vars(rhs)))


def _statement(sig, name, eq, binders):
    head = f"{name} ({' '.join(binders)})" if binders else name
    return f"{head}: {show_eq(sig, eq)}"


def _scope(st):
    proved = {n for _, n in st.proved}
    facts = [('proved' if n in proved else 'axiom', n, th.concl)
             for n, th in st.env.items() if '.' not in n]
    opened = [('open', n, eq) for _, n, eq in st.opened]
    rows = [f"  {kind:<7}{_statement(st.sig, n, eq, _vars(eq))}"
            for kind, n, eq in facts + opened]
    return ['in scope'] + (rows or ['  (none)'])


def _imports(st):
    names = [n for n in [*st.sig.funs, *st.env] if '.' in n]
    aliases = dict.fromkeys(n.split('.')[0] for n in names)
    facts = Counter(n.split('.')[0] for n in st.env if '.' in n)
    rows = [f"  {a}: {facts[a]} fact(s)" for a in aliases]
    return ['imported'] + rows if rows else []


def _goal(st):
    g = st.goal
    if g is None:
        return ['goal', '  (none)']
    steps = ['  ' + r for r in forest(st.sig, g.steps, names(st.env))]
    errs = [f"  error {d.line}:{d.col}: {d.msg}" for d in st.diags
            if d.file == st.path and d.line >= g.line]
    note = ['  (later steps are not checked)'] * g.failed
    head = 'goal ' + (_statement(st.sig, g.name, g.eq, g.vars) if g.eq
                      else f"{g.name}: no such conjecture")
    return [head] + steps + errs + note


def _errors(final, name):
    rows = [f"  {name if d.file == final.path else d.file}:"
            f"{d.line}:{d.col}: {d.msg}" for d in final.diags]
    return ['errors'] + (rows or ['  (none)'])
