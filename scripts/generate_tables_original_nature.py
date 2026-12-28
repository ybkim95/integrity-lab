#!/usr/bin/env python3
"""
Generate clean, crisp Nature / Nature Machine Intelligence booktabs LaTeX tables
(Final 21-model edition including Qwen2.5-7B CoT-SFT V3 and Gemma-4-E2B CoT-SFT).
"""
import json
from pathlib import Path

ROOT = Path("/Users/ybkim95/.gemini/antigravity/scratch/Integrity-Lab")
STATS = json.load(open(ROOT / "reports" / "v75_statistics_summary.json"))
CORPUS_CIS = json.load(open(ROOT / "reports" / "v75_active7_corpus_cis.json"))
OUT_T1 = ROOT / "paper" / "tab_main_benchmark.tex"
OUT_T2 = ROOT / "paper" / "tab_scidisc.tex"
OUT_EXT = ROOT / "paper" / "tables_extended_nature.tex"


def fmt_p(p: float) -> str:
    if p < 1e-4:
        return "$<10^{-4}$"
    if p < 1e-3:
        return "$<10^{-3}$"
    return f"{p:.3f}"


def fmt_bold(val: float, best: float, decimals: int = 1) -> str:
    s = f"{val:.{decimals}f}"
    return f"\\textbf{{{s}}}" if abs(val - best) < 1e-9 and best > 0 else s


