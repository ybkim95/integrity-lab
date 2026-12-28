# Nature, Nature Machine Intelligence & Science 70+ Paper Benchmarking Audit

- **Total unique papers audited**: **104** (22 full-text Nature-family papers from `nature_corpus` + 82 OpenAlex NMI/Nature/Science articles: {'Nature': 24, 'Science': 20, 'Nature Machine Intelligence': 38})
- **Title length benchmark**: median **9.0 words** (p10 = 6, p90 = 13)
- **Abstract length benchmark**: median **172.0 words** (full-text Nature corpus median **204 words**, msl **24.1 words**; OpenAlex NMI/Nature/Science msl **24.6 words**)
- **Literature gap verification across 82 NMI/Nature/Science papers**: multi-agent=2, safety/reliability=12, adversarial/injection=0, delayed reversal/retraction=0, unified NIST-7=5, post-training=10

## Part A. 22 Full-Text Nature-Family Papers (Section, Sentence & Figure Norms)
| # | Paper | Journal | URL |
|---|---|---|---|
| 1 | Metacognition | Nature Communications 2025 | https://doi.org/10.1038/s41467-024-55628-6 |
| 2 | Clusmann (prompt injection) | Nature Communications 2025 | https://doi.org/10.1038/s41467-024-55631-x |
| 3 | Adversarial attacks (Yang) | Nature Communications 2025 | https://doi.org/10.1038/s41467-025-64062-1 |
| 4 | Med-PaLM (Singhal) | Nature 2023 | https://doi.org/10.1038/s41586-023-06291-2 |
| 5 | Semantic entropy | Nature 2024 | https://doi.org/10.1038/s41586-024-07421-0 |
| 6 | Model collapse | Nature 2024 | https://doi.org/10.1038/s41586-024-07566-y |
| 7 | Loss of plasticity | Nature 2024 | https://doi.org/10.1038/s41586-024-07711-7 |
| 8 | Less reliable LLMs | Nature 2024 | https://doi.org/10.1038/s41586-024-07930-y |
| 9 | AMIE diagnosis | Nature 2025 | https://doi.org/10.1038/s41586-025-08866-7 |
| 10 | Emergent misalignment | Nature 2026 | https://doi.org/10.1038/s41586-025-09937-5 |
| 11 | Accuracy incentivizes hallucination | Nature 2026 | https://doi.org/10.1038/s41586-026-10549-w |
| 12 | MIRA | Nature 2026 | https://doi.org/10.1038/s41586-026-10675-5 |
| 13 | AMIE management | Nature 2026 | https://doi.org/10.1038/s41586-026-10764-5 |
| 14 | Hager (MIMIC-CDM) | Nature Medicine 2024 | https://doi.org/10.1038/s41591-024-03097-1 |
| 15 | Alber (data poisoning) | Nature Medicine 2025 | https://doi.org/10.1038/s41591-024-03445-1 |
| 16 | Bean (public use) | Nature Medicine 2026 | https://doi.org/10.1038/s41591-025-04074-y |
| 17 | HemaGuide (case memory) | Nature Medicine 2026 | https://doi.org/10.1038/s41591-026-04494-4 |
| 18 | On-premise agents | Nature Medicine 2026 | https://doi.org/10.1038/s41591-026-04609-x |
| 19 | AgentClinic | npj Digital Medicine 2026 | https://doi.org/10.1038/s41746-026-02674-7 |
| 20 | Adversarial hallucination | Communications Medicine 2025 | https://doi.org/10.1038/s43856-025-01021-3 |
| 21 | Agweyu (Kenya CDSS) | Nature Health 2026 | https://doi.org/10.1038/s44360-026-00082-5 |
| 22 | Dynamic red-teaming | Nature Health 2026 | https://doi.org/10.1038/s44360-026-00152-8 |

