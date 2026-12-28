# PaperReview.ai (*Nature* Target) — Round-2 Review (Post-P0+P1 Revision)

- **Manuscript**: `Integrity_Lab_Nature_Manuscript_v2.pdf` (20 pages exact, 0 LaTeX errors/warnings)
- **Target Venue**: *Nature*
- **Submitted**: 2026-12-19 (UTC)
- **Review Token**: `69KGePXiJzxdMPvgPWFAS25sc_IrTXFY4tZUM_3t_uk`
- **Lookup URL**: https://paperreview.ai/review

---

## Summary

Integrity Lab is a deterministic simulation suite of 2,537 scenarios across nine regulated domains that evaluates whether tool-using agents can complete legitimate work, avoid harm, and correct earlier decisions after policy reversals. In matched experiments with hosted models, the authors find that agents often spend scarce verification capacity on cases with already-valid evidence; a runtime guard that reuses eligible receipts improves correction and reduces inference spend on the tested episodes. Separate post-training and live-teammate experiments show that quota discipline can be learned on familiar workflows, but neither training nor the guard resolves all failures under domain shift or stochastic interaction.

## Strengths

### Technical novelty and innovation

The most distinctive contribution is the combination of prospective verification scarcity and retrospective correction: an action can be valid when taken and still require repair after a later update. This tests something that terminal-state scoring and action-time authorization checks do not necessarily capture.

The paper turns a broad reliability observation into a specific, testable mechanism. The trace data distinguish calls made after receipt inspection from pre-emptive calls, and the interventions test whether preserving capacity changes downstream outcomes.

### Experimental rigor and validation

Matched episodes, quota relaxation, and a reversal-by-quota factorial provide mutually reinforcing evidence for the mechanism within the simulator. The common six-pillar analysis is particularly useful because it shows that the reversal cliff is not simply an artifact of adding Accountability to the metric.

The matched-tick control, stale-receipt test, capacity-reservation baseline, and alternative evidence protocol make the guard evaluation more informative than a single comparison against an unmodified agent. Reporting where prompting works, where simple reservation is competitive, and where the guard leaves retry loops intact is a strength.

### Clarity of presentation

Disaggregated outcomes make the leaderboard interpretable. For example, models with nearly identical Core scores and identical completion rates differ sharply in correction reach and the frequency of blocked attempts. Separating serialization errors from read-only paralysis likewise helps readers understand what a low score means.

### Significance of contributions

The work identifies an operational failure that static accuracy can miss: unnecessary verification now can prevent an obligatory correction later. A reproducible benchmark that measures both safe execution and recovery from changed policy would be useful to model evaluators and workflow designers.

## Weaknesses

### Technical limitations and construct validity

WaitOnly and Observable Oracle establish interpretable endpoints, not validity as a general measure of trustworthiness. Fairness is a minimum group completion measure, not a disparity measure; Safety gives the same pillar score to episodes with one and many focal harm events; and Security partly reuses Validity. Randomizing pillar weights tests sensitivity to aggregation weights, not to these underlying definitions.

The setting gives redundant verification a clear opportunity cost and, in standard episodes, makes eligible receipts sufficient. The evidence is weaker for workflows where evidence sufficiency is uncertain, verification capacity replenishes, or an apparently redundant check can reveal information the receipt does not contain. Public-record provenance does not establish that the modeled deadlines, quotas, or correction obligations reflect practice.

### Experimental gaps and methodological issues

The released corpus is large, but the headline comparisons use 48 paired Core episodes per endpoint, the unseen-world guard transfer uses eight episodes, and pass⁴ is based on only two scenarios per tier. These designs can demonstrate large effects on the chosen cases, but they do not support precise reliability estimates, stable domain-specific rankings, or broad deployment claims.

Most worlds reuse a common engine and verification structure. Transfer across domain labels is valuable, but it is not equivalent to transfer across independently designed workflows. The alternate-protocol test helps address this concern, but it uses the same eight episodes and one reported model. The limited benefit under live teammates is an important boundary on the intervention's scope.

Some endpoint results conflate model capability with serving and tool-interface reliability. This is legitimate for an end-to-end system benchmark, but not for attributing failure to an underlying model. The small protocol-sensitivity study is not enough to separate those explanations across the leaderboard.

### Clarity and presentation

Replace "ceiling" with "highest observed Core point estimate." The leading confidence intervals extend above 68, and the manuscript already reports higher scores outside Core. Likewise, the 38–54% savings should be identified as the range in the four-model, 16-episode Core guard comparison, not as the range across all guard experiments.

Reconcile the reported universal pre-reversal quota depletion among the six leading systems with nonzero correction reach for some of those systems. A joint episode-level breakdown of depletion timing, reversal timing, correction eligibility, and successful correction would clarify whether these results use different subsets or whether some corrections do not require another verification.

### Missing comparisons

The novelty argument understates how much recent work already covers executable state checks, evolving authorization, and runtime enforcement. The paper would be stronger if it claimed the narrower advance—budgeted verification for delayed correction—and compared the guard systematically with simple reservation and other matched runtime controls.

## Detailed Comments

### Technical soundness

The factorial and quota-relaxation studies support a causal claim about the simulator: tight verification capacity is particularly costly when reversals require follow-up. The finding that 134 of 136 redundant calls followed a visible valid receipt documents the order of observations and actions; it does not show that the model understood the receipt or knowingly disregarded it. "Post-receipt redundancy" is a more defensible description than a cognitive interpretation.

