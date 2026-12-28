# CyberAI — Phase 4.1 Unified Risk Framework Proposal

*(Read-only proposal — production weights in `models.yaml` remain unchanged.)*

Keep **7 distinct dimensions** instead of collapsing everything into one probability average:
1. **Detection severity** (module-level normalized threat score, `[0..1] | null`)
2. **Model confidence** (reliability of single-model output, distinct from probability)
3. **Cross-model agreement** (`ConfidenceAgent`, `None` when `< 2` valid signals)
4. **Evidence coverage / analysis availability** (`available_signals` / `unavailable_signals`)
5. **Correlation strength** (multi-stage entity-linked corroboration)
6. **Asset criticality** (existing `criticality` multiplier in `RiskEngine`)
7. **Exposure** (internet-facing vs. internal host metadata)

Rules preserved from Phase 3.5: never double-count URL/email sub-scores, never coerce `None` to `0.0`, and never show `INSUFFICIENT_EVIDENCE` as green/low risk.