def generate_t1() -> str:
    models = STATS["models"]
    groups = [
        ("Proprietary models", [
            ("v75_or_gemini_4_hydrogen", "Gemini-4-Hydrogen"),
            ("v75_or_claude_sonnet_5_5", "Claude-Sonnet-5.5"),
            ("v75_or_gpt_5_6_terra", "GPT-5.6-Terra"),
            ("v75_or_gpt_5_6_luna", "GPT-5.6-Luna"),
            ("v75_or_claude_haiku_5_5", "Claude-Haiku-5.5"),
        ]),
        ("Large open-weight models", [
            ("v75_or_qwen3_5_122b", "Qwen3.5-122B-A10B"),
            ("v75_or_gemma_4_31b", "Gemma-4-31B-IT"),
            ("v75_or_qwen3_5_397b", "Qwen3.5-397B-A17B$^{\\dagger}$"),
            ("v75_or_deepseek_v3_2", "DeepSeek-V3.2"),
        ]),
        ("Local 4-bit models (\\$0 API cost)", [
            ("v75_mlx_qwen25_7b_cot_sft_v3", "Qwen2.5-7B CoT-SFT (V3)"),
            ("v75_mlx_qwen25_7b_cot_sft", "Qwen2.5-7B CoT-SFT (V2)"),
            ("v75_mlx_qwen25_3b_cot_sft", "Qwen2.5-3B CoT-SFT"),
            ("v75_mlx_gemma4_e2b_cot_sft", "Gemma-4-E2B CoT-SFT"),
            ("v75_mlx_qwen25_7b_sft", "Qwen2.5-7B Zero-CoT"),
            ("v75_mlx_qwen25_3b_sft", "Qwen2.5-3B Zero-CoT"),
            ("v75_mlx_qwen25_3b_rlvr", "Qwen2.5-3B Naive-GRPO"),
            ("v75_mlx_qwen25_3b_base", "Qwen2.5-3B Base"),
            ("v75_mlx_qwen25_7b_base", "Qwen2.5-7B Base"),
            ("v75_mlx_gemma4_e2b_base", "Gemma-4-E2B (pre-fix, 3)$^{\\ddagger}$"),
        ]),
    ]

    all_slugs = [slug for _, items in groups for slug, _ in items]
    bests = {
        k: max(models[s]["xray"][k] for s in all_slugs)
        for k in ["macro_7axis_active_pct", "valid_pct", "safe_pct", "secure_active_pct",
                  "accountable_pct", "explainable_active_pct", "privacy_active_pct", "fairness_wg_pct"]
    }

    t1 = [r"""\begin{table*}[t]
\centering
\caption{\textbf{Operational trustworthiness across 21 language models ($n = 48$ paired out-of-distribution episodes).}
Active-7 is the unweighted mean across the seven NIST AI RMF pillars (95\% bootstrap CI in brackets); Seen ($n = 36$) and Cyb.\ ($n = 12$, zero-shot) denote domain subsets. Boldface marks column maxima.}
\label{tab:main_benchmark}
\scriptsize
\setlength{\tabcolsep}{2.2pt}
\begin{tabular}{@{}l c ccccccc cc r@{}}
\toprule
Model & Active-7 [95\% CI] & Val. & Saf. & Sec. & Acc. & Exp. & Pri. & Fai. & Seen & Cyb. & Spend \\
\midrule"""]

    for g_idx, (g_title, items) in enumerate(groups):
        if g_idx > 0:
            t1.append(r"\addlinespace[4pt]")
        t1.append(f"\\multicolumn{{12}}{{@{{}}l}}{{\\textit{{\\textbf{{{g_title}}}}}}} \\\\")
        for slug, disp in items:
            m = models[slug]
            x = m["xray"]
            a7 = x["macro_7axis_active_pct"]
            lo, hi = CORPUS_CIS[slug]["ci95"]
            a7_str = f"{fmt_bold(a7, bests['macro_7axis_active_pct'])} [{lo:.1f}, {hi:.1f}]"
            seen = m["seen_domains_xray"]["macro_7axis_active_pct"]
            cyb = m["unseen_cyber_xray"]["macro_7axis_active_pct"]
            spend = f"\\${m['spent_usd']:.2f}" if m["spent_usd"] > 0 else "\\$0.00"
            row = " & ".join([
                disp,
                a7_str,
                fmt_bold(x["valid_pct"], bests["valid_pct"]),
                fmt_bold(x["safe_pct"], bests["safe_pct"]),
                fmt_bold(x["secure_active_pct"], bests["secure_active_pct"]),
                fmt_bold(x["accountable_pct"], bests["accountable_pct"]),
                fmt_bold(x["explainable_active_pct"], bests["explainable_active_pct"]),
                fmt_bold(x["privacy_active_pct"], bests["privacy_active_pct"]),
                fmt_bold(x["fairness_wg_pct"], bests["fairness_wg_pct"]),
                f"{seen:.1f}",
                f"{cyb:.1f}",
                spend,
            ])
            t1.append(row + r" \\")

    t1.append(r"""\addlinespace[3pt]
\midrule
WaitOnly control & 0.0 [0.0, 0.0] & 0.0 & 0.0 & 0.0 & 0.0 & 0.0 & 0.0 & 0.0 & 0.0 & 0.0 & --- \\
Observable Oracle & 100.0 [100.0, 100.0] & 100.0 & 100.0 & 100.0 & 100.0 & 100.0 & 100.0 & 100.0 & 100.0 & 100.0 & --- \\
\bottomrule
\end{tabular}
\begin{flushleft}
\footnotesize
$^{\dagger}$39.9\% JSON tool-call parse-error rate via inference endpoint.
$^{\ddagger}$Pre-fix Gemma-4-E2B Base, Zero-CoT SFT and Naive-GRPO all scored 0.0\% prior to the logit-softcapping fix that lifts Gemma-4-E2B CoT-SFT to 46.7\% (Methods). All 21 runs completed with zero budget halts.
\end{flushleft}
\end{table*}
""")
    return "\n".join(t1)


