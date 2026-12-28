# Integrity Lab: Original *Nature* / *Nature Machine Intelligence* Visual & Editorial Craft Blueprint

## 1. Empirical Audit of 23+ Real Published *Nature* / *Nature Machine Intelligence* / *Nature Medicine* / *Nature Communications* / *npj* Papers

We read 23+ full-text published papers in the *Nature* portfolio and visually inspected 20+ published figures and all 14 published HTML tables (plus *Nature Machine Intelligence* 2026 `LabSafety Bench` PDF pages):

### Corpus Read in Full (23 Published Papers)
1. Zhou et al. (2024) *Larger and more instructable language models become less reliable*, **Nature** (`10.1038/s41586-024-07930-y`)
2. Betley et al. (2026) *Training large language models on narrow tasks can lead to broad misalignment*, **Nature** (`10.1038/s41586-025-09937-5`)
3. Kalai et al. (2026) *Evaluating large language models for accuracy incentivizes hallucinations*, **Nature** (`10.1038/s41586-026-10549-w`)
4. Farquhar et al. (2024) *Detecting hallucinations in large language models using semantic entropy*, **Nature** (`10.1038/s41586-024-07421-0`)
5. Shumailov et al. (2024) *AI models collapse when trained on recursively generated data*, **Nature** (`10.1038/s41586-024-07566-y`)
6. Dohare et al. (2024) *Loss of plasticity in deep continual learning*, **Nature** (`10.1038/s41586-024-07711-7`)
7. Guo et al. / DeepSeek-AI (2025) *DeepSeek-R1 incentivizes reasoning in LLMs through reinforcement learning*, **Nature** (`10.1038/s41586-025-09422-z`, `PMC12443585`)
8. Hafner et al. (2025) *Mastering diverse control tasks through world models (DreamerV3)*, **Nature** (`10.1038/s41586-025-08744-2`, `PMC12003158`)
9. Boiko et al. (2023) *Autonomous chemical research with large language models (Coscientist)*, **Nature** (`10.1038/s41586-023-06792-0`, `PMC10733136`)
10. MIRA team (2026) *Towards autonomous medical artificial intelligence agents*, **Nature** (`10.1038/s41586-026-10675-5`)
11. Tu et al. (2025) *Towards conversational diagnostic artificial intelligence (AMIE)*, **Nature** (`10.1038/s41586-025-08866-7`)
12. AMIE Management team (2026) *Towards conversational artificial intelligence for disease management*, **Nature** (`10.1038/s41586-026-10764-5`)
13. Serapio-García, Safdari et al. (2025) *A psychometric framework for evaluating and shaping personality traits in large language models*, **Nature Machine Intelligence** (`10.1038/s42256-025-01115-6`, `PMC12719228`)
14. M. Bran et al. (2024) *Augmenting large language models with chemistry tools (ChemCrow)*, **Nature Machine Intelligence** (`10.1038/s42256-024-00832-8`, `PMC11116106`)
15. Zhou et al. (2026) *LabSafety Bench: Benchmarking LLMs on safety issues in scientific labs*, **Nature Machine Intelligence** (`10.1038/s42256-025-01152-1`, `arXiv:2410.14182`)
16. On-premise agents team (2026) *On-premise medical AI agents for reliable clinical decision-making*, **Nature Medicine** (`10.1038/s41591-026-04609-x`)
17. HemaGuide team (2026) *Clinical decision support in hematological malignancies using a case-grounded AI agent*, **Nature Medicine** (`10.1038/s41591-026-04494-4`)
18. Alber et al. (2025) *Medical large language models are vulnerable to data-poisoning attacks*, **Nature Medicine** (`10.1038/s41591-024-03445-1`)
19. Bean et al. (2026) *Reliability of LLMs as medical assistants for the general public: a randomized preregistered study*, **Nature Medicine** (`10.1038/s41591-025-04074-y`)
20. Hager et al. (2024) *Evaluation and mitigation of the limitations of large language models in clinical decision-making*, **Nature Medicine** (`10.1038/s41591-024-03097-1`)
21. CES team (2026) *A clinical environment simulator for dynamic AI evaluation*, **Nature Medicine** (`10.1038/s41591-026-04252-6`)
22. Griot et al. (2025) *Large Language Models lack essential metacognition for reliable medical reasoning*, **Nature Communications** (`10.1038/s41467-024-55628-6`)
23. Han et al. (2025) *Adversarial prompt and fine-tuning attacks threaten medical large language models*, **Nature Communications** (`10.1038/s41467-025-64062-1`)
24. Clusmann et al. (2025) *Prompt injection attacks on vision language models in oncology*, **Nature Communications** (`10.1038/s41467-024-55631-x`)
25. AgentClinic team (2026) *AgentClinic: a multimodal benchmark for tool-using clinical AI agents*, **npj Digital Medicine** (`10.1038/s41746-026-02674-7`)
26. Dynamic red-teaming team (2026) *Addressing benchmarking gaps in large language models for health and medicine with dynamic red-teaming*, **Nature Health** (`10.1038/s44360-026-00152-8`)

