#!/usr/bin/env python3
"""Static validator for the public Femto reference assets; does not validate runtime ABI."""
import argparse
import json
import math
import os
import struct
import sys

def fail(message):
    print("FAIL:", message)
    raise SystemExit(1)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--manifest", required=True)
    ap.add_argument("--weights", required=True)
    ap.add_argument("--shader", required=True)
    args = ap.parse_args()

    with open(args.manifest, "r", encoding="utf-8") as f:
        m = json.load(f)
    p = m.get("passes", [])
    if len(p) != 1 or p[0].get("type") != "conv_fused_residual":
        fail("manifest is not the expected single conv_fused_residual pass")
    if m.get("threadgroup") != [8, 8, 1]:
        fail("unexpected threadgroup")
    if p[0].get("weights_float_count") != 168:
        fail("unexpected declared weight count")
    if p[0].get("intensity_float_offset") != 148 or p[0].get("intensity_float_count") != 20:
        fail("unexpected intensity range")

    raw = open(args.weights, "rb").read()
    expected = 168 * 4
    if len(raw) != expected:
        fail(f"weights size {len(raw)} bytes; expected {expected}")
    vals = struct.unpack("<168f", raw)
    if not all(math.isfinite(x) for x in vals):
        fail("weights contain NaN or infinity")

    sb = open(args.shader, "rb").read()
    if len(sb) < 64:
        fail("shader file too small")
    if sb[36:40] != b"Shdr":
        fail("GNM Shdr marker not found at offset 36 (repository's wrapped asset layout)")
    # The repo's audit expects a GNM header in its known wrapper layout.
    # This check is not a full parser and must not be used as proof of executable code.
    print("PASS: manifest shape, 168 finite FP32 weights, and expected GNM marker.")
    print("LIMIT: no ISA/CRC/binding/dispatch/runtime validation was performed.")
    print("LIMIT: this validates the reference files, not net_fused_candidate.hlsl.")

if __name__ == "__main__":
    main()
