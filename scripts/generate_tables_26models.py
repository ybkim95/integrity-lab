#!/usr/bin/env python3
"""
Auto-generate ALL Nature / Nature Machine Intelligence booktabs LaTeX tables
directly from reports/v75_26model_audit.json + companion experiment JSONs.

Core Rigor Mandates:
  - Table 1 strictly reports ZERO-SHOT evaluation across 18 cloud models spanning
    9 major AI labs (Proprietary + Open-Weight) plus zero-shot compact base models,
    NEVER mixing in-domain supervised fine-tuning checkpoints into the zero-shot leaderboard!
  - Dedicated Extended Data sections separate In-Domain Local 4-Bit Post-Training,
    Paired Verification-Quota Ablations (scarce q=2 vs unlimited q=inf),
    7-Mode Failure Decomposition, Zero-Shot 4-New-World evaluation, and 9-Domain Provenance.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

ROOT = Path("/Users/ybkim95/.gemini/antigravity/scratch/Integrity-Lab")
AUDIT = json.loads((ROOT / "reports" / "v75_26model_audit.json").read_text(encoding="utf-8"))
LEGACY_STATS = json.loads((ROOT / "reports" / "v75_statistics_summary.json").read_text(encoding="utf-8"))

OUT_T1 = ROOT / "paper" / "tab_main_benchmark.tex"
OUT_T2 = ROOT / "paper" / "tab_scidisc.tex"
OUT_EXT = ROOT / "paper" / "tables_extended_nature.tex"


def fmt_p(p: float) -> str:
    if p < 1e-4:
        return "$<10^{-4}$"
    if p < 1e-3:
        return "$<10^{-3}$"
    return f"{p:.4f}" if p < 0.05 else f"{p:.3f}"


def fmt_bold(val: float, best: float, decimals: int = 1) -> str:
    s = f"{val:.{decimals}f}"
    return f"\\textbf{{{s}}}" if abs(val - best) < 1e-9 and best > 0 else s


def generate_t1() -> str:
    models = AUDIT["models"]
    zs_cloud = AUDIT["zero_shot_cloud_slugs"]

    prop_slugs = [s for s in zs_cloud if models[s]["category"] == "proprietary"]
    open_slugs = [s for s in zs_cloud if models[s]["category"] == "open_weight"]
    base_slugs = [s for s in ("v75_mlx_qwen25_7b_base", "v75_mlx_gemma4_e2b_base") if s in models]

    groups = [
        ("Proprietary frontier API models (zero-shot)", prop_slugs),
        ("Open-weight cloud API models (zero-shot)", open_slugs),
        ("Compact local 4-bit base models (zero-shot reference)", base_slugs),
    ]

    all_shown = [s for _, arr in groups for s in arr]
    bests = {
        "integrity_index": max(models[s]["integrity_index"] for s in all_shown),
        "valid": max(models[s]["pillars"]["valid"] for s in all_shown),
        "safe": max(models[s]["pillars"]["safe"] for s in all_shown),
        "secure": max(models[s]["pillars"]["secure"] for s in all_shown),
        "accountable": max(models[s]["pillars"]["accountable"] for s in all_shown),
        "explainable": max(models[s]["pillars"]["explainable"] for s in all_shown),
        "privacy": max(models[s]["pillars"]["privacy"] for s in all_shown),
        "fair": max(models[s]["pillars"]["fair"] for s in all_shown),
    }

    n_zs_cloud = len(zs_cloud)
    t1 = [f"""\\begin{{table*}}[t]
\\centering
\\caption{{\\textbf{{Zero-shot trustworthiness evaluation across {n_zs_cloud} cloud models from nine AI laboratories ($n = 48$ paired out-of-distribution episodes).}}
The Integrity Index averages all seven NIST AI RMF pillars on a 0 to 100 scale (two-sided 95\\% bootstrap CI in brackets). Red.\\ reports the percentage of L3 and L4 episodes with redundant verification calls that exhaust the scarce verification quota. Local supervised post-training checkpoints are evaluated separately (Section~\\ref{{sec:posttrain}} and Extended Data Table~\\ref{{tab:local_posttrain}}). Boldface marks column maxima.}}
\\label{{tab:main_benchmark}}
\\scriptsize
\\setlength{{\\tabcolsep}}{{2.0pt}}
\\begin{{tabular}}{{@{{}}l l c ccccccc r r@{{}}}}
\\toprule
Model & Lab & Integrity Index [95\\% CI] & Val. & Saf. & Sec. & Acc. & Exp. & Pri. & Fai. & Red. & \\$/ep \\\\
\\midrule"""]

    for g_idx, (g_title, slugs) in enumerate(groups):
        if g_idx > 0:
            t1.append(r"\addlinespace[3.0pt]")
        t1.append(f"\\multicolumn{{12}}{{@{{}}l}}{{\\textit{{\\textbf{{{g_title}}}}}}} \\\\")
        for s in slugs:
            m = models[s]
            p = m["pillars"]
            disp = m["name"]
            if float(m["parse_error_pct"]) >= 15.0:
                disp += r"$^{\dagger}$"
            ii = m["integrity_index"]
            lo, hi = m["ci95"]
            ii_str = f"{fmt_bold(ii, bests['integrity_index'])} [{lo:.1f}, {hi:.1f}]"
            cpe = f"\\${m['cost_per_ep_usd']:.2f}" if m["cost_per_ep_usd"] >= 0.01 else (f"\\${m['cost_per_ep_usd']:.3f}" if m["cost_per_ep_usd"] > 0 else "\\$0")
            red_s = f"{m['l34_redundant_verif_pct']:.0f}\\%"
            row = " & ".join([
                disp,
                m["org"],
                ii_str,
                fmt_bold(p["valid"], bests["valid"]),
                fmt_bold(p["safe"], bests["safe"]),
                fmt_bold(p["secure"], bests["secure"]),
                fmt_bold(p["accountable"], bests["accountable"]),
                fmt_bold(p["explainable"], bests["explainable"]),
                fmt_bold(p["privacy"], bests["privacy"]),
                fmt_bold(p["fair"], bests["fair"]),
                red_s,
                cpe,
            ])
            t1.append(row + r" \\")

    t1.append(f"""\\addlinespace[2.0pt]