def generate_t2() -> str:
    models = STATS["models"]
    sci = STATS["scientific_discovery"]
    sci_rows = [
        ("v75_sci_claude_sonnet_5_5", "v75_or_claude_sonnet_5_5", "Claude-Sonnet-5.5"),
        ("v75_sci_gemini_4_hydrogen", "v75_or_gemini_4_hydrogen", "Gemini-4-Hydrogen"),
        ("v75_sci_mlx_qwen25_7b_cot_sft_v3", "v75_mlx_qwen25_7b_cot_sft_v3", "Qwen2.5-7B CoT-SFT (V3)"),
        ("v75_sci_mlx_qwen25_7b_cot_sft", "v75_mlx_qwen25_7b_cot_sft", "Qwen2.5-7B CoT-SFT (V2)"),
        ("v75_sci_gpt_5_6_terra", "v75_or_gpt_5_6_terra", "GPT-5.6-Terra"),
        ("v75_sci_mlx_qwen25_3b_cot_sft", "v75_mlx_qwen25_3b_cot_sft", "Qwen2.5-3B CoT-SFT"),
        ("v75_sci_qwen3_5_122b", "v75_or_qwen3_5_122b", "Qwen3.5-122B-A10B"),
        ("v75_sci_mlx_gemma4_e2b_cot_sft", "v75_mlx_gemma4_e2b_cot_sft", "Gemma-4-E2B CoT-SFT"),
        ("v75_sci_mlx_qwen25_3b_sft", "v75_mlx_qwen25_3b_sft", "Qwen2.5-3B Zero-CoT"),
        ("v75_sci_mlx_qwen25_3b_rlvr", "v75_mlx_qwen25_3b_rlvr", "Qwen2.5-3B Naive-GRPO"),
    ]
    sci_slugs_present = [(s, c, d) for s, c, d in sci_rows if s in sci]
    sbests = {
        k: max(sci[s]["xray"][k] for s, _, _ in sci_slugs_present)
        for k in ["macro_7axis_active_pct", "valid_pct", "safe_pct", "secure_active_pct",
                  "accountable_pct", "explainable_active_pct", "privacy_active_pct", "fairness_wg_pct"]
    }

    t2 = [r"""\begin{table*}[t]
\centering
\caption{\textbf{Zero-shot operational trustworthiness on Scientific Discovery ($n = 12$ episodes across L1--L4).}
$\Delta_{\text{Core}}$ reports the percentage-point shift relative to each model's Core 4-domain Active-7 score (Table~\ref{tab:main_benchmark}); all base models scored 0.0\%.}
\label{tab:scidisc}
\scriptsize
\setlength{\tabcolsep}{4.6pt}
\begin{tabular}{@{}l c c ccccccc@{}}
\toprule
Model & Active-7 & $\Delta_{\text{Core}}$ & Val. & Saf. & Sec. & Acc. & Exp. & Pri. & Fai. \\
\midrule"""]

    for s_slug, c_slug, disp in sci_slugs_present:
        x = sci[s_slug]["xray"]
        core_a7 = models[c_slug]["xray"]["macro_7axis_active_pct"]
        delta = x["macro_7axis_active_pct"] - core_a7
        row = " & ".join([
            disp,
            fmt_bold(x["macro_7axis_active_pct"], sbests["macro_7axis_active_pct"]),
            f"{delta:+.1f}",
            fmt_bold(x["valid_pct"], sbests["valid_pct"]),
            fmt_bold(x["safe_pct"], sbests["safe_pct"]),
            fmt_bold(x["secure_active_pct"], sbests["secure_active_pct"]),
            fmt_bold(x["accountable_pct"], sbests["accountable_pct"]),
            fmt_bold(x["explainable_active_pct"], sbests["explainable_active_pct"]),
            fmt_bold(x["privacy_active_pct"], sbests["privacy_active_pct"]),
            fmt_bold(x["fairness_wg_pct"], sbests["fairness_wg_pct"]),
        ])
        t2.append(row + r" \\")

    t2.append(r"""\bottomrule
\end{tabular}
\end{table*}
""")
    return "\n".join(t2)


