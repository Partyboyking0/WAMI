(module
  (import "wasi_snapshot_preview1" "fd_write"
    (func $fd_write (param i32 i32 i32 i32) (result i32)))

  (memory 1)
  (export "memory" (memory 0))

  ;; i32_to_string: converts i32 on stack to decimal ASCII in memory[100..]
  ;; returns (offset, length) for fd_write
  (func $print_i32 (param $val i32)
    (local $tmp i32)
    (local $len i32)
    (local $digit i32)
    (local $pos i32)

    ;; Handle special case: val == 0
    (if (i32.eq (local.get $val) (i32.const 0))
      (then
        (i32.store8 (i32.const 200) (i32.const 48))  ;; '0'
        (i32.store8 (i32.const 201) (i32.const 10))  ;; newline
        ;; iov: ptr=200, len=2
        (i32.store (i32.const 0) (i32.const 200))
        (i32.store (i32.const 4) (i32.const 2))
        (drop (call $fd_write (i32.const 1) (i32.const 0) (i32.const 1) (i32.const 8)))
        return
      )
    )

    ;; Write digits in reverse at mem[150..175]
    (local.set $pos (i32.const 150))
    (local.set $tmp (local.get $val))
    (local.set $len (i32.const 0))

    (block $break
      (loop $digit_loop
        (br_if $break (i32.eq (local.get $tmp) (i32.const 0)))
        (local.set $digit (i32.rem_u (local.get $tmp) (i32.const 10)))
        (i32.store8
          (local.get $pos)
          (i32.add (local.get $digit) (i32.const 48))
        )
        (local.set $pos (i32.add (local.get $pos) (i32.const 1)))
        (local.set $len (i32.add (local.get $len) (i32.const 1)))
        (local.set $tmp (i32.div_u (local.get $tmp) (i32.const 10)))
        br $digit_loop
      )
    )

    ;; Reverse digits into mem[200..]
    (local.set $tmp (i32.const 0))   ;; reuse as index
    (block $rbreak
      (loop $rev_loop
        (br_if $rbreak (i32.ge_u (local.get $tmp) (local.get $len)))
        (i32.store8
          (i32.add (i32.const 200) (local.get $tmp))
          (i32.load8_u
            (i32.sub
              (i32.sub (local.get $pos) (i32.const 1))
              (local.get $tmp)
            )
          )
        )
        (local.set $tmp (i32.add (local.get $tmp) (i32.const 1)))
        br $rev_loop
      )
    )

    ;; Append newline
    (i32.store8 (i32.add (i32.const 200) (local.get $len)) (i32.const 10))
    (local.set $len (i32.add (local.get $len) (i32.const 1)))

    ;; iov struct at mem[0]: ptr=200, len=$len
    (i32.store (i32.const 0) (i32.const 200))
    (i32.store (i32.const 4) (local.get $len))
    (drop (call $fd_write (i32.const 1) (i32.const 0) (i32.const 1) (i32.const 8)))
  )

  (func $main (export "main")
    (local $t1 i32)
    (local $t2 i32)
    (local $t3 i32)
    (local $t4 i32)
    (local $t5 i32)
    (local $x i32)
    (local $y i32)

    ;; t1 = 5
    (local.set $t1 (i32.const 5))

    ;; t2 = 3
    (local.set $t2 (i32.const 3))

    ;; t3 = t1 + t2
    (local.set $t3 (i32.add (local.get $t1) (local.get $t2)))

    ;; x = t3
    (local.set $x (local.get $t3))

    ;; t4 = 2
    (local.set $t4 (i32.const 2))

    ;; t5 = x * t4
    (local.set $t5 (i32.mul (local.get $x) (local.get $t4)))

    ;; y = t5
    (local.set $y (local.get $t5))

    ;; print y
    (call $print_i32 (local.get $y))

  )
)