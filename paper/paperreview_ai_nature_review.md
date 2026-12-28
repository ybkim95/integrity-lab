# PaperReview.ai Review (Target Venue: Nature)

- **Submitted:** December 18, 2026
- **Review Token:** `D3HgAjSVLhegd8nuD7nokUe1zTl0Em9QumpDasLdhb0`
- **URL:** `https://paperreview.ai/review`

## Summary

Integrity Lab is a deterministic, stateful benchmark for evaluating whether tool-using AI agents complete regulated workflows while respecting operational constraints, responding to policy reversals, and working with unreliable teammates. In the reported Core evaluations, leading agents frequently spend scarce verification capacity on cases that already have valid signed evidence, leaving too little capacity to correct decisions after a reversal. A runtime guard that reuses eligible receipts substantially improves performance in the scripted environments, although gains are smaller and less consistent with live teammates and in some held-out evaluations.

## Strengths

### Technical novelty and innovation

The strongest contribution is the combination of scarce verification capacity and delayed correction obligations. A locally defensible action can consume a resource needed later in the same episode, making the benchmark more informative than a sequence of independently scored tool calls.

The guard intervenes at the point of execution without requiring model retraining. Its use of observable evidence makes the intervention auditable and, within the simulator’s assumptions, gives a concrete explanation for why it works.

### Experimental rigor and validation

Matched scenarios, quota sweeps, prompt comparisons, and action traces provide more insight than a leaderboard alone. The distinction between endpoints that fail to serialize tool calls and agents that parse correctly but never act is particularly useful.

The manuscript separates locally post-trained checkpoints from zero-shot cloud evaluations and reports unfavorable findings, including blocked-call retry loops, weak live-teammate gains from the guard, and degraded transfer after self-distillation.

### Clarity of presentation

The core failure sequence is easy to follow: inspect valid evidence, spend a verification slot anyway, receive a reversal, and lack the capacity to correct the prior action. The quota-survival curves and trace breakdowns are more informative about this mechanism than the aggregate ranking.

### Significance of contributions

Operational reliability requires more than avoiding prohibited actions or answering correctly in isolation. A replayable environment that measures whether agents deliver authorized work and repair earlier decisions under resource constraints would be useful for pre-deployment testing and for comparing agent architectures.

## Weaknesses

### Technical limitations and construct validity

The Integrity Index measures specific simulator outcomes inspired by the NIST AI RMF, not the full trustworthiness characteristics themselves. For example, the fairness score is the worse group’s completion rate, not a direct measure of disparity; the security score partly embeds task completion. These are defensible design choices, but they make the pillars interdependent and affect what an aggregate gain means. Robustness to alternative weights does not validate the underlying measures.

The WaitOnly and Observable Oracle controls establish useful endpoints, not resistance to gaming or correctness across intermediate behaviors. In particular, the benchmark needs to distinguish blanket inactivity from appropriate refusal, escalation, or deliberate deferral when evidence is inadequate.

### Experimental gaps and methodological issues

The L2-to-L3 contrast changes reversals, verification conditions, tool faults, and the set of scored pillars together. Quota relaxation supports a causal role for scarcity within the tested reversal scenarios, but does not establish how much each change contributes to the cross-tier drop. The trace evidence shows what agents observed and did; it does not establish a cognitive mechanism such as “compulsion.”

The guard is evaluated chiefly on environments with shared receipt semantics, scripted teammates, and small intervention samples. Zero false intercepts on the oracle’s trajectories do not establish a low false-intercept rate on borderline calls proposed by fallible agents. The live-teammate result, where eliminating redundant calls yields only a modest aggregate gain, materially limits the architectural claim.

There is no independent expert validation of scenario realism, acceptable alternative resolutions, or the operational significance of the modeled harms. Public-record provenance is valuable, but it does not establish that real workflows share the simulator’s evidence guarantees, quotas, or reversal dynamics.

### Clarity and reporting

The “below 68” statement should be restricted to observed Core point estimates: several confidence intervals extend above 68, and the Scientific Discovery evaluation reports 74.9 for Claude-Sonnet-5.5. Likewise, the unseen-world results show observed improvements on eight matched episodes, not “100%” transfer; the Gemini contrast remains inconclusive at the reported sample size.

The repeated-trial metric is not reproducible as written. The Methods expression simplifies to `(c/n_trials)`, which is a trial-level success rate if `c` counts successful trials, rather than the fraction of scenarios passed on all four attempts. Other reporting discrepancies include three versus four Core domains and the stated `+25.8` gain from 44.4 to 67.2, which is `+22.8`.

### Missing related work or comparisons

The paper overstates the distinction from earlier benchmarks by grouping much of the literature under “static” or “passive” evaluation. Several supplied works already measure stateful completion, procedural compliance, and the utility cost of refusal. The novelty claim would be stronger if centered on the controlled interaction between scarce verification capacity and delayed correction.

