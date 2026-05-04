# Sample Chip Spec

This sample project defines a tiny combinational ALU block used to exercise the
ChipForge pipeline.

## Interface

- `a[7:0]`: operand A
- `b[7:0]`: operand B
- `op[1:0]`: operation select
- `y[7:0]`: result

## Operations

- `00`: add
- `01`: subtract
- `10`: bitwise and
- `11`: bitwise xor