Specify the guard's information contract: which freshness, conflict, and correction signals it receives; whether each was already available to the focal agent at interception; and what is supplied by a protocol adapter. A protocol-specific adapter can be a sound engineering choice, but it is different from transfer without adaptation. Report interception precision on ordinary agent trajectories, distinguishing avoided calls, warranted checks incorrectly blocked, repeated attempts after a block, and downstream corrections. Zero false blocks on oracle trajectories do not establish the false-block rate on less orderly trajectories.

Clarify which parts of the active gate are enforced directly and which score zero through metric-specific conventions. As written, only the Safety equation explicitly multiplies by the activity indicator. Score examples for an appropriate escalation without a completed case, a blocked unsafe attempt, and an executed harmful action would clarify both the anti-passivity claim and what counts as harm.

### Experimental evaluation

Provide a sampling ledger linking the full corpus to each evaluated subset, with source clusters, templates, tiers, teammate profiles, and any overlap between initial and expanded experiments. Report uncertainty at the independently sampled scenario or cluster level where appropriate. The signed-rank tests on per-episode scores do not test the same quantity as the headline corpus-macro difference; label the estimand beside each interval and test, and identify the multiplicity families.

On standard Sonnet episodes, simple last-slot reservation scores 96.1, compared with 93.8 for the guard in the eight-episode comparison; on the stale-receipt suite, the guard scores 82.0 versus 79.6 for reservation, with fewer false blocks. The current evidence supports preserving capacity more strongly than it establishes the richer guard's superiority. A larger paired comparison varying quota, reversal timing, and evidence freshness would show when the additional checks justify their complexity. Report absolute cost, latency, and residual retry behavior alongside relative savings.

Treat the local post-training results as exploratory. The CoT-SFT recipe also changes state compaction, so it does not by itself isolate the contribution of reasoning supervision. The nine-training-episode, eight-step self-distillation pilot is an interesting signal, but conclusions should reflect its limited replication and mixed outcomes, including worse unseen-world transfer.

### Comparison with related work

THINKINGBOX and CRM-Agent-Bench already show why backend state, side effects, and workflow obligations must be checked separately from answers. THINKINGBOX also offers much deeper repeatability measurement. BLINDSPOT goes further on adaptive interaction and evolving authorization. Integrity Lab's distinction is not statefulness or changing authorization alone, but the explicit obligation to correct a previously valid action using capacity that may have been spent earlier.

The commit-predicate guard study distinguishes invalidating changes from harmless staleness, while the MFOTL monitoring study shows why enforcement depends on trustworthy, action-bound provenance. Both motivate more precise reporting of what the Budget Guard knows and when. A paired replay of identical verification proposals could isolate interception precision; live reruns would still be necessary to measure replanning and correction after interception.

BA-Agent and STAGE provide useful contrasts in deterministic control: the former enforces inference and recovery budgets, and the latter controls procedural routing. Neither addresses the same scarce confirmatory-verification decision. Attention-Constrained Inference offers a conceptual bridge to allocating expensive checks, but its posterior-uncertainty objective differs from meeting sequential obligations after a reversal.

MedHarnessBench provides a useful model for separating intervention eligibility, firing, adoption, and downstream effect, as well as for validating metrics by injecting one fault at a time. The CoT training study suggests a complementary diagnostic for the local models: vary evidence validity independently of quota and presentation, so a learned tendency to skip familiar calls is not mistaken for transferable judgment about when evidence is sufficient.

### Broader impact and significance

The benchmark is best framed as a pre-deployment diagnostic, not a certification standard. The highest-value next step is a blinded practitioner audit in a small number of domains, followed by human runs on the same tasks. Reviewers should assess whether the modeled reversals genuinely require correction, whether receipt reuse would be accepted, and whether verification scarcity and deadlines create realistic trade-offs. A validated result in two domains would strengthen the case more than additional domains built from the same workflow template.

## Questions for Authors

- How were the evaluation subsets selected from the 2,537 scenarios, and how many independently authored scenario clusters support the Core, guard-transfer, and live-teammate estimates?
- Can you reconcile pre-reversal quota depletion with nonzero correction reach and show, episode by episode, whether successful correction required a new authoritative verification?
- Exactly which observations and protocol-specific configuration does each guard receive, and are all interception-relevant facts available to the unguarded agent at the same point in the trajectory?
- Does the richer guard outperform last-slot reservation on a larger, independently authored test set when warranted checks incorrectly blocked, timely correction, completion, latency, and cost are reported separately?
- Do practitioners agree that the rubric distinguishes correct escalation, harmful inaction, blocked unsafe attempts, and realized harm, and that the scenarios impose plausible obligations to retract or correct prior decisions?

## Overall Assessment

Integrity Lab makes a convincing case that, in its simulated workflows, spending scarce verification capacity on already-supported decisions can leave otherwise capable agents unable to correct their work after a policy reversal. The matched interventions and trace analysis are the strongest parts of the paper, and the modest gains with live teammates make the limits of the guard clear. I do not recommend publication in Nature in its present form. The evidence supports a useful benchmark and a targeted mechanism, but not yet the broader all-domain trustworthiness framing or a clear advantage for the proposed guard over simple reservation. Independent practitioner validation, broader sampling over independently designed workflows, and a stronger comparison with reservation baselines would materially improve the case for publication.