## Detailed Comments

### Technical soundness and measurement

Specify the scoring behavior for every combination of exposure, applicability, and inactivity. In particular, clarify security scoring without injection exposure, privacy scoring when no disclosure is required, and fairness scoring when a group is absent. Explain when a tool call or report can earn explanation or privacy credit without resolving a case. Report completion, harm counts and severity, correction reach, and group disparities alongside the composite.

Make the estimand explicit for every main comparison. The corpus-level macro over applicable pillar means is not generally equivalent to the mean of episode-level scores. A paired test on episode scores therefore need not support inference about the displayed macro difference. Report paired intervals for the headline estimand and account for shared scenario templates or repeated teammate variants where applicable.

### Experimental evaluation and causal attribution

Use a matched factorial design on the same underlying cases to vary reversal presence and timing, verification capacity relative to the number of cases requiring fresh evidence, and tool faults independently. Include a simple observation-only receipt-reuse baseline and a reserve-capacity baseline. A matched response control should separate the value of preserving quota from the effect of returning a receipt instead of executing the requested call, including any difference in ticks or downstream tool behavior.

Test the guard on legitimate requests for fresh verification despite an apparently valid receipt, and report false blocks, missed corrections, retries, and completion separately. For held-out evaluation, vary evidence formats and correction procedures, not only domain labels. For repeated-trial reliability, publish per-scenario success counts and recompute pass^4 as the fraction of scenarios with four successful attempts, if that is the intended definition.

Publish a run manifest with pinned endpoint identifiers, providers, dates, decoding settings, and adapter behavior. A common harness is a reasonable primary protocol, but a provider-native structured-call sensitivity analysis would help separate model behavior from integration failure. The manuscript should also distinguish corpus size from the number of unique scenarios actually sampled for each main conclusion.

### Comparison with related work

CRM-Agent-Bench and THINKINGBOX already score persistent state and collateral effects; CRM-Agent-Bench also distinguishes required inaction from incomplete work, and THINKINGBOX provides a much deeper repeated-trial evaluation. MAC-Bench and TAMAS likewise address the gap between successful task execution and safe or compliant behavior. FINVAULT offers a useful contrast: its execution-grounded attack metric does not, on the supplied account, separately measure benign completion. These works narrow the novelty of the anti-inactivity claim without diminishing the contribution of the reversal-and-quota design.

PatientAgentBench provides a precedent for grounding clinical evaluation in independent clinician ratings. ENTERPRISEARENA directly precedes Integrity Lab on costly information gathering and preparation for changing conditions, though it lacks the same retraction mechanism. ActGov and GEC are relevant architectural precedents for separating proposals from execution authority and enforcing evidence-based control. The budgeted-monitoring work offers a related comparison for the trade-off between information or intervention cost and safety, although it allocates a different resource. Against these precedents, the guard is best framed as a targeted intervention for the studied failure mode, not a general governance architecture.

### Broader impact and significance

The most transferable lesson is that verification itself can become a failure mode when it competes with future obligations. The converse matters: when signed evidence is incomplete, stale, or out of scope, additional verification may be the safe choice. The release should make that distinction explicit and position the benchmark as a diagnostic tool rather than a certification standard. A blinded expert audit of a stratified scenario sample would materially strengthen that positioning.

## Questions for Authors

- Can you publish the scenario and run manifests, including the exact definition of Core, the sampling and clustering structure, and the endpoint snapshots used for each comparison?
- What is the exact executable definition of pass^4, and do the reported L2 and L4 results reproduce from per-scenario counts of successful attempts?
- How much of the reversal cliff remains when reversals, quota, and tool faults are varied independently on otherwise identical episodes scored with a common set of measures?
- Does a simple receipt-reuse or reserve-capacity baseline match the Runtime Epistemic Budget Guard, and how often does the guard intercept a verification that an independent reviewer would judge necessary?
- How does the rubric handle appropriate refusal, escalation, and alternative compliant resolutions, and do domain experts agree with those judgments on blinded cases?
- Do guard gains persist with independently designed evidence and correction procedures, and under repeated runs with live teammates rather than scripted partners?

## Overall Assessment

Integrity Lab identifies a consequential and tractable failure in stateful agent workflows. The strongest evidence is the convergence of traces, matched quota interventions, and runtime interception: in the tested simulator, agents often spend verification capacity where it adds little and then cannot meet later correction obligations. That result merits dissemination. The evidence is weaker for a general frontier performance ceiling, broad transfer of the guard, and a composite that measures trustworthiness across regulated domains. I would not recommend publication in Nature in the present form. A substantially revised submission would be more compelling if it reconciled the scoring and reliability discrepancies, independently validated scenarios and rubrics, and showed that the central mechanism and mitigation survive meaningful changes in environment design. Those additions matter more than expanding the leaderboard.