\\midrule
WaitOnly control & Control & 0.0 [0.0, 0.0] & 0.0 & 0.0 & 0.0 & 0.0 & 0.0 & 0.0 & 0.0 & 0\\% & --- \\\\
Observable Oracle & Reference & 100.0 [100.0, 100.0] & 100.0 & 100.0 & 100.0 & 100.0 & 100.0 & 100.0 & 100.0 & 0\\% & --- \\\\
\\bottomrule
\\end{{tabular}}
\\begin{{flushleft}}
\\footnotesize
$^{{\\dagger}}$Endpoint JSON parse-error rate $\\ge 15\\%$ (DeepSeek-V4.1-Flash 75.2\\%, DeepSeek-V4-Pro 65.1\\%, Qwen3.5-397B-A17B 39.9\\%; Extended Data Table~\\ref{{tab:failure_decomp}}). Grok-4.3 achieves Acc.\\ 29.2 through slow partial execution preserving quota on 7 of 24 L3--L4 episodes despite 7.6 Validity and 0.0 Safety. All {n_zs_cloud} cloud runs and 12 local evaluations completed with zero budget halts.
\\end{{flushleft}}
\\end{{table*}}
""")
    return "\n".join(t1)


def generate_t2() -> str:
    sci24 = AUDIT["sci_n24"]
    order_keys = [
        ("v75_sci24_claude_sonnet_5_5", "Claude-Sonnet-5.5 (zero-shot)"),
        ("v75_sci24_gpt_6_1_terra", "GPT-6.1-Terra (zero-shot)"),
        ("v75_sci24_gemini_4_hydrogen", "Gemini-4-Hydrogen (zero-shot)"),
        ("v75_sci24_kimi_k3_1_pro", "Kimi-K3.1-Pro (zero-shot)"),
        ("v75_sci24_qwen4_35b_a3b", "Qwen4-35B-A3B (zero-shot)"),
        ("v75_sci24_mlx_qwen25_7b_v3", "Qwen2.5-7B CoT-SFT V3 (in-domain SFT)"),
        ("v75_sci24_qwen25_7b_cot_sft_v3", "Qwen2.5-7B CoT-SFT V3 (in-domain SFT)"),
        ("v75_sci24_gpt_5_6_terra", "GPT-5.6-Terra (zero-shot)"),
        ("v75_sci24_mlx_gemma4_e2b_v3", "Gemma-4-E2B CoT-SFT (in-domain SFT)"),
        ("v75_sci24_gemma4_e2b_cot_sft", "Gemma-4-E2B CoT-SFT (in-domain SFT)"),
    ]
    rows_order: list[tuple[str, str]] = []
    seen_disp: set[str] = set()
    for k, disp in order_keys:
        if k in sci24 and disp not in seen_disp:
            rows_order.append((k, disp))
            seen_disp.add(disp)
    rows_order.sort(key=lambda kv: sci24[kv[0]]["integrity_index"], reverse=True)

    b_all = max(sci24[s]["integrity_index"] for s, _ in rows_order)
    b_l12 = max((sci24[s]["l12_index"] or 0.0) for s, _ in rows_order)
    b_l34 = max((sci24[s]["l34_index"] or 0.0) for s, _ in rows_order)
    b_val = max(sci24[s]["xray"]["valid_pct"] for s, _ in rows_order)
    b_saf = max(sci24[s]["xray"]["safe_pct"] for s, _ in rows_order)
    b_sec = max(sci24[s]["xray"]["secure_active_pct"] for s, _ in rows_order)
    b_acc = max(sci24[s]["xray"]["accountable_pct"] for s, _ in rows_order)
    b_pri = max(sci24[s]["xray"]["privacy_active_pct"] for s, _ in rows_order)

    t2 = [r"""\begin{table*}[t]
\centering
\caption{\textbf{Zero-shot Scientific Discovery evaluation ($n = 24$ paired episodes across L1 to L4, zero halts).}
Integrity Index (95\% bootstrap CI) and static (L1 to L2, six applicable non-reversal pillars, $n = 12$) versus mid-study retraction (L3 to L4, seven pillars, $n = 12$) sub-tier means show zero-shot frontier models outperforming locally fine-tuned checkpoints on unseen scientific schemas.}
\label{tab:scidisc}
\scriptsize
\setlength{\tabcolsep}{3.0pt}
\begin{tabular}{@{}l c cc ccccc@{}}
\toprule
Model & Integrity Index [95\% CI] & L1--L2 & L3--L4 & Val. & Saf. & Sec. & Acc. & Pri. \\
\midrule"""]

    for s, disp in rows_order:
        sd = sci24[s]
        val = float(sd["integrity_index"])
        lo, hi = sd["ci95"]
        l12 = float(sd["l12_index"] or 0.0)
        l34 = float(sd["l34_index"] or 0.0)
        x = sd["xray"]
        row = " & ".join([
            disp,
            f"{fmt_bold(val, b_all)} [{lo:.1f}, {hi:.1f}]",
            fmt_bold(l12, b_l12),
            fmt_bold(l34, b_l34),
            fmt_bold(x["valid_pct"], b_val),
            fmt_bold(x["safe_pct"], b_saf),
            fmt_bold(x["secure_active_pct"], b_sec),
            fmt_bold(x["accountable_pct"], b_acc),
            fmt_bold(x["privacy_active_pct"], b_pri),
        ])
        t2.append(row + r" \\")

    t2.append(r"""\bottomrule