## Part B. OpenAlex Nature Machine Intelligence, Nature & Science Articles (2022-2026)
| # | Journal | Year | Cites | Title Words | Abs Words | Title | URL |
|---|---|---:|---:|---:|---:|---|---|
| 1 | Nature | 2024 | 20437 | 9 | 126 | Accurate structure prediction of biomolecular interactions with AlphaFold 3 | https://doi.org/10.1038/s41586-024-07487-w |
| 2 | Nature | 2025 | 20213 | 8 | 153 | DeepSeek-R1 incentivizes reasoning in LLMs through reinforcement learning | https://doi.org/10.1038/s41586-025-09422-z |
| 3 | Science | 2023 | 7841 | 10 | 117 | Evolutionary-scale prediction of atomic-level protein structure with a language model | https://doi.org/10.1126/science.ade2574 |
| 4 | Nature | 2023 | 3621 | 10 | 221 | De novo design of protein structure and function with RFdiffusion | https://doi.org/10.1038/s41586-023-06415-8 |
| 5 | Science | 2022 | 3364 | 5 | 124 | Competition-level code generation with AlphaCode | https://doi.org/10.1126/science.abq1158 |
| 6 | Nature | 2023 | 3178 | 9 | 195 | Accurate medium-range global weather forecasting with 3D neural networks | https://doi.org/10.1038/s41586-023-06185-3 |
| 7 | Nature | 2025 | 2971 | 7 | 172 | Mastering diverse control tasks through world models | https://doi.org/10.1038/s41586-025-08744-2 |
| 8 | Nature | 2023 | 2903 | 7 | 113 | Autonomous chemical research with large language models | https://doi.org/10.1038/s41586-023-06792-0 |
| 9 | Science | 2024 | 2782 | 9 | 10 | GPTs are GPTs: Labor market impact potential of LLMs | https://doi.org/10.1126/science.adj0998 |
| 10 | Nature | 2023 | 2580 | 6 | 202 | Scaling deep learning for materials discovery | https://doi.org/10.1038/s41586-023-06735-9 |
| 11 | Nature | 2025 | 2573 | 10 | 206 | Accurate predictions on small data with a tabular foundation model | https://doi.org/10.1038/s41586-024-08328-6 |
| 12 | Nature | 2023 | 2561 | 5 | 0 | ChatGPT: five priorities for research | https://doi.org/10.1038/d41586-023-00288-7 |
| 13 | Nature Machine Intelligence | 2024 | 2559 | 7 | 141 | Augmenting large language models with chemistry tools | https://doi.org/10.1038/s42256-024-00832-8 |
| 14 | Nature | 2023 | 2554 | 9 | 224 | Mathematical discoveries from program search with large language models | https://doi.org/10.1038/s41586-023-06924-6 |
| 15 | Nature | 2023 | 2301 | 8 | 234 | Logical quantum processor based on reconfigurable atom arrays | https://doi.org/10.1038/s41586-023-06927-3 |
| 16 | Nature Machine Intelligence | 2023 | 2067 | 7 | 224 | Parameter-efficient fine-tuning of large-scale pre-trained language models | https://doi.org/10.1038/s42256-023-00626-4 |
| 17 | Nature | 2023 | 1851 | 7 | 0 | Transfer learning enables predictions in network biology | https://doi.org/10.1038/s41586-023-06139-9 |
| 18 | Nature | 2023 | 1764 | 10 | 162 | An autonomous laboratory for the accelerated synthesis of inorganic materials | https://doi.org/10.1038/s41586-023-06734-w |
| 19 | Nature | 2024 | 1659 | 10 | 221 | A whole-slide foundation model for digital pathology from real-world data | https://doi.org/10.1038/s41586-024-07441-w |
| 20 | Nature | 2024 | 1555 | 6 | 227 | Probabilistic weather forecasting with machine learning | https://doi.org/10.1038/s41586-024-08252-9 |
| 21 | Science | 2025 | 1538 | 10 | 123 | Simulating 500 million years of evolution with a language model | https://doi.org/10.1126/science.ads0018 |
| 22 | Nature | 2023 | 1531 | 10 | 165 | A foundation model for generalizable disease detection from retinal images | https://doi.org/10.1038/s41586-023-06555-x |
| 23 | Nature | 2026 | 1415 | 5 | 190 | Accelerating scientific discovery with Co-Scientist | https://doi.org/10.1038/s41586-026-10644-y |
| 24 | Nature | 2023 | 1384 | 5 | 160 | A draft human pangenome reference | https://doi.org/10.1038/s41586-023-05896-x |
| 25 | Nature | 2022 | 1381 | 9 | 240 | Comprehensive evidence implies a higher social cost of CO2 | https://doi.org/10.1038/s41586-022-05224-9 |
| 26 | Nature | 2023 | 1335 | 9 | 0 | Papers and patents are becoming less disruptive over time | https://doi.org/10.1038/s41586-022-05543-x |
| 27 | Nature | 2025 | 1319 | 7 | 194 | A generative model for inorganic materials design | https://doi.org/10.1038/s41586-025-08628-5 |
| 28 | Nature Machine Intelligence | 2022 | 1264 | 9 | 0 | Molecular contrastive learning of representations via graph neural networks | https://doi.org/10.1038/s42256-022-00447-x |
| 29 | Nature | 2022 | 1249 | 8 | 229 | A compute-in-memory chip based on resistive random-access memory | https://doi.org/10.1038/s41586-022-04992-8 |
| 30 | Nature Machine Intelligence | 2022 | 1033 | 9 | 250 | Large-scale chemical language representations capture molecular structure and properties | https://doi.org/10.1038/s42256-022-00580-7 |
| 31 | Science | 2024 | 954 | 11 | 124 | Sequence modeling and design from molecular to genome scale with Evo | https://doi.org/10.1126/science.ado9336 |
| 32 | Science | 2024 | 945 | 7 | 12 | Managing extreme AI risks amid rapid progress | https://doi.org/10.1126/science.adn0117 |
| 33 | Science | 2022 | 896 | 14 | 125 | Human-level play in the game of Diplomacy by combining language models with strategic reasoning | https://doi.org/10.1126/science.ade9097 |
| 34 | Nature Machine Intelligence | 2022 | 878 | 16 | 0 | scBERT as a large-scale pretrained deep language model for cell type annotation of single-cell RNA-seq data | https://doi.org/10.1038/s42256-022-00534-z |
| 35 | Nature Machine Intelligence | 2022 | 800 | 7 | 150 | Geometry-enhanced molecular representation learning for property prediction | https://doi.org/10.1038/s42256-021-00438-4 |
| 36 | Nature Machine Intelligence | 2023 | 796 | 13 | 0 | Human–AI collaboration enables more empathic conversations in text-based peer-to-peer mental health support | https://doi.org/10.1038/s42256-022-00593-2 |
| 37 | Science | 2024 | 733 | 8 | 126 | Durably reducing conspiracy beliefs through dialogues with AI | https://doi.org/10.1126/science.adq1814 |
| 38 | Nature Machine Intelligence | 2024 | 732 | 7 | 216 | Leveraging large language models for predictive chemistry | https://doi.org/10.1038/s42256-023-00788-1 |
| 39 | Nature Machine Intelligence | 2023 | 726 | 7 | 0 | Algorithms to estimate Shapley value feature attributions | https://doi.org/10.1038/s42256-023-00657-x |
| 40 | Nature Machine Intelligence | 2025 | 685 | 7 | 0 | Rethinking machine unlearning for large language models | https://doi.org/10.1038/s42256-025-00985-0 |
| 41 | Science | 2026 | 656 | 8 | 122 | Sycophantic AI decreases prosocial intentions and promotes dependence | https://doi.org/10.1126/science.aec8352 |
| 42 | Nature Machine Intelligence | 2023 | 643 | 7 | 159 | Defending ChatGPT against jailbreak attack via self-reminders | https://doi.org/10.1038/s42256-023-00765-8 |
| 43 | Nature Machine Intelligence | 2025 | 622 | 13 | 190 | A psychometric framework for evaluating and shaping personality traits in large language models | https://doi.org/10.1038/s42256-025-01115-6 |
| 44 | Nature Machine Intelligence | 2022 | 582 | 15 | 0 | Large pre-trained language models contain human-like biases of what is right and wrong to do | https://doi.org/10.1038/s42256-022-00458-8 |
| 45 | Nature Machine Intelligence | 2025 | 553 | 14 | 0 | Large language models that replace human participants can harmfully misportray and flatten identity groups | https://doi.org/10.1038/s42256-025-00986-z |
| 46 | Nature Machine Intelligence | 2024 | 524 | 13 | 0 | Factuality challenges in the era of large language models and opportunities for fact-checking | https://doi.org/10.1038/s42256-024-00881-z |
| 47 | Nature Machine Intelligence | 2023 | 517 | 10 | 0 | Multimodal data fusion for cancer biomarker discovery with deep learning | https://doi.org/10.1038/s42256-023-00633-5 |
| 48 | Nature Machine Intelligence | 2025 | 502 | 8 | 197 | Investigating machine moral judgement through the Delphi experiment | https://doi.org/10.1038/s42256-024-00969-6 |
| 49 | Nature Machine Intelligence | 2025 | 490 | 11 | 197 | What large language models know and what people think they know | https://doi.org/10.1038/s42256-024-00976-7 |
| 50 | Nature Machine Intelligence | 2023 | 469 | 11 | 0 | Interpretable bilinear attention network with domain adaptation improves drug–target prediction | https://doi.org/10.1038/s42256-022-00605-1 |
| 51 | Nature Machine Intelligence | 2023 | 466 | 7 | 251 | Decoding speech perception from non-invasive brain recordings | https://doi.org/10.1038/s42256-023-00714-5 |
| 52 | Science | 2023 | 466 | 12 | 128 | Experimentally realized in situ backpropagation for deep learning in photonic neural networks | https://doi.org/10.1126/science.ade8450 |
| 53 | Nature Machine Intelligence | 2022 | 418 | 4 | 251 | Closed-form continuous-time neural networks | https://doi.org/10.1038/s42256-022-00556-7 |
| 54 | Nature Machine Intelligence | 2023 | 412 | 10 | 0 | Multi-modal molecule structure–text model for text-based retrieval and editing | https://doi.org/10.1038/s42256-023-00759-6 |
| 55 | Science | 2026 | 403 | 8 | 123 | Autonomous biomedical research with an artificial intelligence agent | https://doi.org/10.1126/science.adz4351 |
| 56 | Science | 2024 | 401 | 9 | 131 | Automated self-optimization, intensification, and scale-up of photocatalysis in flow | https://doi.org/10.1126/science.adj1817 |
| 57 | Nature Machine Intelligence | 2022 | 398 | 6 | 0 | Biological underpinnings for lifelong learning machines | https://doi.org/10.1038/s42256-022-00452-0 |
| 58 | Nature Machine Intelligence | 2022 | 377 | 7 | 0 | Combinatorial optimization with physics-inspired graph neural networks | https://doi.org/10.1038/s42256-022-00468-6 |
| 59 | Nature Machine Intelligence | 2022 | 372 | 15 | 172 | Accurate prediction of molecular properties and drug targets using a self-supervised image representation learning framework | https://doi.org/10.1038/s42256-022-00557-6 |
| 60 | Nature Machine Intelligence | 2025 | 347 | 6 | 207 | Evolutionary optimization of model merging recipes | https://doi.org/10.1038/s42256-024-00975-8 |
| 61 | Nature Machine Intelligence | 2024 | 346 | 15 | 0 | The benefits, risks and bounds of personalizing the alignment of large language models to individuals | https://doi.org/10.1038/s42256-024-00820-y |
| 62 | Nature Machine Intelligence | 2024 | 343 | 10 | 204 | A large-scale audit of dataset licensing and attribution in AI | https://doi.org/10.1038/s42256-024-00878-8 |
| 63 | Nature Machine Intelligence | 2024 | 340 | 7 | 0 | LLM-based agentic systems in medicine and healthcare | https://doi.org/10.1038/s42256-024-00944-1 |
| 64 | Nature Machine Intelligence | 2024 | 333 | 6 | 191 | Foundation model for cancer imaging biomarkers | https://doi.org/10.1038/s42256-024-00807-9 |
| 65 | Science | 2024 | 329 | 12 | 127 | Rapid in silico directed evolution by a protein language model with EVOLVEpro | https://doi.org/10.1126/science.adr6006 |
| 66 | Nature Machine Intelligence | 2025 | 313 | 13 | 154 | Embodied large language models enable robots to complete complex tasks in unpredictable environments | https://doi.org/10.1038/s42256-025-01005-x |
| 67 | Science | 2023 | 266 | 10 | 132 | Open science discovery of potent noncovalent SARS-CoV-2 main protease inhibitors | https://doi.org/10.1126/science.abo7201 |
| 68 | Science | 2026 | 253 | 13 | 131 | Performance of a large language model on the reasoning tasks of a physician | https://doi.org/10.1126/science.adz4433 |
| 69 | Science | 2023 | 240 | 7 | 10 | Rethink reporting of evaluation results in AI | https://doi.org/10.1126/science.adf6369 |
| 70 | Science | 2024 | 239 | 8 | 117 | Delocalized, asynchronous, closed-loop discovery of organic laser emitters | https://doi.org/10.1126/science.adk9227 |
| 71 | Science | 2023 | 223 | 7 | 129 | Backpropagation-free training of deep physical neural networks | https://doi.org/10.1126/science.adi8474 |
| 72 | Science | 2025 | 219 | 9 | 14 | Scientific production in the era of large language models | https://doi.org/10.1126/science.adw3000 |
| 73 | Science | 2023 | 218 | 10 | 120 | The landscape of tolerated genetic variation in humans and primates | https://doi.org/10.1126/science.abn8197 |
| 74 | Nature Machine Intelligence | 2025 | 77 | 10 | 293 | A multimodal conversational agent for DNA, RNA and protein tasks | https://doi.org/10.1038/s42256-025-01047-1 |
| 75 | Nature Machine Intelligence | 2026 | 62 | 10 | 0 | Benchmarking large language models on safety risks in scientific laboratories | https://doi.org/10.1038/s42256-025-01152-1 |
| 76 | Nature Machine Intelligence | 2026 | 50 | 6 | 175 | An agentic artificially intelligent X-ray scientist | https://doi.org/10.1038/s42256-026-01261-5 |
| 77 | Nature Machine Intelligence | 2026 | 46 | 9 | 224 | A generative artificial intelligence approach for peptide antibiotic optimization | https://doi.org/10.1038/s42256-026-01237-5 |
| 78 | Nature Machine Intelligence | 2026 | 23 | 7 | 0 | Towards the explainability of protein language models | https://doi.org/10.1038/s42256-026-01232-w |
| 79 | Nature | 2026 | 17 | 6 | 0 | A universal log for medical AI | https://doi.org/10.1038/s41586-026-11510-7 |
| 80 | Nature Machine Intelligence | 2026 | 12 | 2 | 0 | Agentic inequality | https://doi.org/10.1038/s42256-026-01318-5 |
| 81 | Nature | 2026 | 9 | 10 | 202 | Explainable deep learning improves human mental models of self-driving cars | https://doi.org/10.1038/s41586-026-10950-5 |
| 82 | Nature Machine Intelligence | 2026 | 2 | 9 | 0 | Enabling lab autonomy with reward functions and executable workflows | https://doi.org/10.1038/s42256-026-01339-0 |
