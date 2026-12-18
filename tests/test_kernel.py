"""Unit tests for the kernel and the term parser."""

import dataclasses
import unittest

from tinyproof import kernel
from tinyproof.check import check
from tinyproof.kernel import App, Eq, KernelError, Refusal, Theorem, Var
from tinyproof.syntax import Err, Signature, parse, show, tokenize

X, Y = Var('x'), Var('y')
E = App('e')
SIG = Signature(vars=frozenset({'x', 'y', 'z'}),
                funs={'e': ('e', 0), 'mul': ('mul', 2), 'inv': ('inv', 1),
                      'neg': ('neg', 1)},
                infix={'*': ('mul', 70, 'infixl')},
                prefix={'-': 'neg'})


def mul(a, b):
    return App('mul', (a, b))


def parse_line(sig, line):
    toks = tokenize(line)
    return toks if isinstance(toks, Err) else parse(sig, toks)


class Kernel(unittest.TestCase):
    def test_theorem_only_from_kernel(self):
        with self.assertRaises(KernelError):
            Theorem(frozenset(), Eq(X, Y))

    def test_key_guards_against_accident_only(self):
        # Known limit (DESIGN.md): a copy carries the key with it.
        forged = dataclasses.replace(kernel.refl(X), concl=Eq(X, Y))
        self.assertEqual(forged.concl, Eq(X, Y))

    def test_refl(self):
        self.assertEqual(kernel.refl(X).concl, Eq(X, X))

    def test_symm(self):
        th = kernel.symm(kernel.axiom(Eq(X, E)))
        self.assertEqual(th.concl, Eq(E, X))

    def test_trans(self):
        a, b = kernel.axiom(Eq(X, E)), kernel.axiom(Eq(E, Y))
        self.assertEqual(kernel.trans(a, b).concl, Eq(X, Y))

    def test_trans_refuses_mismatch(self):
        a = kernel.axiom(Eq(X, E))
        self.assertIsInstance(kernel.trans(a, a), Refusal)

    def test_cong(self):
        a, b = kernel.axiom(Eq(X, E)), kernel.refl(Y)
        th = kernel.cong('mul', (a, b))
        self.assertEqual(th.concl, Eq(mul(X, Y), mul(E, Y)))

    def test_derivation_is_recorded(self):
        a = kernel.axiom(Eq(X, E))
        th = kernel.trans(kernel.symm(a), a)
        self.assertEqual(th.by.rule, 'trans')
        self.assertIs(th.by.premises[1], a)
        self.assertEqual(th.by.premises[0].by.premises, (a,))

    def test_derivation_not_compared(self):
        self.assertEqual(kernel.refl(X), kernel.subst(kernel.refl(Y),
                                                      {'y': X}))

    def test_subst_is_simultaneous(self):
        th = kernel.subst(kernel.axiom(Eq(mul(X, Y), X)), {'x': Y, 'y': X})
        self.assertEqual(th.concl, Eq(mul(Y, X), Y))


class Parser(unittest.TestCase):
    def eq(self, line):
        return parse_line(SIG, 'axiom a (x y z): ' + line).eq

    def test_left_assoc(self):
        self.assertEqual(self.eq('x * y * x = x').lhs, mul(mul(X, Y), X))

    def test_prefix_binds_tighter(self):
        self.assertEqual(self.eq('-x * y = x').lhs,
                         mul(App('neg', (X,)), Y))

    def test_sugar_is_a_function(self):
        self.assertEqual(self.eq('mul(x, y) = x * y').lhs,
                         self.eq('mul(x, y) = x * y').rhs)

    def test_show_round_trip(self):
        t = self.eq('-(x * inv(y)) * e = x').lhs
        self.assertEqual(self.eq(show(SIG, t) + ' = x').lhs, t)

    def test_error_column(self):
        self.assertEqual(parse_line(SIG, 'axiom a (x y): x + y = x'),
                         Err(1, 18, "undeclared infix operator '+'"))


class Check(unittest.TestCase):
    def test_import_without_loader_is_reported(self):
        msgs = [d.msg for d in check('import "m.tp"').diags]
        self.assertEqual(msgs[0], 'm.tp: no loader for imports')


if __name__ == '__main__':
    unittest.main()