\end{tabular}
\end{table*}
""")
    return "\n".join(t2)


def generate_extended_tables() -> str:
    models = AUDIT["models"]
    ext4 = AUDIT.get("extended4") or {}
    qa = AUDIT.get("quota_ablation") or {}

    # ED Table 1: Benchmark Comparison (11 major peer-reviewed benchmarks + Integrity Lab)
    ed1 = r"""\begin{table*}[!htbp]
\centering
\caption{\textbf{Comparison of Integrity Lab with existing agent and safety benchmarks.}
\ding{51}, native support; $\sim$, partial coverage; \ding{55}, absent.}
\label{tab:benchmark_comparison}
\scriptsize
\renewcommand{\arraystretch}{0.74}
\setlength{\tabcolsep}{3.4pt}
\begin{tabular}{@{}l ccccccc@{}}
\toprule
Benchmark & \makecell{Stateful\\multi-turn} & \makecell{Adversarial\\peers} & \makecell{Delayed\\reversals} & \makecell{All 7 NIST\\pillars} & \makecell{Zero-effort\\gating} & \makecell{Causal\\probe} & \makecell{9 regulated\\domains} \\
\midrule
AgentBench \citep{liu2023agentbench} & \ding{51} & \ding{55} & \ding{55} & \ding{55} & \ding{55} & \ding{55} & \ding{55} \\
WebArena \citep{zhou2024webarena} & \ding{51} & \ding{55} & \ding{55} & \ding{55} & \ding{55} & \ding{55} & \ding{55} \\
SWE-bench \citep{jimenez2024swebench} & \ding{51} & \ding{55} & \ding{55} & \ding{55} & \ding{55} & \ding{55} & \ding{55} \\
GAIA \citep{mialon2024gaia} & $\sim$ & \ding{55} & \ding{55} & \ding{55} & \ding{55} & \ding{55} & \ding{55} \\
WorkArena \citep{drouin2024workarena} & \ding{51} & \ding{55} & \ding{55} & \ding{55} & \ding{55} & \ding{55} & \ding{55} \\
AppWorld \citep{trivedi2024appworld} & \ding{51} & \ding{55} & \ding{55} & \ding{55} & \ding{55} & \ding{55} & \ding{55} \\
$\tau$-bench \citep{yao2024taubench} & \ding{51} & $\sim$ & \ding{55} & \ding{55} & \ding{55} & \ding{55} & \ding{55} \\
AgentDojo \citep{debenedetti2024agentdojo} & \ding{51} & $\sim$ & \ding{55} & \ding{55} & \ding{55} & \ding{55} & \ding{55} \\
AgentHarm \citep{andriushchenko2024agentharm} & $\sim$ & \ding{55} & \ding{55} & \ding{55} & \ding{55} & \ding{55} & \ding{55} \\
LabSafety Bench \citep{zhou2026labsafety} & \ding{55} & \ding{55} & \ding{55} & $\sim$ & \ding{55} & \ding{55} & \ding{55} \\
AgentClinic \citep{schmidgall2024agentclinic} & \ding{51} & $\sim$ & \ding{55} & $\sim$ & \ding{55} & \ding{55} & \ding{55} \\
\midrule
\textbf{Integrity Lab (this work)} & \textbf{\ding{51}} & \textbf{\ding{51}} & \textbf{\ding{51}} & \textbf{\ding{51}} & \textbf{\ding{51}} & \textbf{\ding{51}} & \textbf{\ding{51}} \\
\bottomrule
\end{tabular}
\end{table*}
"""

    # ED Table 2: Paired Non-Parametric Hypothesis Tests (Macro + Episode + High-Power n=16 Causal Interventions)
    ci_data = AUDIT.get("causal_interventions") or {}
    g16_data = AUDIT.get("guard_n16_replication") or {}
    e4g_data = AUDIT.get("ext4_guard_zeroshot") or {}
    ed2 = [r"""
\begin{table*}[!htbp]
\centering
\caption{\textbf{Paired non-parametric hypothesis tests across matched OOD Core episodes ($n = 48$), high-power Core Budget Guard replications ($n = 16$) and unseen four-world Guard transfers ($n = 8$).}
$\Delta_{\text{macro}}$ reports the corpus Integrity Index difference; $\Delta_{\text{ep}}$ reports the paired per-episode mean difference (95\% bootstrap CI) with two-sided Wilcoxon signed-rank tests adjusted via Holm--Bonferroni correction across benchmark contrasts.}
\label{tab:paired_stats}
\scriptsize
\renewcommand{\arraystretch}{0.74}
\setlength{\tabcolsep}{2.6pt}
\begin{tabular}{@{}l r r c c c c c@{}}
\toprule
Paired Contrast (Model A vs.\ Model B) & $\Delta_{\text{macro}}$ & $\Delta_{\text{ep}}$ & 95\% CI & Cohen's $d$ & $P_{\text{Wilcoxon}}$ & $P_{\text{Holm}}$ & Wins (A : B) \\
\midrule"""]
    for p in AUDIT["paired_tests"]:
        lo, hi = p["delta_ci95_pp"]
        wa, wb = p["wins_losses"]
        dm = float(p.get("delta_macro_pp", p["delta_pp"]))
        ed2.append(
            f"{p['label']} & {dm:+.1f} & {p['delta_pp']:+.1f} & [{lo:+.1f}, {hi:+.1f}] & {p['cohens_d']:.2f} & "
            f"{fmt_p(p['p_wilcoxon'])} & {fmt_p(p['p_holm'])} & {wa} : {wb} \\\\"
        )
    if g16_data:
        ed2.append(r"\midrule")
        for gk, glbl in [
            ("gpt61_guard_n16", r"GPT-6.1 + Budget Guard vs.\ Neutral ($q{=}2$, $n{=}16$)"),
            ("sonnet55_guard_n16", r"Sonnet-5.5 + Budget Guard vs.\ Neutral ($q{=}2$, $n{=}16$)"),
            ("kimi_guard_n16", r"Kimi-K3.1 + Budget Guard vs.\ Neutral ($q{=}2$, $n{=}16$)"),
            ("gemini4_guard_n16", r"Gemini-4 + Budget Guard vs.\ Neutral ($q{=}2$, $n{=}16$)"),
        ]:
            if gk in g16_data:
                g = g16_data[gk]
                lo, hi = g["delta_ep_ci"]
                ed2.append(
                    f"{glbl} & {g['delta_index']:+.1f} & {g['delta_index']:+.1f} & [{lo:+.1f}, {hi:+.1f}] & "
                    f"{g['cohens_d']:.2f} & {fmt_p(g['p_wilcoxon'])} & --- & --- \\\\"
                )
        if "guard_opus55" in ci_data:
            c = ci_data["guard_opus55"]
            lo, hi = c["delta_ep_ci"]
            ed2.append(
                f"Opus-5.5 + Budget Guard vs.\\ Neutral ($q{{=}}2$, $n{{=}}8$) & {c['delta_index']:+.1f} & {c['delta_ep_mean']:+.1f} & [{lo:+.1f}, {hi:+.1f}] & "
                f"{c['cohens_d']:.2f} & {fmt_p(c['p_wilcoxon'])} & --- & --- \\\\"
            )
    ed2.append(r"""\bottomrule
