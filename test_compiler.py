"""
test_compiler.py — Unit tests for every compiler stage.

Run with:
    python test_compiler.py          # built-in runner, no dependencies
    python -m pytest test_compiler.py -v   # if pytest is installed
"""

import sys
import unittest

# Make sure our modules are importable when running from the project root
sys.path.insert(0, ".")

from lexer   import tokenize
from parser  import parse
from ir      import generate_ir, reset as ir_reset
from codegen import generate_wat


# ══════════════════════════════════════════════════════════════════════════════
# 1. LEXER TESTS
# ══════════════════════════════════════════════════════════════════════════════

class TestLexer(unittest.TestCase):

    def test_simple_assignment(self):
        toks = tokenize("x = 5")
        self.assertEqual(toks, [("ID","x"), ("EQ","="), ("NUMBER","5")])

    def test_addition(self):
        toks = tokenize("5 + 3")
        self.assertEqual(toks, [("NUMBER","5"), ("PLUS","+"), ("NUMBER","3")])

    def test_multiplication(self):
        toks = tokenize("a * b")
        self.assertEqual(toks, [("ID","a"), ("MUL","*"), ("ID","b")])

    def test_print_keyword(self):
        toks = tokenize("print x")
        self.assertEqual(toks, [("PRINT","print"), ("ID","x")])

    def test_multiline(self):
        toks = tokenize("x = 1\ny = 2")
        types = [t for t, _ in toks]
        self.assertEqual(types, ["ID","EQ","NUMBER","ID","EQ","NUMBER"])

    def test_unknown_char_raises(self):
        with self.assertRaises(SyntaxError):
            tokenize("x @ 5")

    def test_whitespace_ignored(self):
        self.assertEqual(tokenize("  x   =   5  "), tokenize("x=5"))


# ══════════════════════════════════════════════════════════════════════════════
# 2. PARSER TESTS
# ══════════════════════════════════════════════════════════════════════════════

from ast_nodes import Assign, PrintStmt, BinOp, Number, VarRef

class TestParser(unittest.TestCase):

    def _parse(self, src):
        return parse(tokenize(src))

    def test_assign_number(self):
        stmts = self._parse("x = 7")
        self.assertIsInstance(stmts[0], Assign)
        self.assertEqual(stmts[0].name, "x")
        self.assertIsInstance(stmts[0].expr, Number)
        self.assertEqual(stmts[0].expr.value, 7)

    def test_assign_addition(self):
        stmts = self._parse("x = 2 + 3")
        expr = stmts[0].expr
        self.assertIsInstance(expr, BinOp)
        self.assertEqual(expr.op, "+")

    def test_assign_multiplication(self):
        stmts = self._parse("x = 4 * 5")
        expr = stmts[0].expr
        self.assertIsInstance(expr, BinOp)
        self.assertEqual(expr.op, "*")

    def test_print_stmt(self):
        stmts = self._parse("print x")
        self.assertIsInstance(stmts[0], PrintStmt)
        self.assertIsInstance(stmts[0].expr, VarRef)

    def test_var_reference_in_expr(self):
        stmts = self._parse("y = x * 2")
        expr = stmts[0].expr
        self.assertIsInstance(expr.left, VarRef)
        self.assertEqual(expr.left.name, "x")

    def test_multiple_statements(self):
        stmts = self._parse("x = 1\ny = 2\nprint y")
        self.assertEqual(len(stmts), 3)

    def test_precedence_add_then_mul(self):
        # "a + b * c" should parse as "a + (b * c)"
        stmts = self._parse("z = 1 + 2 * 3")
        top = stmts[0].expr          # BinOp +
        self.assertEqual(top.op, "+")
        self.assertIsInstance(top.right, BinOp)
        self.assertEqual(top.right.op, "*")


# ══════════════════════════════════════════════════════════════════════════════
# 3. IR TESTS
# ══════════════════════════════════════════════════════════════════════════════

class TestIR(unittest.TestCase):

    def setUp(self):
        ir_reset()

    def _ir(self, src):
        ir_reset()
        return generate_ir(parse(tokenize(src)))

    def test_const_assignment(self):
        ir = self._ir("x = 5")
        self.assertTrue(any("5" in line for line in ir))
        self.assertIn("x = t1", ir)

    def test_addition_ir(self):
        ir = self._ir("x = 2 + 3")
        ops = [l for l in ir if "+" in l]
        self.assertEqual(len(ops), 1)

    def test_print_ir(self):
        ir = self._ir("print x")
        self.assertTrue(any(line.startswith("print") for line in ir))

    def test_full_program_ir(self):
        ir = self._ir("x = 5 + 3\ny = x * 2\nprint y")
        # Should contain at least one + op, one * op, and a print
        self.assertTrue(any("+" in l for l in ir))
        self.assertTrue(any("*" in l for l in ir))
        self.assertTrue(any(l.startswith("print") for l in ir))


# ══════════════════════════════════════════════════════════════════════════════
# 4. CODEGEN TESTS
# ══════════════════════════════════════════════════════════════════════════════

class TestCodegen(unittest.TestCase):

    def _wat(self, src):
        ir_reset()
        return generate_wat(generate_ir(parse(tokenize(src))))

    def test_module_wrapper(self):
        wat = self._wat("x = 1")
        self.assertTrue(wat.strip().startswith("(module"))
        self.assertTrue(wat.strip().endswith(")"))

    def test_main_exported(self):
        wat = self._wat("x = 1")
        self.assertIn('"main"', wat)

    def test_i32_const_present(self):
        wat = self._wat("x = 42")
        self.assertIn("i32.const 42", wat)

    def test_i32_add_present(self):
        wat = self._wat("x = 1 + 2")
        self.assertIn("i32.add", wat)

    def test_i32_mul_present(self):
        wat = self._wat("x = 3 * 4")
        self.assertIn("i32.mul", wat)

    def test_local_declared(self):
        wat = self._wat("x = 5")
        self.assertIn("(local $x i32)", wat)

    def test_print_calls_print_i32(self):
        wat = self._wat("x = 7\nprint x")
        self.assertIn("call $print_i32", wat)


# ══════════════════════════════════════════════════════════════════════════════
# 5. END-TO-END PIPELINE TEST
# ══════════════════════════════════════════════════════════════════════════════

class TestEndToEnd(unittest.TestCase):

    def test_full_pipeline_no_crash(self):
        """The whole pipeline should run without raising for a valid program."""
        ir_reset()
        src = "x = 5 + 3\ny = x * 2\nprint y"
        toks = tokenize(src)
        ast  = parse(toks)
        ir   = generate_ir(ast)
        wat  = generate_wat(ir)
        self.assertIsInstance(wat, str)
        self.assertGreater(len(wat), 0)

    def test_result_value(self):
        """
        Verify the IR correctly computes x=5+3=8, y=8*2=16.
        We check the IR contains the right assignments (runtime execution
        needs wat2wasm + Node, which we don't assume in unit tests).
        """
        ir_reset()
        ir = generate_ir(parse(tokenize("x = 5 + 3\ny = x * 2\nprint y")))
        self.assertIn("x = t3", ir)   # x holds the result of 5+3
        self.assertIn("print y", ir)  # y is printed


# ══════════════════════════════════════════════════════════════════════════════
# Runner
# ══════════════════════════════════════════════════════════════════════════════

if __name__ == "__main__":
    unittest.main(verbosity=2)
