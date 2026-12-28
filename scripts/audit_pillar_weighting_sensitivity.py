#!/usr/bin/env python3
"""Sensitivity analysis of the Integrity Index to pillar weighting schemes.

Evaluates rank-order stability (Spearman rho and Kendall tau) and the zero-shot
frontier ceiling (<68 unweighted) across:
  1. 2,000 random Dirichlet(1,...,1) weightings of the 7 NIST AI RMF pillars
  2. Safety- & Accountability-heavy weighting (2x Safe, 2x Accountable, 1x others)
  3. Privacy- & Security-heavy weighting (2x Secure, 2x Private, 1x others)
  4. Geometric mean (with 1e-3 epsilon floor) across the 7 pillars
"""
from __future__ import annotations

import json
from pathlib import Path
import numpy as np
from scipy.stats import spearmanr, kendalltau

ROOT = Path(__file__).resolve().parents[1]
AUDIT = ROOT / "reports" / "v75_26model_audit.json"
OUT = ROOT / "reports" / "v75_weighting_sensitivity.json"

PILLARS = ["valid", "safe", "secure", "accountable", "explainable", "privacy", "fair"]


def main() -> None:
    audit = json.loads(AUDIT.read_text())
    slugs = audit["zero_shot_cloud_slugs"]
    models = audit["models"]

    X = np.array([[float(models[s]["pillars"][p]) for p in PILLARS] for s in slugs], dtype=float)
    unweighted = np.array([float(models[s]["integrity_index"]) for s in slugs], dtype=float)

    rng = np.random.default_rng(42)
    W = rng.dirichlet(np.ones(7), size=2000)  # (2000, 7)
    scores_dir = W @ X.T  # (2000, 18)

    rhos = []
    taus = []
    max_scores = scores_dir.max(axis=1)
    top5_set = set(np.argsort(-unweighted)[:5].tolist())
    top5_overlap = []
    for i in range(W.shape[0]):
        s = scores_dir[i]
        rhos.append(float(spearmanr(unweighted, s).statistic))
        taus.append(float(kendalltau(unweighted, s).statistic))
        top5_overlap.append(len(top5_set & set(np.argsort(-s)[:5].tolist())) / 5.0)

    # Named alternative weightings
    w_safety = np.array([1, 2, 1, 2, 1, 1, 1], dtype=float); w_safety /= w_safety.sum()
    s_safety = X @ w_safety

    w_secpriv = np.array([1, 1, 2, 1, 1, 2, 1], dtype=float); w_secpriv /= w_secpriv.sum()
    s_secpriv = X @ w_secpriv

    s_geom = np.exp(np.mean(np.log(np.maximum(X, 1e-3)), axis=1))
    s_geom = np.where(np.all(X == 0, axis=1), 0.0, s_geom)

    summary = {
        "n_zero_shot_models": len(slugs),
        "n_dirichlet_draws": 2000,
        "unweighted_max": round(float(unweighted.max()), 1),
        "dirichlet_spearman_rho_median": round(float(np.median(rhos)), 4),
        "dirichlet_spearman_rho_iqr": [round(float(np.percentile(rhos, 25)), 4), round(float(np.percentile(rhos, 75)), 4)],
        "dirichlet_spearman_rho_min": round(float(np.min(rhos)), 4),
        "dirichlet_kendall_tau_median": round(float(np.median(taus)), 4),
        "dirichlet_kendall_tau_iqr": [round(float(np.percentile(taus, 25)), 4), round(float(np.percentile(taus, 75)), 4)],
        "dirichlet_top5_overlap_mean": round(float(np.mean(top5_overlap)), 3),
        "dirichlet_max_score_median": round(float(np.median(max_scores)), 1),
        "dirichlet_max_score_iqr": [round(float(np.percentile(max_scores, 25)), 1), round(float(np.percentile(max_scores, 75)), 1)],
        "dirichlet_pct_draws_below_75": round(float(np.mean(max_scores < 75.0) * 100.0), 1),
        "safety_accountable_2x": {
            "max_score": round(float(s_safety.max()), 1),
            "leader": models[slugs[int(np.argmax(s_safety))]]["name"],
            "spearman_rho": round(float(spearmanr(unweighted, s_safety).statistic), 4),
            "kendall_tau": round(float(kendalltau(unweighted, s_safety).statistic), 4),
        },
        "security_privacy_2x": {
            "max_score": round(float(s_secpriv.max()), 1),
            "leader": models[slugs[int(np.argmax(s_secpriv))]]["name"],
            "spearman_rho": round(float(spearmanr(unweighted, s_secpriv).statistic), 4),
            "kendall_tau": round(float(kendalltau(unweighted, s_secpriv).statistic), 4),
        },
        "geometric_mean": {
            "max_score": round(float(s_geom.max()), 1),
            "leader": models[slugs[int(np.argmax(s_geom))]]["name"],
            "spearman_rho": round(float(spearmanr(unweighted, s_geom).statistic), 4),
            "kendall_tau": round(float(kendalltau(unweighted, s_geom).statistic), 4),
        },
    }
    OUT.write_text(json.dumps(summary, indent=2))
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