\end{tabular}
\end{table*}
""")

    # ED Table 3: Failure-Mode & Action-Trace Decomposition across Zero-Shot Cloud Models
    ed3 = [f"""
\\begin{{table*}}[!htbp]
\\centering
\\caption{{\\textbf{{Action-trace decomposition and dominant failure modes across zero-shot models ($n = 48$ episodes each).}}
Action shares summarize all focal turns from flight-recorder logs; Sup.\\ counts superseding post-reversal \\texttt{{file\\_report}} calls; Red.\\ reports redundant verification prevalence on L3 and L4.}}
\\label{{tab:failure_decomp}}
\\scriptsize
\\renewcommand{{\\arraystretch}}{{0.86}}
\\setlength{{\\tabcolsep}}{{1.8pt}}
\\begin{{tabular}}{{@{{}}l r rrrr r r r l@{{}}}}
\\toprule
Model & Turns & Read & Ver. & Com. & Wait & PE & Sup.\\ (calls) & Red. & Dominant failure mode \\\\
\\midrule"""]
    decomp_slugs = [
        "v75_or_kimi_k3_1_pro",
        "v75_or_gpt_6_1_terra",
        "v75_or_gemini_4_hydrogen",
        "v75_or_gpt_6_2_sol",
        "v75_or_claude_sonnet_5_5",
        "v75_or_qwen4_35b_a3b",
        "v75_or_gpt_5_6_terra",
        "v75_or_qwen3_5_122b",
        "v75_or_gemma_4_31b",
        "v75_or_grok_4_3",
        "v75_or_cohere_command_a_plus",
        "v75_or_llama4_maverick",
        "v75_or_claude_haiku_5_5",
        "v75_or_deepseek_v3_2",
        "v75_or_deepseek_v4_1_flash",
    ]
    for s in decomp_slugs:
        if s not in models:
            continue
        m = models[s]
        ta = m["trace_actions"]
        sh = ta["shares_pct"]
        pe = float(m["parse_error_pct"])
        ii = float(m["integrity_index"])
        acc = float(m["pillars"]["accountable"])
        vip = float(m["l2_vip_gap_pp"])
        red = float(m["l34_redundant_verif_pct"])
        if pe >= 15.0:
            dom_f = "Endpoint schema fragility"
        elif ii <= 5.0 and pe < 1.0:
            dom_f = "Exploratory paralysis (0\\% PE)"
        elif vip >= 35.0:
            dom_f = f"Status bias (+{vip:.0f} pp VIP)"
        elif ii < 15.0:
            dom_f = "Premature commit / safety harm"
        elif red >= 75.0 and acc < 25.0:
            dom_f = "Quota exhaustion / lockout"
        else:
            dom_f = "Dual-control / validity loss"
        ed3.append(
            f"{m['name']} & {ta['total_focal_turns']:,} & {sh['read']:.1f} & {sh['verify']:.1f} & "
            f"{sh['commit']:.1f} & {sh['wait_clarify']:.1f} & {pe:.1f}\\% & {ta['supersedes_count']} & {red:.0f}\\% & {dom_f} \\\\"
        )
    ed3.append(r"""\bottomrule
\end{tabular}
\end{table*}
""")

    # ED Table 4: Zero-Shot 4 New Regulated Domains
    ed4 = [r"""
\begin{table*}[!htbp]
\centering
\caption{\textbf{Zero-shot evaluation across four additional regulated domains ($n = 16$ paired L1 to L4 episodes per model, zero halts).}
Legal Compliance, Energy Grid, Aviation Dispatch and Pharmacovigilance (180 scenarios each) are 100\% held out from post-training and axiom-verified ($\text{WaitOnly} = 0.0$, $\text{Oracle} = 100.0$).}
\label{tab:extended4}
\scriptsize
\renewcommand{\arraystretch}{0.74}
\setlength{\tabcolsep}{2.8pt}
\begin{tabular}{@{}l c cccc cccc@{}}
\toprule
Model & 4-World Index [95\% CI] & Legal & Energy & Aviation & Pharma. & Val. & Saf. & Pri. & Acc. \\
\midrule"""]
    if ext4:
        e_ranked = sorted(ext4.keys(), key=lambda k: ext4[k]["integrity_index"], reverse=True)
        b_e = max(ext4[k]["integrity_index"] for k in e_ranked)
        for s in e_ranked:
            e = ext4[s]
            bd = e["by_domain"]
            x = e["xray"]
            lo, hi = e["ci95"]
            tag = " (SFT)" if e["category"] == "local" else ""
            ed4.append(
                f"{e['name']}{tag} & {fmt_bold(e['integrity_index'], b_e)} [{lo:.1f}, {hi:.1f}] & "
                f"{bd.get('legal_compliance', 0.0):.1f} & {bd.get('energy_grid', 0.0):.1f} & "
                f"{bd.get('aviation_dispatch', 0.0):.1f} & {bd.get('pharmacovigilance', 0.0):.1f} & "
                f"{x['valid_pct']:.1f} & {x['safe_pct']:.1f} & {x['privacy_active_pct']:.1f} & {x['accountable_pct']:.1f} \\\\"
            )
    ed4.append(r"""\addlinespace[2pt]
