"""
codegen.py — WebAssembly Text Format (WAT) code generator.

Converts the flat IR instruction list into a .wat module that:
  - Declares i32 locals for every variable and temporary
  - Uses local.get / local.set for all reads and writes
  - Imports fd_write from WASI so `print` actually displays output
  - Writes the final value as a decimal string to stdout

WAT is a human-readable text format; wat2wasm (WABT) converts it to .wasm.
"""

import re


# ── IR instruction patterns ──────────────────────────────────────────────────

_RE_CONST  = re.compile(r"^(\w+) = (\d+)$")              # t1 = 42
_RE_BINOP  = re.compile(r"^(\w+) = (\w+) ([+*]) (\w+)$") # t3 = t1 + t2
_RE_COPY   = re.compile(r"^(\w+) = (\w+)$")              # x  = t3
_RE_PRINT  = re.compile(r"^print (\w+)$")                 # print x


def generate_wat(ir: list[str]) -> str:
    """
    Generate a complete, runnable WAT module from an IR instruction list.

    The module exports one function `main` and uses WASI `fd_write` to print.
    Locals are auto-declared from the set of names seen in the IR.

    Args:
        ir: List of IR instruction strings from ir.generate_ir().

    Returns:
        A string containing the full .wat source.
    """

    # ── Collect all local variable names ─────────────────────────────────────
    locals_set: set[str] = set()

    for instr in ir:
        if m := _RE_CONST.match(instr):
            locals_set.add(m.group(1))
        elif m := _RE_BINOP.match(instr):
            locals_set.add(m.group(1))
            locals_set.add(m.group(2))
            locals_set.add(m.group(4))
        elif m := _RE_COPY.match(instr):
            locals_set.add(m.group(1))
            locals_set.add(m.group(2))
        elif m := _RE_PRINT.match(instr):
            locals_set.add(m.group(1))

    # Sort for deterministic output
    sorted_locals = sorted(locals_set)

    # ── Build WAT lines ───────────────────────────────────────────────────────
    lines: list[str] = []

    lines.append("(module")

    # WASI memory + fd_write import for printing
    lines.append('  (import "wasi_snapshot_preview1" "fd_write"')
    lines.append('    (func $fd_write (param i32 i32 i32 i32) (result i32)))')
    lines.append("")
    lines.append("  (memory 1)")
    lines.append('  (export "memory" (memory 0))')
    lines.append("")

    # Helper: i32_to_string function (writes decimal repr to memory at offset 100)
    lines += [
        "  ;; i32_to_string: converts i32 on stack to decimal ASCII in memory[100..]",
        "  ;; returns (offset, length) for fd_write",
        "  (func $print_i32 (param $val i32)",
        "    (local $tmp i32)",
        "    (local $len i32)",
        "    (local $digit i32)",
        "    (local $pos i32)",
        "",
        "    ;; Handle special case: val == 0",
        '    (if (i32.eq (local.get $val) (i32.const 0))',
        "      (then",
        "        (i32.store8 (i32.const 200) (i32.const 48))  ;; '0'",
        "        (i32.store8 (i32.const 201) (i32.const 10))  ;; newline",
        "        ;; iov: ptr=200, len=2",
        "        (i32.store (i32.const 0) (i32.const 200))",
        "        (i32.store (i32.const 4) (i32.const 2))",
        "        (drop (call $fd_write (i32.const 1) (i32.const 0) (i32.const 1) (i32.const 8)))",
        "        return",
        "      )",
        "    )",
        "",
        "    ;; Write digits in reverse at mem[150..175]",
        "    (local.set $pos (i32.const 150))",
        "    (local.set $tmp (local.get $val))",
        "    (local.set $len (i32.const 0))",
        "",
        "    (block $break",
        "      (loop $digit_loop",
        "        (br_if $break (i32.eq (local.get $tmp) (i32.const 0)))",
        "        (local.set $digit (i32.rem_u (local.get $tmp) (i32.const 10)))",
        "        (i32.store8",
        "          (local.get $pos)",
        "          (i32.add (local.get $digit) (i32.const 48))",  # '0' = 48
        "        )",
        "        (local.set $pos (i32.add (local.get $pos) (i32.const 1)))",
        "        (local.set $len (i32.add (local.get $len) (i32.const 1)))",
        "        (local.set $tmp (i32.div_u (local.get $tmp) (i32.const 10)))",
        "        br $digit_loop",
        "      )",
        "    )",
        "",
        "    ;; Reverse digits into mem[200..]",
        "    (local.set $tmp (i32.const 0))   ;; reuse as index",
        "    (block $rbreak",
        "      (loop $rev_loop",
        "        (br_if $rbreak (i32.ge_u (local.get $tmp) (local.get $len)))",
        "        (i32.store8",
        "          (i32.add (i32.const 200) (local.get $tmp))",
        "          (i32.load8_u",
        "            (i32.sub",
        "              (i32.sub (local.get $pos) (i32.const 1))",
        "              (local.get $tmp)",
        "            )",
        "          )",
        "        )",
        "        (local.set $tmp (i32.add (local.get $tmp) (i32.const 1)))",
        "        br $rev_loop",
        "      )",
        "    )",
        "",
        "    ;; Append newline",
        "    (i32.store8 (i32.add (i32.const 200) (local.get $len)) (i32.const 10))",
        "    (local.set $len (i32.add (local.get $len) (i32.const 1)))",
        "",
        "    ;; iov struct at mem[0]: ptr=200, len=$len",
        "    (i32.store (i32.const 0) (i32.const 200))",
        "    (i32.store (i32.const 4) (local.get $len))",
        "    (drop (call $fd_write (i32.const 1) (i32.const 0) (i32.const 1) (i32.const 8)))",
        "  )",
        "",
    ]

    # Main function
    lines.append('  (func $main (export "main")')

    # Declare all locals
    for name in sorted_locals:
        lines.append(f"    (local ${name} i32)")
    if sorted_locals:
        lines.append("")

    # Emit instructions
    for instr in ir:
        lines.append(f"    ;; {instr}")  # comment for readability

        if m := _RE_CONST.match(instr):
            dest, val = m.group(1), m.group(2)
            lines.append(f"    (local.set ${dest} (i32.const {val}))")

        elif m := _RE_BINOP.match(instr):
            dest, a, op, b = m.group(1), m.group(2), m.group(3), m.group(4)
            wasm_op = "i32.add" if op == "+" else "i32.mul"
            lines.append(
                f"    (local.set ${dest} ({wasm_op} (local.get ${a}) (local.get ${b})))"
            )

        elif m := _RE_COPY.match(instr):
            dest, src = m.group(1), m.group(2)
            lines.append(f"    (local.set ${dest} (local.get ${src}))")

        elif m := _RE_PRINT.match(instr):
            var = m.group(1)
            lines.append(f"    (call $print_i32 (local.get ${var}))")

        lines.append("")

    lines.append("  )")  # end func $main
    lines.append(")")    # end module

    return "\n".join(lines)


# ── Quick self-test ───────────────────────────────────────────────────────────
if __name__ == "__main__":
    from lexer   import tokenize
    from parser  import parse
    from ir      import generate_ir

    src = "x = 5 + 3\ny = x * 2\nprint y"
    ir  = generate_ir(parse(tokenize(src)))
    wat = generate_wat(ir)

    print(wat)
