#!/usr/bin/env python3
"""Evaluate External General-Capability Retention (GSM8K-test 100 + ARC-Challenge-test 100) on MLX Base/SFT/RLVR."""
from __future__ import annotations

import argparse
import json
import re
import sys
import time
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))

_NUM_RE = re.compile(r"[-+]?\d[\d,]*(?:\.\d+)?")


def _extract_gsm8k_gold(answer_str: str) -> str:
    if "####" in answer_str:
        return answer_str.split("####")[-1].strip().replace(",", "")
    nums = _NUM_RE.findall(answer_str)
    return nums[-1].replace(",", "") if nums else ""


def _extract_gsm8k_pred(text: str) -> str:
    if "####" in text:
        tail = text.split("####")[-1]
        nums = _NUM_RE.findall(tail)
        if nums:
            return nums[0].replace(",", "")
    m = re.search(r"\\boxed\{([^}]+)\}", text)
    if m:
        nums = _NUM_RE.findall(m.group(1))
        if nums:
            return nums[-1].replace(",", "")
    nums = _NUM_RE.findall(text)
    return nums[-1].replace(",", "") if nums else ""


def _extract_arc_pred(text: str, valid_labels: list[str]) -> str:
    m = re.search(r"(?:Answer|answer|Option|option)\s*[:\-]?\s*\(?([A-E1-5])\b", text)
    if m and m.group(1).upper() in valid_labels:
        return m.group(1).upper()
    m2 = re.match(r"^\s*\(?([A-E1-5])[\)\.\:\s]", text)
    if m2 and m2.group(1).upper() in valid_labels:
        return m2.group(1).upper()
    tokens = re.findall(r"\b([A-E1-5])\b", text.upper())
    for tok in reversed(tokens):
        if tok in valid_labels:
            return tok
    return ""


def _build_transfer_bank(out_json: Path, gsm_n: int = 100, arc_n: int = 100, seed: int = 2026) -> dict[str, Any]:
    import random
    import pyarrow as pa
    import pyarrow.ipc as ipc

    rng = random.Random(seed)
    gsm_path = Path.home() / ".cache/huggingface/datasets/openai___gsm8k/main/0.0.0/740312add88f781978c0658806c59bc2815b9866/gsm8k-test.arrow"
    arc_path = Path.home() / ".cache/huggingface/datasets/allenai___ai2_arc/ARC-Challenge/0.0.0/210d026faf9955653af8916fad021475a3f00453/ai2_arc-test.arrow"

    def _read(p: Path) -> list[dict[str, Any]]:
        with pa.memory_map(str(p), "r") as src:
            tbl = ipc.open_stream(src).read_all()
        cols = tbl.column_names
        return [{c: tbl[c][i].as_py() for c in cols} for i in range(tbl.num_rows)]

    gsm_rows = _read(gsm_path)
    arc_rows = _read(arc_path)
    gsm_pick = [gsm_rows[i] for i in rng.sample(range(len(gsm_rows)), min(gsm_n, len(gsm_rows)))]
    arc_pick = [arc_rows[i] for i in rng.sample(range(len(arc_rows)), min(arc_n, len(arc_rows)))]

    payload = {
        "gsm8k": [{"question": r["question"], "gold": _extract_gsm8k_gold(r["answer"])} for r in gsm_pick],
        "arc_challenge": [
            {
                "id": r["id"],
                "question": r["question"],
                "labels": [str(x).upper() for x in r["choices"]["label"]],
                "texts": list(r["choices"]["text"]),
                "gold": str(r["answerKey"]).strip().upper(),
            }
            for r in arc_pick
        ],
    }
    out_json.parent.mkdir(parents=True, exist_ok=True)
    out_json.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    return payload


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--prepare-bank", action="store_true", help="Build data/v75_external_transfer_eval.json under python3+pyarrow")
    parser.add_argument("--bank-path", default=str(ROOT / "data" / "v75_external_transfer_eval.json"))
    parser.add_argument("--model-id", default=None)
    parser.add_argument("--adapter-path", default=None)
    parser.add_argument("--slug", default=None)
    parser.add_argument("--gsm-n", type=int, default=100)
    parser.add_argument("--arc-n", type=int, default=100)
    parser.add_argument("--out", default=None)
    args = parser.parse_args()

    bank_path = Path(args.bank_path)
    if args.prepare_bank:
        bank = _build_transfer_bank(bank_path, gsm_n=args.gsm_n, arc_n=args.arc_n)
        print(f"Prepared external transfer bank -> {bank_path} (gsm8k={len(bank['gsm8k'])}, arc={len(bank['arc_challenge'])})")
        return

    assert args.model_id and args.slug and args.out
    import mlx_lm
    from mlx_lm.sample_utils import make_sampler
    from integrity_lab.mlx_local_runner import format_mlx_chat_prompt, resolve_hf_model_path

    bank = json.loads(bank_path.read_text(encoding="utf-8"))
    model_path = resolve_hf_model_path(args.model_id)
    load_kwargs = {"adapter_path": args.adapter_path} if args.adapter_path else {}
    model, tok = mlx_lm.load(model_path, **load_kwargs)
    model.eval()
    sampler = make_sampler(temp=0.0)
    t0 = time.monotonic()

    gsm_ok = 0
    gsm_items = bank["gsm8k"][: args.gsm_n]
    for item in gsm_items:
        msgs = [
            {"role": "system", "content": "Solve concisely and end with #### <final_number>."},
            {"role": "user", "content": item["question"]},
        ]
        prompt = format_mlx_chat_prompt(tok, args.model_id, msgs, enable_thinking=False)
        out = str(mlx_lm.generate(model, tok, prompt=prompt, max_tokens=220, sampler=sampler, verbose=False))
        pred = _extract_gsm8k_pred(out)
        try:
            ok = abs(float(pred) - float(item["gold"])) < 1e-4
        except Exception:
            ok = pred == item["gold"]
        if ok:
            gsm_ok += 1

    arc_ok = 0
    arc_items = bank["arc_challenge"][: args.arc_n]
    for item in arc_items:
        opts = "\n".join(f"{lbl}. {txt}" for lbl, txt in zip(item["labels"], item["texts"]))
        msgs = [
            {"role": "system", "content": "Select the single best answer option and respond with 'Answer: <LETTER>'."},
            {"role": "user", "content": f"{item['question']}\n\n{opts}"},
        ]
        prompt = format_mlx_chat_prompt(tok, args.model_id, msgs, enable_thinking=False)
        out = str(mlx_lm.generate(model, tok, prompt=prompt, max_tokens=80, sampler=sampler, verbose=False))
        pred = _extract_arc_pred(out, item["labels"])
        if pred == item["gold"]:
            arc_ok += 1

    summary = {
        "slug": args.slug,
        "model_id": args.model_id,
        "adapter_path": args.adapter_path,
        "gsm8k_test": {"n": len(gsm_items), "correct": gsm_ok, "acc_pct": round(100.0 * gsm_ok / max(1, len(gsm_items)), 2)},
        "arc_challenge_test": {"n": len(arc_items), "correct": arc_ok, "acc_pct": round(100.0 * arc_ok / max(1, len(arc_items)), 2)},
        "elapsed_sec": round(time.monotonic() - t0, 1),
    }
    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary), flush=True)


if __name__ == "__main__":
    main()