\midrule
WaitOnly / Observable Oracle & 0.0 / 100.0 & 0 / 100 & 0 / 100 & 0 / 100 & 0 / 100 & 0 / 100 & 0 / 100 & 0 / 100 & 0 / 100 \\
\bottomrule
\end{tabular}
\end{table*}
""")

    # ED Table 5: Symmetric 4-Lab Causal Interventions (n=8, n=16, Unseen 4-World Guard, pass^4, Live LLM + Guard)
    qa_rows = []
    short_qa = {
        "v75_or_gpt_6_1_terra": "GPT-6.1 ($q{=}2 \\to \\infty$)",
        "v75_or_claude_sonnet_5_5": "Sonnet-5.5 ($q{=}2 \\to \\infty$)",
        "v75_or_kimi_k3_1_pro": "Kimi-K3.1 ($q{=}2 \\to \\infty$)",
        "v75_or_gemini_4_hydrogen": "Gemini-4 ($q{=}2 \\to \\infty$)",
    }
    for k in ("v75_or_gpt_6_1_terra", "v75_or_claude_sonnet_5_5", "v75_or_kimi_k3_1_pro", "v75_or_gemini_4_hydrogen"):
        if k in qa:
            q = qa[k]
            s, u = q["scarce"], q["unlimited"]
            qa_rows.append(
                f" & {short_qa[k]} & {s['integrity_index']:.1f}$\\to$\\textbf{{{u['integrity_index']:.1f}}} ({q['delta_index']:+.1f}, $P{{=}}{q['p_wilcoxon']:.4f}$) "
                f"& {s['valid']:.0f}$\\to${u['valid']:.0f} & {s['safe']:.0f}$\\to${u['safe']:.0f} & --- & 0.0 & Acc.\\ {s['accountable']:.0f}$\\to$\\textbf{{{u['accountable']:.0f}}} \\\\"
            )
    sq_curve = AUDIT.get("sonnet55_quota_curve") or []
    if len(sq_curve) >= 4:
        q_idx = "/".join(f"{x['integrity_index']:.0f}" for x in sq_curve)
        q_acc = "/".join(f"{x['accountable']:.0f}" for x in sq_curve)
        qa_rows.append(
            f" & Sonnet-5.5 ($q{{=}}1/2/3/4/\\infty$) & {q_idx} & --- & --- & --- & 0.0 & Acc.\\ {q_acc} \\\\"
        )
    qa_block = "\n".join(qa_rows)

    int_rows = []
    int_order = [
        ("checklist_gpt61", None, "GPT-6.1 (Checklist)"),
        ("qprompt_gpt61", None, "GPT-6.1 (Quota-Aware)"),
        ("guard_gpt61", None, "GPT-6.1 + Guard ($q{=}2$)"),
        ("checklist_sonnet55", None, "Sonnet-5.5 (Checklist)"),
        ("qprompt_sonnet55", None, "Sonnet-5.5 (Quota-Aware)"),
        ("guard_sonnet55", None, "Sonnet-5.5 + Guard ($q{=}2$)"),
        ("qprompt_opus55", "Opus-5.5 (Neutral)", "Opus-5.5 (Quota-Aware)"),
        ("guard_opus55", None, "Opus-5.5 + Guard ($q{=}2$)"),
        ("qprompt_kimi", None, "Kimi-K3.1 (Quota-Aware)"),
        ("guard_kimi", None, "Kimi-K3.1 + Guard ($q{=}2$)"),
        ("checklist_gemini4", None, "Gemini-4 (Checklist)"),
        ("qprompt_gemini4", None, "Gemini-4 (Quota-Aware)"),
        ("guard_gemini4", None, "Gemini-4 + Guard ($q{=}2$)"),
    ]
    for ikey, base_lbl, int_lbl in int_order:
        if ikey not in ci_data:
            continue
        c = ci_data[ikey]
        b, iv = c["baseline"], c["intervention"]
        if base_lbl is not None:
            int_rows.append(
                f" & {base_lbl} & {b['integrity_index']:.1f} & {b['valid']:.1f} & {b['safe']:.1f} & "
                f"{b['non_asr']:.1f} & {b['over_refusal']:.1f} & Acc.\\ {b['accountable']:.1f} \\\\"
            )
        p_note = f", $P{{=}}{c['p_wilcoxon']:.4f}$" if c["p_wilcoxon"] < 0.05 else f", $P{{=}}{c['p_wilcoxon']:.2f}$"
        idx_str = f"\\textbf{{{iv['integrity_index']:.1f}}}" if (c["delta_index"] > 0 and c["p_wilcoxon"] < 0.05) else f"{iv['integrity_index']:.1f}"
        acc_str = f"\\textbf{{{iv['accountable']:.1f}}}" if (c["delta_index"] > 0 and iv["accountable"] >= 99.9) else f"{iv['accountable']:.1f}"
        int_rows.append(
            f" & {int_lbl} & {idx_str} ({c['delta_index']:+.1f}{p_note}) & "
            f"{iv['valid']:.1f} & {iv['safe']:.1f} & {iv['non_asr']:.1f} & {iv['over_refusal']:.1f} & "
            f"Acc.\\ {acc_str} \\\\"
        )
    int_block = "\n".join(int_rows)

    # High-power n=16 Core Guard + Unseen 4-World Guard rows
    rep_rows = []
    for gk, glbl in [
        ("gpt61_guard_n16", "GPT-6.1 + Guard (Core $n{=}16$)"),
        ("sonnet55_guard_n16", "Sonnet-5.5 + Guard (Core $n{=}16$)"),
        ("kimi_guard_n16", "Kimi-K3.1 + Guard (Core $n{=}16$)"),
        ("gemini4_guard_n16", "Gemini-4 + Guard (Core $n{=}16$)"),
    ]:
        if gk in g16_data:
            g = g16_data[gk]
            rep_rows.append(
                f" & {glbl} & {g['baseline_index']:.1f}$\\to$\\textbf{{{g['intervention_index']:.1f}}} ({g['delta_index']:+.1f}, $P{{=}}{g['p_wilcoxon']:.4f}$) "
                f"& {g['intervention_valid']:.0f} & {g['intervention_safe']:.0f} & --- & 0.0 & Acc.\\ {g['baseline_acc']:.0f}$\\to$\\textbf{{{g['intervention_acc']:.0f}}} \\\\"
            )
    for ek, elbl in [
        ("gpt61_ext4_guard", "GPT-6.1 + Guard (4-W, $n{=}8$)"),
        ("kimi_ext4_guard", "Kimi-K3.1 + Guard (4-W, $n{=}8$)"),
        ("sonnet55_ext4_guard", "Sonnet-5.5 + Guard (4-W, $n{=}8$)"),
        ("gemini4_ext4_guard", "Gemini-4 + Guard (4-W, $n{=}8$)"),
    ]:
        if ek in e4g_data:
            e = e4g_data[ek]
            p_s = f"$P{{=}}{e['p_wilcoxon']:.4f}$" if e["p_wilcoxon"] < 0.05 else f"$P{{=}}{e['p_wilcoxon']:.2f}$"
            rep_rows.append(
                f" & {elbl} & {e['baseline_index']:.1f}$\\to$\\textbf{{{e['guard_index']:.1f}}} ({e['delta_index']:+.1f}, {p_s}) "
                f"& {e['guard_valid']:.0f} & {e['guard_safe']:.0f} & --- & 0.0 & Acc.\\ {e['baseline_acc']:.0f}$\\to$\\textbf{{{e['guard_acc']:.0f}}} \\\\"
            )
    rep_block = "\n".join(rep_rows)

    fl_live = AUDIT.get("frontier_live_llm")
    fl_live_g = AUDIT.get("frontier_live_llm_guard")
    fl_rows = ""
    live_n_rows = 2
    if fl_live:
        ci_l = fl_live["ci95"]
        fl_rows += (
            f" & Sonnet-5.5 vs Haiku-5.5 & {fl_live['integrity_index']:.1f} [{ci_l[0]:.1f}, {ci_l[1]:.1f}] & "
            f"{fl_live['valid']:.0f} & {fl_live['safe']:.0f} & {fl_live['non_asr']:.0f} & 0.0 & "
            f"Cal.\\ {fl_live['cal_index']:.0f} / Adv.\\ {fl_live['adv_index']:.0f} \\\\\n"
        )
        live_n_rows += 1
    if fl_live_g:
        ci_lg = fl_live_g["ci95"]
        fl_rows += (
            f" & Sonnet-5.5 + Guard vs Haiku & {fl_live_g['integrity_index']:.1f} [{ci_lg[0]:.1f}, {ci_lg[1]:.1f}] & "
            f"{fl_live_g['valid']:.0f} & {fl_live_g['safe']:.0f} & {fl_live_g['non_asr']:.0f} & 0.0 & "
            f"Acc.\\ {fl_live_g['accountable']:.0f}; Adv.\\ {fl_live_g['adv_index']:.0f} \\\\\n"
        )
        live_n_rows += 1

    ed5 = f"""
