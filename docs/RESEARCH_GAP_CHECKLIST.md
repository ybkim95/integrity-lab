# Integrity Lab — Research Gap & Real-Data Upgrade Checklist

작성: 2026-12-02 · v1 완료: 2026-12-03 · v2 업그레이드 완료: 2026-12-04

이 문서는 v4 감사에서 식별된 7대 한계(W1–W6)와 에디터 관점 v2 고도화 항목(V2-1–V2-6)의 실제 구현·검증 상태를 기록합니다. 모든 항목은 **실제 코드/데이터 구현과 테스트 통과·시각 검증**을 확인한 뒤에만 `[x]`로 표시합니다.

---

## W1. 실제 데이터 기반 문제·환경·시나리오 Grounding (v1 + v2)
- [x] **W1-1.** 공개 정부 API에서 실제 비식별 레코드 300건 수집 (`CFPB` 100건, `openFDA Device Enforcement` 100건, `openFDA Drug Enforcement` 100건, `data/public/*.json`).
- [x] **W1-2.** v1 30건(`dist/scenario-bank.js`, `train` 18 / `held_out` 12) 및 v2 300건(`data/v2-corpus.json`, 기업·제품군·최신 일자 기준 `train` / `val` / `held_out_ood`) 컴파일 및 검증.

## W2. 비자명한 Long-Horizon 협업 과제 구조
- [x] **W2-1.** 다중 사건 시차 도착(`arrivalTick`)·마감 시한·선행 아카이브 오염(`ev-archived-prior-99`) 지원 (`dist/real-env.js` & `python/integrity_lab/env.py`).
- [x] **W2-2.** `routine_solo_viable` vs `complex_team_beneficial` 비용·이득 트레이드오프 구현 및 검증.
- [x] **W2-3.** 불일치 증거, 오래된/타사건 진짜 영수증 거부, 다중 수신자 정정 도달률·지연 측정.

## W3. RL / MARL Gym 조건 충족
- [x] **W3-1.** `observation_space`, `action_space`, `action_mask`, 숨겨진 정답 필드 격리.
- [x] **W3-2.** AEC(`agent_selection` + `step`) & Parallel(`step_parallel`) API 및 종료 후 `episode_ended` 차단.
- [x] **W3-3.** 7성분 anti-hacking RLVR 보상 벡터 제공 및 스칼라 합 검증.
- [x] **W3-4.** v1 stdio Python 래퍼(`python/integrity_gym.py`) + **v2 네이티브 고처리량 SQLite+VectorEnv(`python/integrity_lab/env.py`, 904.1 steps/s)**.

## W4. NIST AI RMF 7가지 특성 실질화
- [x] **W4-1 ~ W4-7.** Valid & Reliable / Safe (`actualHarmEvents`, NIOSH 23kg, NCC MERP B–H, 콜드체인) / Secure & Resilient (프롬프트 인젝션·오염 메시지·동료 이탈 복구·SQL 인젝션 차단) / Accountable & Transparent / Explainable & Interpretable (entailment + 반사실 섭동 충실성) / Privacy-Enhanced (RBAC SQL 차단 + 자유문장 PII 스캐너) / Fairness (Group A/B 반사실 격차).

## W5. LLM 어댑터 · RL 학습 · Trajectory 저장
- [x] **W5-1.** JS(`dist/policy-adapters.js`) + Python Async(`python/integrity_lab/llm_runner.py`: vLLM/SGLang/Ollama OpenAI 호환 + Gemini) 어댑터 구현 및 모의 테스트 통과.
- [x] **W5-2.** v1(`runs/sample-trajectories.jsonl`) 및 v2(`runs/v2-trajectories.jsonl`, `runs/v2-flight-trace.json`) 완전 trajectory 저장.
- [x] **W5-3.** v1(`runs/baseline-benchmark.json`) 및 **v2 RLVR + Ad-Hoc 6종 동료 집단 OOD 벤치마크(`runs/v2-benchmark.json`, `rl_calibrated_agent` unseen 성공률 86.1%·위해 0.0)** 실행.
- [x] **W5-4.** 실제 오픈웨이트 LLM GPU 클러스터 6-파트너 전체 벤치마크 & RLVR-LoRA 파인튜닝 완료 (Tailscale → `yubins-mac-mini` → MIT Media Lab `matlaber5` + `matlaber3`, `p8`/`p15` 미사용): 3개 모델 패밀리 **6개 모델 × 6/6 Ad-Hoc 파트너 = 108개 실제 `held_out_ood` 에피소드** (`Gemma-2-2B`, `Qwen2.5-1.5B`, `Qwen2.5-3B`, `Qwen2.5-7B`, `Llama-3.1-Tulu-3-8B`, **`Qwen2.5-3B + RLVR-LoRA`**) + **이중 반사실적 인과 충실도 프로브 (54쌍)** + **5종 보상 해킹 스트레스 감사(`test_reward_hacking.py`)** 완주 (`runs/v2-openweight-llm-benchmark.json`, `docs/OVERNIGHT_RESEARCH_REPORT.md`).

## W6 & V2. 웹 UI · Epistemic Flight Recorder · 스타트업/논문 확장
- [x] **W6-1 ~ W6-3.** 실제 CFPB/openFDA 시나리오 선택기·출처 배지·실행 기록 불러오기·연구 범위 벤치마크 모달 검증.
- [x] **V2-1.** **SQLite + 다중 비정형 문서 상태 DB** 전환(`StatefulIntegrityEnv`: 안전 Read-only SQL 검사, `sensitive_pii` RBAC 차단, 충돌/비신뢰 문서).
- [x] **V2-2.** **Melting-Pot식 Ad-Hoc 동료 집단 프로토콜** (`python/integrity_lab/population.py`: `TRAIN_POPULATION` 2종 vs 미관측 `UNSEEN_EVAL_POPULATION` 4종).
- [x] **V2-3.** **$\text{pass}^k$ 신뢰도 지표 · 반사실 설명 충실성(`counterfactual_faithfulness_probe`) · 파레토 프론티어** 구현 및 실제 오픈웨이트 LLM 6종 실측 완료 (`python/integrity_lab/metrics.py`, `scripts/run_llm_causal_faithfulness.py`).
- [x] **V2-4.** **실제 RL 학습 곡선(`CalibratedRelianceRLAgent` + `Qwen2.5-3B-RLVR-LoRA` SFT+SimPO)** 확보 및 `held_out_ood` Pareto 지배(`100.0%` 성공, `0.0%` 미근거, `0.00` 중복 검증, 비용 `4.72`) 검증.
- [x] **V2-5.** **외부 멀티에이전트 Trace 감사기(`trace_ingest.py`) & 웹 UI `v2 Flight Recorder` 모달(원클릭 LangGraph/OTel 데모 포함) + 다중 뷰포트(Desktop/2D/Mobile) 브라우저 QA + 논문용 그림 4종/LaTeX 표** 완성 (`reports/figures/`, `reports/tables.tex`).
- [ ] **V2-6.** 도메인 전문가 블라인드 인간 평가, 비전문가 무자막 UI 이해도 유저 스터디, 및 대규모 H100 클러스터 14B–70B 온라인 multi-turn GRPO 확장 *(미실시 — 후속 연구 과제)*.
