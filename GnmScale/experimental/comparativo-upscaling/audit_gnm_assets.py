#!/usr/bin/env python3
"""Static audit of the known GnmScale FBSR/FSR model assets.

This checks file presence, manifest-to-asset references, FP32 weight lengths,
and the GNM compute-shader container header. It does NOT validate shader ISA,
resource bindings, numerical correctness, runtime compatibility, or PS4 output.
"""
from __future__ import annotations

import json
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
MODELS = ROOT / "GnmScale" / "models"
HEADER_OFFSET = 36
GNM_MAGIC = b"Shdr"
GNM_STAGE_COMPUTE = 4
GNM_TARGET_PS4_BASE = 1


def read_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def check_shader(path: Path, errors: list[str]) -> dict:
    if not path.is_file():
        errors.append(f"missing shader: {path}")
        return {"file": str(path), "ok": False}
    data = path.read_bytes()
    ok = len(data) >= HEADER_OFFSET + 16
    if not ok:
        errors.append(f"shader too short: {path} ({len(data)} bytes)")
        return {"file": str(path), "bytes": len(data), "ok": False}
    header = data[HEADER_OFFSET : HEADER_OFFSET + 16]
    magic = header[:4]
    major, minor = struct.unpack_from("<HH", header, 4)
    stage, header_dwords, auxdata, target_mode = struct.unpack_from("<BBBB", header, 8)
    checks = {
        "magic": magic == GNM_MAGIC,
        "compute_stage": stage == GNM_STAGE_COMPUTE,
        "ps4_base_target": target_mode == GNM_TARGET_PS4_BASE,
    }
    if not all(checks.values()):
        errors.append(f"invalid GNM header in {path}: {checks}")
    return {
        "file": str(path.relative_to(ROOT)),
        "bytes": len(data),
        "magic_offset": HEADER_OFFSET,
        "version": f"{major}.{minor}",
        "stage": stage,
        "header_dwords": header_dwords,
        "auxdata": auxdata,
        "target_mode": target_mode,
        "checks": checks,
        "ok": all(checks.values()),
    }


def check_weights(base: Path, filename: str | None, expected_floats: int | None,
                  errors: list[str]) -> dict | None:
    if filename is None:
        return None
    path = base / filename
    if not path.is_file():
        errors.append(f"missing weights: {path}")
        return {"file": str(path), "ok": False}
    size = path.stat().st_size
    expected_bytes = expected_floats * 4 if expected_floats is not None else None
    ok = expected_bytes is None or size == expected_bytes
    if not ok:
        errors.append(
            f"weights size mismatch: {path} is {size} bytes, expected {expected_bytes}"
        )
    return {
        "file": str(path.relative_to(ROOT)),
        "bytes": size,
        "floats_fp32": size // 4 if size % 4 == 0 else None,
        "expected_floats": expected_floats,
        "ok": ok,
    }


def audit_fbsr_v3(errors: list[str]) -> dict:
    base = MODELS / "fbsr-v3" / "fp16"
    manifest = read_json(base / "manifest.json")
    shaders = []
    for shader_name in manifest.get("kernels", {}).values():
        shaders.append(check_shader(base / Path(shader_name).with_suffix(".sb"), errors))
    weights = check_weights(
        base, manifest.get("weights_file"), manifest.get("total_floats"), errors
    )
    return {
        "model": "fbsr-v3",
        "engine": manifest.get("engine"),
        "kernel_count_manifest": len(manifest.get("kernels", {})),
        "shader_count_checked": len(shaders),
        "shaders": shaders,
        "weights": weights,
    }


def audit_single_pass(model_dir: str, errors: list[str]) -> dict:
    base = MODELS / model_dir / "fp16"
    manifest = read_json(base / "manifest.json")
    passes = manifest.get("passes", [])
    shaders = []
    expected_floats = None
    for item in passes:
        shaders.append(check_shader(base / Path(item["shader"]).with_suffix(".sb"), errors))
        if item.get("weights_float_count") is not None:
            expected_floats = item["weights_float_count"]
    weights = check_weights(base, manifest.get("weights_file"), expected_floats, errors)
    return {
        "model": model_dir,
        "pass_count_manifest": len(passes),
        "shader_count_checked": len(shaders),
        "shaders": shaders,
        "weights": weights,
    }


def main() -> int:
    errors: list[str] = []
    results = [
        audit_fbsr_v3(errors),
        audit_single_pass("fbsr3-pico-fidelity-femto", errors),
        audit_single_pass("fsr1-rcas", errors),
    ]
    report = {
        "root": str(ROOT),
        "checks": [
            "manifest references",
            "shader file existence",
            "GNM Shdr magic at offset 36",
            "compute stage (4)",
            "PS4 base target mode (1)",
            "FP32 weights byte count",
        ],
        "models": results,
        "errors": errors,
        "result": "PASS" if not errors else "FAIL",
        "limitations": [
            "Does not disassemble or validate GCN ISA.",
            "Does not validate descriptor/resource bindings against GnmScale.",
            "Does not validate CRC or every internal shader table.",
            "Does not run the shader or verify image quality/performance on PS4.",
        ],
    }
    print(json.dumps(report, indent=2))
    return 0 if not errors else 1


if __name__ == "__main__":
    sys.exit(main())