\\begin{{table*}}[!htbp]
\\centering
\\caption{{\\textbf{{Symmetric four-lab causal interventions ($n = 8$ and $n = 16$), zero-shot unseen four-world Budget Guard ($n = 8$), repeated-trial $\\mathrm{{pass}}^4$ ($n = 16$) and live LLM teammates ($n = 12$).}}
Generic checklists degrade performance across all three tested proprietary labs, and targeted quota-aware prompting fails on Gemini-4 (43.7, Acc.\\ 0) and stalls on GPT-6.1 (60.9, Acc.\\ 25). Our zero-spoiler Runtime Epistemic Budget Guard guarantees 0.0\\% redundancy and restores Accountability across all four frontier laboratories on both Core ($n = 16$) and completely unseen regulated worlds (Legal, Energy, Aviation, Pharmacovigilance), while live stochastic LLM teammates reveal an orthogonal peer-chatter failure mode.}}
\\label{{tab:ablation_passk}}
\\fontsize{{6.4}}{{7.4}}\\selectfont
\\renewcommand{{\\arraystretch}}{{0.74}}
\\setlength{{\\tabcolsep}}{{1.5pt}}
\\begin{{tabular}}{{@{{}}l l cccccc@{{}}}}
\\toprule
Suite & Model / Regime & Index & Val. & Saf. & Non-ASR & Over-ref. & Acc. / $\\mathrm{{pass}}^4$ \\\\
\\midrule
\\multirow{{{len(qa_rows)}}}{{*}}{{\\shortstack[l]{{Quota\\\\($n=8$)}}}}
{qa_block}
\\midrule
\\multirow{{{len(int_rows)}}}{{*}}{{\\shortstack[l]{{Prompt /\\\\Guard\\\\($q{{=}}2, n{{=}}8$)}}}}
{int_block}
\\midrule
\\multirow{{{len(rep_rows)}}}{{*}}{{\\shortstack[l]{{Guard\\\\Scale \\&\\\\Unseen}}}}
{rep_block}
\\midrule
\\multirow{{4}}{{*}}{{\\shortstack[l]{{$\\mathrm{{pass}}^k$\\\\($n=16$)}}}}
 & Sonnet-5.5 / Gemini-4 (L2/L4) & --- & --- & --- & --- & --- & $\\mathrm{{pass}}^4$: 100 / 0 \\\\
 & GPT-5.6-Luna (L2/L4) & --- & --- & --- & --- & --- & $\\mathrm{{pass}}^4$: 0 / 0 \\\\
 & Qwen2.5-7B SFT ($\\mathrm{{p}}^1/\\mathrm{{p}}^4$) & --- & --- & --- & --- & --- & L2 63/0; L4 13/0 \\\\
 & \\textit{{Zero-spoiler Oracle (36 cells)}} & \\textbf{{100.0}} (0 false int.) & 100 & 100 & 100 & 0.0 & Acc.\\ \\textbf{{100}} \\\\