### Seven Concrete Editorial & Visual Laws Verified Directly from the Published Corpus
1. **Declarative Scientific Finding Titles**: Real *Nature* AI titles state the core empirical law rather than advertising a software brand (*"Larger and more instructable language models become less reliable"*, *"Evaluating large language models for accuracy incentivizes hallucinations"*, *"Loss of plasticity in deep continual learning"*).
   - **Integrity Lab Title**: *Rule comprehension does not guarantee operational trustworthiness in multi-agent language models*
2. **Conceptual Distinction in Opening Paragraphs**: Top *Nature* / *Nature Medicine* papers establish a crisp conceptual dichotomy up front (e.g., *operational vs decisional trust*, *scaling-up vs shaping-up*, *accuracy vs calibration*) anchored by a concrete, unforgettable real failure case.
   - **Integrity Lab Dichotomy**: *Declarative rule comprehension* vs *operational integrity under temporal policy reversal and adversarial collaboration*, anchored immediately by real paired episode `office-held_out_ood-s1005-e0` (`V75-L4`).
3. **Zero Colored Heatmap Cell Backgrounds in Published *Nature* Print Tables**: Across 14/14 published *Nature* / *Nature Medicine* / *Nature Communications* tables audited programmatically, `inline_bg_styles = 0`. All tables use pure booktabs horizontal rules on white paper, crisp alignment, explicit `mean [95% CI]` / `mean ± s.e.m.`, bold best values, and explicit statistical footnotes.
4. **Pure Editorial Vector Diagrams — Zero Dashboard Chrome**: *Semantic Entropy* Fig 1, *Loss of Plasticity* Fig 1, *Accuracy Incentivizes Hallucinations* Fig 1, and *Emergent Misalignment* Fig 1 use clean white backgrounds, 0.75–1.0 pt hairline strokes, hollow-circle node pins, muted pastel grouping bands, and real verbatim trajectory contrasts — zero heavy drop shadows or cloned dashboard layouts.
5. **Bespoke Data Visualizations Matched to Each Mechanism**:
   - *HemaGuide* Fig 2d + *On-Premise Agents* Fig 4a → Seven-pillar score matrix + lower-triangle Pearson $r$ decoupling heatmap + 95% CI forest column.
   - *Loss of Plasticity* Fig 1b + *AMIE* Fig 3 → Tier-progression curves (`V75-L1..L4`) with vertical phase-transition marker (`Reversal Onset`).
   - *On-Premise Agents* Fig 5a–b → Paired slopegraphs connecting counterfactual/domain regimes (`Forced vs Free-Choice` and `Core 4-Domain vs Zero-Shot Scientific Discovery`).
   - *DreamerV3* Fig 6 + *HemaGuide* Fig 2e → Mechanistic post-training ablation ladder + retention dumbbells + clean geometric-marker cost–integrity Pareto plot.
6. **Authentic *Nature* Section Flow**: `Abstract` → `Introduction` → `Results` (5 declarative scientific-finding subsections) → `Discussion` (synthesis + unflinching Limitations) → `Methods` (complete formal POMDP, axioms, scoring, training, and statistics) → `References` → `Extended Data Tables 1–3` (strictly `<= 20 pages` in `googledeepmind.cls`).
7. **Complete Rejection of `Health-CUA` Visual Artifacts**:
   - ZERO `#4E8EE8` / `#F27B6E` palette — replaced by original **Prussian Ink (`#1B3A5C`), Viridian (`#216B62`), Ochre (`#C98A2C`), Terracotta (`#B33A3A`), Aubergine (`#6E4B7E`), Cool Slate (`#64748B`), Warm Stone (`#F6F4EF`)**.
   - ZERO `\agentScore` / `\agentWarn` / `\agentBand` colored cell macros.
   - ZERO `Health-CUA` inbox→green-tile→2-card→cylinder→checklist→bottom-bars Fig 1 template.
   - ZERO circular maker-logo Pareto ring badges.
