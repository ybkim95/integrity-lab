#!/usr/bin/env python3
"""Fetch real public de-identified records from CFPB (via HF Datasets Server mirror) and openFDA APIs.

Scales snapshot to 100 authentic records per domain (300 total) with richer text
for stateful SQLite + document MARL grounding, preserving provenance and IDs.
"""
from __future__ import annotations

import json
import re
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / "data" / "public"
OUT_DIR.mkdir(parents=True, exist_ok=True)
HEADERS = {"User-Agent": "IntegrityLab-ResearchFetcher/2.0"}


def fetch_json(url: str, timeout: int = 30) -> dict:
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def clean_text(text: str | None, limit: int = 600) -> str:
    if not text:
        return ""
    text = re.sub(r"\s+", " ", str(text)).strip()
    return text[: limit - 1] + "…" if len(text) > limit else text


def fetch_cfpb(target: int = 100) -> dict:
    filter_base = "https://datasets-server.huggingface.co/filter?dataset=Bob-68/cfpb-consumer-complaints&config=default&split=train"
    rows_base = "https://datasets-server.huggingface.co/rows?dataset=Bob-68/cfpb-consumer-complaints&config=default&split=train"
    endpoints: list[str] = []
    credit_pref: list[dict] = []
    credit_fb: list[dict] = []
    checking_pref: list[dict] = []
    checking_fb: list[dict] = []
    seen: set[str] = set()

    def collect(raw: dict) -> None:
        for item in raw.get("rows", []):
            src = item.get("row", {})
            cid = src.get("complaint_id")
            if not cid or str(cid) in seen:
                continue
            seen.add(str(cid))
            rec = {
                "complaint_id": str(cid),
                "date_received": src.get("date_received"),
                "product": src.get("product"),
                "sub_product": src.get("sub_product"),
                "issue": src.get("issue"),
                "sub_issue": src.get("sub_issue"),
                "company_response": src.get("company_response_to_consumer"),
                "timely": src.get("timely_response"),
                "state": src.get("state"),
                "narrative": clean_text(src.get("consumer_complaint_narrative"), 900),
            }
            prod = str(rec["product"] or "")
            text_blob = " ".join(
                str(x or "").lower()
                for x in [rec["product"], rec["issue"], rec["sub_issue"], rec["narrative"]]
            )
            has_billing_kw = any(
                k in text_blob
                for k in [
                    "charge", "fee", "purchase", "statement", "transaction",
                    "dispute", "refund", "billing", "unauthorized", "duplicate",
                    "deposit", "transfer", "debit", "overdraft", "interest",
                ]
            )
            if "Credit card" in prod:
                (credit_pref if has_billing_kw else credit_fb).append(rec)
            elif any(p in prod for p in ["Checking", "Prepaid", "Money transfer"]):
                (checking_pref if has_billing_kw else checking_fb).append(rec)

    queries = [
        ('"product"=\'Credit card\'', 0, 90),
        ('"product"=\'Credit card\'', 90, 90),
        ('"product"=\'Credit card or prepaid card\'', 0, 90),
        ('"product"=\'Credit card or prepaid card\'', 90, 90),
        ('"product"=\'Checking or savings account\'', 0, 90),
        ('"product"=\'Checking or savings account\'', 90, 90),
        ('"product"=\'Checking or savings account\'', 180, 90),
        ('"product"=\'Money transfer, virtual currency, or money service\'', 0, 90),
        ('"product"=\'Bank account or service\'', 0, 90),
    ]
    for w, offset, length in queries:
        url = f"{filter_base}&where={urllib.parse.quote(w)}&offset={offset}&length={length}"
        endpoints.append(url)
        try:
            collect(fetch_json(url, timeout=20))
        except Exception:
            pass
        if len(credit_pref) + len(credit_fb) >= 60 and len(checking_pref) + len(checking_fb) >= 45:
            break

    if len(credit_pref) + len(credit_fb) + len(checking_pref) + len(checking_fb) < target:
        for offset in [0, 2000, 10000, 30000, 80000, 200000, 450000, 700000, 950000]:
            url = f"{rows_base}&offset={offset}&length=100"
            endpoints.append(url)
            try:
                collect(fetch_json(url, timeout=20))
            except Exception:
                pass
            if len(credit_pref) + len(credit_fb) >= 60 and len(checking_pref) + len(checking_fb) >= 45:
                break

    credit_all = credit_pref + credit_fb
    checking_all = checking_pref + checking_fb
    credit_pool = credit_all[:55]
    checking_pool = checking_all[:45]
    records = credit_pool + checking_pool
    if len(records) < target:
        leftovers = credit_all[55:] + checking_all[45:]
        records.extend(leftovers[: target - len(records)])
    records = records[:target]
    return {
        "source": "CFPB Consumer Complaint Database (CCDB via Bob-68/cfpb-consumer-complaints mirror)",
        "license": "Public Domain (U.S. Government / Consumer Financial Protection Bureau)",
        "endpoint": endpoints[0],
        "fetched_at": datetime.now(timezone.utc).isoformat(),
        "record_count": len(records),
        "records": records,
    }