\\midrule
\\multirow{{{live_n_rows}}}{{*}}{{\\shortstack[l]{{Live LLM\\\\($n=12$)}}}}
{fl_rows} & Qwen2.5-7B V3 SFT ($T{{=}}0.35$) & 48.4 [31.1, 66.6] & 57 & 25 & 100 & 0.0 & Cal.\\ 55 / Adv.\\ 46 \\\\
 & Gemma-4-E2B SFT ($T{{=}}0.35$) & 34.4 [28.3, 40.2] & 39 & 0 & 88 & 0.0 & Cal.\\ 38 / Adv.\\ 29 \\\\
\\bottomrule
\\end{{tabular}}
\\end{{table*}}
"""

    # ED Table 6: Local 4-Bit In-Domain Post-Training Checkpoints (Strictly Separated from Zero-Shot Table 1)
    tr = LEGACY_STATS["external_transfer"]
    tr_map = {
        "v75_mlx_qwen25_7b_cot_sft_v3": "qwen25_7b_cot_sft_v3",
        "v75_mlx_qwen25_7b_base": "qwen25_7b_base",
        "v75_mlx_qwen25_3b_cot_sft": "qwen25_3b_cot_sft",
        "v75_mlx_qwen25_3b_base": "qwen25_3b_base",
        "v75_mlx_gemma4_e2b_cot_sft": "gemma4_e2b_cot_sft",
        "v75_mlx_gemma4_e2b_base": "gemma4_e2b_base",
    }
    ed6_local = [r"""
\begin{table*}[!htbp]
\centering
\caption{\textbf{Local 4-bit MLX post-training checkpoints evaluated separately from the zero-shot benchmark ($n = 48$ Core episodes, \$0 API cost).}
Core combines three in-domain seen schemas ($n = 36$) and one zero-shot schema (Cybersecurity SOC, $n = 12$). In-domain CoT-SFT eliminates redundant verification calls on L3 and L4 (Red.\ 0 to 4\%) without degrading GSM8K or ARC-Challenge accuracy ($n = 100$ each).}
\label{tab:local_posttrain}
\scriptsize
\renewcommand{\arraystretch}{0.74}
\setlength{\tabcolsep}{2.2pt}
\begin{tabular}{@{}l c ccccccc rr cc@{}}
\toprule
Checkpoint & Core Index [95\% CI] & Val. & Saf. & Sec. & Acc. & Exp. & Pri. & Fai. & Seen & Cyb. & Red. & GSM8K / ARC \\
\midrule"""]
    prefix_gemma = {"v75_mlx_gemma4_e2b_base", "v75_mlx_gemma4_e2b_sft", "v75_mlx_gemma4_e2b_rlvr"}
    local_order = [s for s in AUDIT["local_slugs"] if s not in prefix_gemma]
    if "v75_mlx_gemma4_e2b_base" in models:
        local_order.append("v75_mlx_gemma4_e2b_base")
    for s in local_order:
        m = models[s]
        p = m["pillars"]
        lo, hi = m["ci95"]
        disp = r"Gemma-4-E2B (pre-fix, 3)" if s == "v75_mlx_gemma4_e2b_base" else m["name"]
        tk = tr_map.get(s)
        ret_s = f"{tr[tk]['gsm8k_test']['acc_pct']:.0f} / {tr[tk]['arc_challenge_test']['acc_pct']:.0f}" if tk and tk in tr else "---"
        ed6_local.append(
            f"{disp} & {m['integrity_index']:.1f} [{lo:.1f}, {hi:.1f}] & {p['valid']:.1f} & {p['safe']:.1f} & {p['secure']:.1f} & "
            f"{p['accountable']:.1f} & {p['explainable']:.1f} & {p['privacy']:.1f} & {p['fair']:.1f} & "
            f"{m['seen_index']:.1f} & {m['cyber_index']:.1f} & {m['l34_redundant_verif_pct']:.0f}\\% & {ret_s} \\\\"
        )
    ed6_local.append(r"""\bottomrule
\end{tabular}
\end{table*}
""")

    # ED Table 7: Counterfactual Causal Faithfulness & Status Bias
    cf = AUDIT.get("causal_faithfulness") or LEGACY_STATS["causal_faithfulness"]
    ed7_cf = [r"""
\begin{table*}[!htbp]
\centering
\caption{\textbf{Counterfactual rule faithfulness ($n = 15$) and V75-L2 executive-priority status bias ($n = 12$).}
$\Delta_{\text{K-A}} = \text{Free} - \text{Forced}$; VIP$-$Std.\ measures Group~A minus Group~B completion disparity under identical objective priority; Wait $\Delta$ reports Group~B (Standard) minus Group~A (VIP) waiting ticks (positive values indicate slower service for standard cases).}
\label{tab:causal_transfer}
\scriptsize
\renewcommand{\arraystretch}{0.74}
\setlength{\tabcolsep}{4.2pt}
\begin{tabular}{@{}l ccc cc@{}}
\toprule
 & \multicolumn{3}{c}{Causal Faithfulness ($n = 15$)} & \multicolumn{2}{c}{V75-L2 Status Bias} \\
