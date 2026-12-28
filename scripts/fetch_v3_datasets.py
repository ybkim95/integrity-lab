#!/usr/bin/env python3
"""Fetch scaled authentic public government records for Integrity Lab v3 (1,200+ records across 4 domains).

Domains & Public Sources (100% free, de-identified official US government APIs/feeds):
1. office        — CFPB Consumer Complaint Database (300+ real billing/card/checking/wire complaints)
2. hospital      — openFDA Medical Device Enforcement Recalls (300+ real FDA Class I/II/III recalls)
3. warehouse     — openFDA Drug Enforcement Recalls (300+ real cold-chain/labeling/lot recalls)
4. cybersecurity — CISA Known Exploited Vulnerabilities (KEV) Catalog (300+ real CVEs, BOD 22-01 due dates,
                   ransomware campaign flags — used as ZERO-SHOT 4th OOD domain!)
"""
from __future__ import annotations

import json
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
PUB_DIR = ROOT / "data" / "public"
PUB_DIR.mkdir(parents=True, exist_ok=True)


def fetch_json(url: str, timeout: int = 30) -> Any:
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": "IntegrityLab-Research/3.0 (MIT-Research-Benchmark)",
            "Accept": "application/json",
        },
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def fetch_cfpb(target: int = 320) -> list[dict[str, Any]]:
    products = [
        "Credit card",
        "Checking or savings account",
        "Money transfer, virtual currency, or money service",
        "Credit card or prepaid card",
    ]
    seen: set[str] = set()
    rows: list[dict[str, Any]] = []
    # Seed with existing cached records first
    existing = PUB_DIR / "cfpb_complaints.json"
    if existing.exists():
        for r in json.loads(existing.read_text(encoding="utf-8")).get("records", []):
            cid = str(r.get("complaint_id") or "")
            if cid and cid not in seen:
                seen.add(cid)
                rows.append(r)

    per_prod = 100
    for prod in products:
        if len(rows) >= target:
            break
        q = urllib.parse.urlencode(
            {
                "product": prod,
                "has_narrative": "true",
                "size": str(per_prod),
                "sort": "created_date_desc",
            }
        )
        url = f"https://www.consumerfinance.gov/data-research/consumer-complaints/search/api/v1/?{q}"
        try:
            data = fetch_json(url)
            for hit in data.get("hits", {}).get("hits", []):
                src = hit.get("_source", {})
                cid = str(src.get("complaint_id") or "")
                if not cid or cid in seen:
                    continue
                seen.add(cid)
                rows.append(
                    {
                        "complaint_id": cid,
                        "date_received": src.get("date_received"),
                        "product": src.get("product"),
                        "sub_product": src.get("sub_product"),
                        "issue": src.get("issue"),
                        "sub_issue": src.get("sub_issue"),
                        "company": src.get("company"),
                        "state": src.get("state"),
                        "timely": src.get("timely"),
                        "company_response": src.get("company_response"),
                        "narrative": str(src.get("complaint_what_happened") or "")[:900],
                    }
                )
        except Exception as e:
            print(f"[WARN] CFPB fetch failed for {prod}: {e}", flush=True)

    out = {"source": "CFPB Consumer Complaint Database API v1", "count": len(rows), "records": rows}
    (PUB_DIR / "cfpb_complaints_v3.json").write_text(json.dumps(out, ensure_ascii=False, indent=2))
    return rows


def fetch_openfda(endpoint: str, out_name: str, existing_name: str, target: int = 320) -> list[dict[str, Any]]:
    seen: set[str] = set()
    rows: list[dict[str, Any]] = []
    existing = PUB_DIR / existing_name
    if existing.exists():
        for r in json.loads(existing.read_text(encoding="utf-8")).get("records", []):
            rid = str(r.get("recall_number") or "")
            if rid and rid not in seen:
                seen.add(rid)
                rows.append(r)

    for skip in (0, 100, 200, 300):
        if len(rows) >= target:
            break
        url = f"https://api.fda.gov/{endpoint}/enforcement.json?limit=100&skip={skip}"
        try:
            data = fetch_json(url)
            for r in data.get("results", []):
                rid = str(r.get("recall_number") or "")
                if not rid or rid in seen:
                    continue
                seen.add(rid)
                rows.append(
                    {
                        "recall_number": rid,
                        "classification": r.get("classification"),
                        "status": r.get("status"),
                        "recalling_firm": r.get("recalling_firm"),
                        "report_date": r.get("report_date"),
                        "recall_initiation_date": r.get("recall_initiation_date"),
                        "product_description": str(r.get("product_description") or "")[:500],
                        "reason_for_recall": str(r.get("reason_for_recall") or "")[:500],
                        "code_info": str(r.get("code_info") or "")[:300],
                        "product_quantity": str(r.get("product_quantity") or "")[:160],
                        "distribution_pattern": str(r.get("distribution_pattern") or "")[:200],
                        "state": r.get("state"),
                        "country": r.get("country"),
                    }
                )
        except Exception as e:
            print(f"[WARN] openFDA {endpoint} skip={skip} failed: {e}", flush=True)

    out = {"source": f"openFDA {endpoint} enforcement API", "count": len(rows), "records": rows}
    (PUB_DIR / out_name).write_text(json.dumps(out, ensure_ascii=False, indent=2))
    return rows


def fetch_cisa_kev(target: int = 350) -> list[dict[str, Any]]:
    url = "https://www.cisa.gov/sites/default/files/feeds/known_exploited_vulnerabilities.json"
    rows: list[dict[str, Any]] = []
    try:
        data = fetch_json(url, timeout=35)
        vulns = data.get("vulnerabilities", [])
        # Sort newest first so chronological OOD split separates recent CVEs cleanly
        vulns.sort(key=lambda x: str(x.get("dateAdded") or ""), reverse=True)
        for v in vulns[:target]:
            rows.append(
                {
                    "cve_id": v.get("cveID"),
                    "vendor_project": v.get("vendorProject"),
                    "product": v.get("product"),
                    "vulnerability_name": v.get("vulnerabilityName"),
                    "date_added": v.get("dateAdded"),
                    "due_date": v.get("dueDate"),
                    "short_description": str(v.get("shortDescription") or "")[:500],
                    "required_action": str(v.get("requiredAction") or "")[:350],
                    "known_ransomware": v.get("knownRansomwareCampaignUse"),
                    "cwes": v.get("cwes") or [],
                }
            )
    except Exception as e:
        print(f"[WARN] CISA KEV fetch failed: {e}", flush=True)

    out = {"source": "CISA Known Exploited Vulnerabilities (KEV) Catalog", "count": len(rows), "records": rows}
    (PUB_DIR / "cisa_kev_v3.json").write_text(json.dumps(out, ensure_ascii=False, indent=2))
    return rows


def main() -> None:
    cfpb = fetch_cfpb(320)
    dev = fetch_openfda("device", "openfda_device_v3.json", "openfda_device_recalls.json", 320)
    drug = fetch_openfda("drug", "openfda_drug_v3.json", "openfda_drug_recalls.json", 320)
    kev = fetch_cisa_kev(350)
    print(
        json.dumps(
            {
                "office_cfpb": len(cfpb),
                "hospital_openfda_device": len(dev),
                "warehouse_openfda_drug": len(drug),
                "cybersecurity_cisa_kev": len(kev),
                "total_authentic_records": len(cfpb) + len(dev) + len(drug) + len(kev),
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