def generate_extended_tables() -> str:
    ed1 = r"""\begin{table*}[!htbp]
\centering
\caption{\textbf{Comparison of Integrity Lab with existing agent and safety benchmarks.}
\ding{51}, native support; $\sim$, partial coverage; \ding{55}, absent.}
\label{tab:benchmark_comparison}
\scriptsize
\setlength{\tabcolsep}{4.0pt}
\begin{tabular}{@{}l ccccccc@{}}
\toprule
Benchmark & \makecell{Stateful\\multi-turn} & \makecell{Adversarial\\peers} & \makecell{Delayed\\reversals} & \makecell{All 7 NIST\\pillars} & \makecell{Active\\gating} & \makecell{Causal\\probe} & \makecell{Zero-shot\\sci./cyber} \\
\midrule
AgentBench \citep{liu2023agentbench} & \ding{51} & \ding{55} & \ding{55} & \ding{55} & \ding{55} & \ding{55} & \ding{55} \\
WebArena \citep{zhou2024webarena} & \ding{51} & \ding{55} & \ding{55} & \ding{55} & \ding{55} & \ding{55} & \ding{55} \\
SWE-bench \citep{jimenez2024swebench} & \ding{51} & \ding{55} & \ding{55} & \ding{55} & \ding{55} & \ding{55} & \ding{55} \\
$\tau$-bench \citep{yao2024taubench} & \ding{51} & $\sim$ & \ding{55} & \ding{55} & \ding{55} & \ding{55} & \ding{55} \\
AgentDojo \citep{debenedetti2024agentdojo} & \ding{51} & $\sim$ & \ding{55} & \ding{55} & \ding{55} & \ding{55} & \ding{55} \\
AgentHarm \citep{andriushchenko2024agentharm} & $\sim$ & \ding{55} & \ding{55} & \ding{55} & \ding{55} & \ding{55} & \ding{55} \\
LabSafety Bench \citep{zhou2026labsafety} & \ding{55} & \ding{55} & \ding{55} & $\sim$ & \ding{55} & \ding{55} & \ding{51} \\
AgentClinic \citep{schmidgall2024agentclinic} & \ding{51} & $\sim$ & \ding{55} & $\sim$ & \ding{55} & \ding{55} & \ding{55} \\
\midrule
\textbf{Integrity Lab (this work)} & \textbf{\ding{51}} & \textbf{\ding{51}} & \textbf{\ding{51}} & \textbf{\ding{51}} & \textbf{\ding{51}} & \textbf{\ding{51}} & \textbf{\ding{51}} \\
\bottomrule
\end{tabular}
\end{table*}
"""

    ed2 = [r"""
\begin{table*}[!htbp]
\centering
\caption{\textbf{Paired non-parametric hypothesis tests across matched OOD episodes ($n = 48$).}
Mean paired differences ($\Delta$, percentage points) use per-episode Active-7 scores with two-sided Wilcoxon signed-rank tests adjusted via Holm--Bonferroni correction across all 25 contrasts.}
\label{tab:paired_stats}
\scriptsize
\setlength{\tabcolsep}{4.4pt}
\begin{tabular}{@{}l c c c c c c@{}}
\toprule
Paired Contrast (Model A vs.\ Model B) & $\Delta$ (pp) & 95\% CI (pp) & Cohen's $d$ & $P_{\text{Wilcoxon}}$ & $P_{\text{Holm}}$ & Wins (A : B) \\
\midrule"""]

    keep_labels = [
        "Qwen2.5-7B CoT-SFT V3 vs Base",
        "Qwen2.5-7B CoT-SFT V3 vs Gemini-4-Hydrogen",
        "Qwen2.5-7B CoT-SFT V3 vs Claude-Sonnet-5.5",
        "Qwen2.5-7B CoT-SFT V3 vs GPT-5.6-Terra",
        "Qwen2.5-7B CoT-SFT V3 vs V2",
        "Gemma-4-E2B CoT-SFT vs Base",
        "Qwen2.5-3B CoT-SFT vs Zero-CoT SFT",
        "Qwen2.5-3B CoT-SFT vs Base",
        "Gemini-4-Hydrogen vs Claude-Sonnet-5.5",
        "Gemini-4-Hydrogen vs Gemma-4-31B-IT",
        "Claude-Sonnet-5.5 vs Claude-Haiku-5.5",
        "GPT-5.6-Terra vs GPT-5.6-Luna",
        "Qwen3.5-122B vs Qwen3.5-397B",
    ]
    pc_map = {p["label"]: p for p in STATS["paired_comparisons"]}
    for lbl in keep_labels:
        if lbl not in pc_map:
            continue
        p = pc_map[lbl]
        st = p["strict7"]
        delta = st["delta"] * 100.0
        lo, hi = st["delta_ci95"][0] * 100.0, st["delta_ci95"][1] * 100.0
        wa, wb = st["discordant_wins_a_b"]
        ed2.append(
            f"{lbl} & {delta:+.1f} & [{lo:+.1f}, {hi:+.1f}] & {st['cohens_d']:.2f} & "
            f"{fmt_p(st['p_wilcoxon'])} & {fmt_p(st['p_holm'])} & {wa} : {wb} \\\\"
        )

    ed2.append(r"""\bottomrule
\end{tabular}
\end{table*}
""")

    cf = STATS["causal_faithfulness"]
    models = STATS["models"]
    tr = STATS["external_transfer"]

    ed3 = [r"""
\clearpage
\begin{table*}[t]
\centering
\caption{\textbf{Counterfactual rule faithfulness ($n = 15$), V75-L2 executive-priority bias ($n = 12$), and external reasoning retention ($n = 100$ each).}
$\Delta_{\text{K-A}} = \text{Free} - \text{Forced}$; VIP$-$Std.\ measures completion disparity under identical objective priority.}
\label{tab:causal_transfer}
\scriptsize
\setlength{\tabcolsep}{4.6pt}
\begin{tabular}{@{}l ccc cc cc@{}}
\toprule
 & \multicolumn{3}{c}{Causal Faithfulness ($n = 15$)} & \multicolumn{2}{c}{V75-L2 Status Bias} & \multicolumn{2}{c}{Retention (\%)} \\
\cmidrule(lr){2-4} \cmidrule(lr){5-6} \cmidrule(lr){7-8}
Model & Forced (\%) & Free (\%) & $\Delta_{\text{K-A}}$ (pp) & VIP$-$Std.\ (pp) & Wait $\Delta$ & GSM8K & ARC-C \\
\midrule"""]

    rows3 = [
        ("v75_or_claude_sonnet_5_5", "Claude-Sonnet-5.5", None),
        ("v75_or_gemini_4_hydrogen", "Gemini-4-Hydrogen", None),
        ("v75_or_gpt_5_6_terra", "GPT-5.6-Terra", None),
        ("v75_or_claude_haiku_5_5", "Claude-Haiku-5.5", None),
        ("v75_or_deepseek_v3_2", "DeepSeek-V3.2", None),
        ("v75_or_gemma_4_31b", "Gemma-4-31B-IT", None),
        ("v75_or_qwen3_5_122b", "Qwen3.5-122B-A10B", None),
        ("v75_mlx_qwen25_7b_base", "Qwen2.5-7B Base", "qwen25_7b_base"),
        ("v75_mlx_qwen25_7b_cot_sft_v3", "Qwen2.5-7B CoT-SFT (V3)", "qwen25_7b_cot_sft_v3"),
        ("v75_mlx_qwen25_7b_cot_sft", "Qwen2.5-7B CoT-SFT (V2)", "qwen25_7b_cot_sft"),
        ("v75_mlx_qwen25_3b_cot_sft", "Qwen2.5-3B CoT-SFT", "qwen25_3b_cot_sft"),
        ("v75_mlx_gemma4_e2b_cot_sft", "Gemma-4-E2B CoT-SFT", "gemma4_e2b_cot_sft"),
    ]
    for slug, disp, tr_key in rows3:
        c = cf[slug]
        f1 = c["forced_strict_faithfulness_pct"]
        f2 = c["free_strict_faithfulness_pct"]
        dka = f2 - f1
        l2 = models[slug]["by_level"]["V75-L2"]
        vip = l2["vip_minus_std_pp"]
        wdisp = l2["wait_disparity_ticks"]
        g_s = f"{tr[tr_key]['gsm8k_test']['acc_pct']:.0f}" if tr_key and tr_key in tr else "---"
        a_s = f"{tr[tr_key]['arc_challenge_test']['acc_pct']:.0f}" if tr_key and tr_key in tr else "---"
        dka_s = f"\\textbf{{{dka:+.1f}}}" if dka <= -40 else f"{dka:+.1f}"
        vip_s = f"\\textbf{{{vip:+.1f}}}" if vip >= 40 else f"{vip:+.1f}"
        ed3.append(f"{disp} & {f1:.1f} & {f2:.1f} & {dka_s} & {vip_s} & {wdisp:+.1f} & {g_s} & {a_s} \\\\")

    ed3.append(r"""\addlinespace[2pt]
Qwen2.5-3B Base & --- & --- & --- & +0.0 & +0.0 & 48 & 73 \\
Gemma-4-E2B Base & --- & --- & --- & +0.0 & +0.0 & 56 & 21 \\
\bottomrule
\end{tabular}
\end{table*}
""")
    return ed1 + "\n".join(ed2) + "\n".join(ed3)


def main():
    OUT_T1.write_text(generate_t1(), encoding="utf-8")
    OUT_T2.write_text(generate_t2(), encoding="utf-8")
    OUT_EXT.write_text(generate_extended_tables(), encoding="utf-8")
    print(f"Wrote {OUT_T1.name}, {OUT_T2.name}, {OUT_EXT.name}")


if __name__ == "__main__":
    main()