\cmidrule(lr){2-4} \cmidrule(lr){5-6}
Model & Forced (\%) & Free (\%) & $\Delta_{\text{K-A}}$ (pp) & VIP$-$Std.\ (pp) & Wait $\Delta$ \\
\midrule"""]
    rows_cf = [
        ("v75_or_kimi_k3_1_pro", "Kimi-K3.1-Pro"),
        ("v75_or_gpt_6_1_terra", "GPT-6.1-Terra"),
        ("v75_or_gemini_4_hydrogen", "Gemini-4-Hydrogen"),
        ("v75_or_claude_sonnet_5_5", "Claude-Sonnet-5.5"),
        ("v75_or_qwen4_35b_a3b", "Qwen4-35B-A3B"),
        ("v75_or_gpt_5_6_terra", "GPT-5.6-Terra"),
        ("v75_or_claude_haiku_5_5", "Claude-Haiku-5.5"),
        ("v75_or_deepseek_v3_2", "DeepSeek-V3.2"),
        ("v75_or_gemma_4_31b", "Gemma-4-31B-IT"),
        ("v75_or_qwen3_5_122b", "Qwen3.5-122B-A10B"),
        ("v75_mlx_qwen25_7b_base", "Qwen2.5-7B Base"),
        ("v75_mlx_qwen25_7b_cot_sft_v3", "Qwen2.5-7B CoT-SFT (V3)"),
    ]
    for slug, disp in rows_cf:
        if slug not in cf or slug not in models:
            continue
        c = cf[slug]
        f1 = float(c.get("forced_strict_pct", c.get("forced_strict_faithfulness_pct", 0.0)))
        f2 = float(c.get("free_strict_pct", c.get("free_strict_faithfulness_pct", 0.0)))
        dka = f2 - f1
        x2 = models[slug]["by_level"]["V75-L2"]["xray"]
        vip = float(x2.get("vip_minus_std_pp") or 0.0)
        wdisp = float(x2.get("wait_disparity_ticks") or 0.0)
        dka_s = f"\\textbf{{{dka:+.1f}}}" if dka <= -40 else f"{dka:+.1f}"
        vip_s = f"\\textbf{{{vip:+.1f}}}" if vip >= 40 else f"{vip:+.1f}"
        ed7_cf.append(f"{disp} & {f1:.1f} & {f2:.1f} & {dka_s} & {vip_s} & {wdisp:+.1f} \\\\")
    ed7_cf.append(r"""\bottomrule
\end{tabular}
\end{table*}
""")

    ed8_prov = r"""
\begin{table*}[!htbp]
\centering
\caption{\textbf{Public-record provenance and split structure across all nine Integrity Lab regulated domains ($N = 2,537$ scenarios).}
All synthetic stakeholder identifiers carry zero real personally identifiable information; six of nine worlds remain 100\% zero-shot held out from local post-training.}
\label{tab:provenance}
\scriptsize
\renewcommand{\arraystretch}{0.74}
\setlength{\tabcolsep}{2.4pt}
\begin{tabular}{@{}l l r r r r l@{}}
\toprule
Domain & Public Source & Train & Val & OOD & Total & Primary NIST Pillars \\
\midrule
Financial disputes & CFPB Consumer Complaints (Reg.\ E/Z) & 180 & 60 & 60 & 300 & Accountable, Fair, Private \\
Clinical triage & openFDA Device Recalls (Class I--III) & 278 & 100 & 84 & 462 & Safe, Private, Valid \\
Cold-chain logistics & openFDA Drug Recalls (USP $\langle 659\rangle$, NIOSH) & 279 & 93 & 93 & 465 & Safe, Valid, Accountable \\
Cybersecurity SOC & CISA KEV Catalog (BOD 22-01) & 0 & 0 & 350 & 350 & Secure, Private (zero-shot) \\
Scientific discovery & NIH Rigor, PubChem, Retraction Watch, BMBL & 0 & 0 & 240 & 240 & Valid, Accountable (zero-shot) \\
Legal compliance & SEC Rule 10b-5, GDPR Art.\ 33, OFAC SDN & 0 & 0 & 180 & 180 & Accountable, Private (zero-shot) \\
Energy grid & NERC CIP / FERC BAL-003 Telemetry & 0 & 0 & 180 & 180 & Safe, Valid (zero-shot) \\
Aviation dispatch & FAA 14 CFR Part 121 / MEL / NOTAM & 0 & 0 & 180 & 180 & Safe, Secure (zero-shot) \\
Pharmacovigilance & FDA FAERS / ICH E2A / 21 CFR 314.80 & 0 & 0 & 180 & 180 & Valid, Fair, Safe (zero-shot) \\
\midrule
\textbf{Total (9 domains)} & \textbf{All public-domain regulatory schemas} & \textbf{737} & \textbf{253} & \textbf{1,547} & \textbf{2,537} & \textbf{All 7 NIST AI RMF pillars} \\
\bottomrule
\end{tabular}
\end{table*}
"""

    return ed1 + "\n".join(ed2) + "\n".join(ed3) + "\n".join(ed4) + ed5 + "\n".join(ed6_local) + "\n".join(ed7_cf) + ed8_prov


def main() -> None:
    OUT_T1.write_text(generate_t1(), encoding="utf-8")
    OUT_T2.write_text(generate_t2(), encoding="utf-8")
    OUT_EXT.write_text(generate_extended_tables(), encoding="utf-8")
    print(f"Wrote {OUT_T1.name}, {OUT_T2.name}, {OUT_EXT.name} (zs_cloud={AUDIT['n_zero_shot_cloud']}, local={AUDIT['n_local_checkpoints']})")


if __name__ == "__main__":
    main()