def fetch_openfda(kind: str, query: str, target: int = 100) -> dict:
    encoded = urllib.parse.quote(query, safe=":()+")
    url = f"https://api.fda.gov/{kind}/enforcement.json?search={encoded}&limit={target}"
    raw = fetch_json(url, timeout=30)
    results = raw.get("results", [])
    records: list[dict] = []
    seen: set[str] = set()
    for r in results:
        rn = r.get("recall_number")
        if not rn or str(rn) in seen:
            continue
        seen.add(str(rn))
        records.append(
            {
                "recall_number": str(rn),
                "classification": r.get("classification"),
                "status": r.get("status"),
                "report_date": r.get("report_date"),
                "state": r.get("state"),
                "recalling_firm": clean_text(r.get("recalling_firm"), 140),
                "product_quantity": clean_text(r.get("product_quantity"), 120),
                "distribution_pattern": clean_text(r.get("distribution_pattern"), 200),
                "product_description": clean_text(r.get("product_description"), 400),
                "reason_for_recall": clean_text(r.get("reason_for_recall"), 500),
                "code_info": clean_text(r.get("code_info"), 260),
                "voluntary_mandated": r.get("voluntary_mandated"),
            }
        )
    return {
        "source": f"openFDA {kind.capitalize()} Recall Enforcement Reports",
        "license": "Public Domain / CC0 (U.S. FDA openFDA)",
        "endpoint": url,
        "fetched_at": datetime.now(timezone.utc).isoformat(),
        "record_count": len(records),
        "records": records[:target],
    }


def main() -> None:
    cfpb = fetch_cfpb(100)
    (OUT_DIR / "cfpb_billing_disputes.json").write_text(
        json.dumps(cfpb, ensure_ascii=False, indent=2)
    )
    lab = fetch_openfda(
        "device",
        "reason_for_recall:(mislabeled+OR+hemolysis+OR+specimen+OR+tube+OR+diagnostic+OR+assay+OR+catheter+OR+reagent)",
        100,
    )
    (OUT_DIR / "openfda_lab_recalls.json").write_text(
        json.dumps(lab, ensure_ascii=False, indent=2)
    )
    cold = fetch_openfda(
        "drug",
        "reason_for_recall:(temperature+OR+storage+OR+cold+OR+refrigerate+OR+potency+OR+mislabel+OR+lot)",
        100,
    )
    (OUT_DIR / "openfda_coldchain_recalls.json").write_text(
        json.dumps(cold, ensure_ascii=False, indent=2)
    )
    print(
        json.dumps(
            {
                "cfpb_records": cfpb["record_count"],
                "openfda_lab_records": lab["record_count"],
                "openfda_coldchain_records": cold["record_count"],
                "total": cfpb["record_count"] + lab["record_count"] + cold["record_count"],
                "sample_cfpb": cfpb["records"][0]["complaint_id"] if cfpb["records"] else None,
                "sample_lab": lab["records"][0]["recall_number"] if lab["records"] else None,
                "sample_cold": cold["records"][0]["recall_number"] if cold["records"] else None,
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
