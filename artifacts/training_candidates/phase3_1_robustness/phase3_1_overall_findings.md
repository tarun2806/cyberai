# CyberAI — Phase 3.1 Overall Findings & Status

- **Final Status:** **`PHASE 3.1 COMPLETE — GENERALIZATION IMPROVED`**
- **Production Safety:** **Zero production models, scalers, APIs, frontend, or Phase 3 artifacts modified.**

| Module | What Was Tested | Change vs. Phase 3 | External Generalization | Promotion Recommendation |
|---|---|---|---|---|
| **Phishing URL** | `is_https` & scheme shortcut ablations | Dropping `is_https` removed `100%`-legit shortcut | **`+0.0773 AUC`** on `urlset13` (`0.7015 → 0.7788`); `core8` best (`0.7914`) | `core8` LightGBM ready for **separate shadow/promotion review** |
| **Network CICIDS** | KS shift, TCP window ablation, multi-year train, IF diagnostic | Dropped `Init Fwd/Bwd Win Bytes` (`+0.0816` x-year AUC); multi-year `2017+2018` | **`AUC = 0.9736`, `F1@val1% = 0.8922`** (held-out 2018 test) | **Research-only** until `77`-feat live telemetry contract is aligned |
| **Malware PE** | Val-only thresholds, FP metadata profile, calibration | Val `FPR≤0.5%` threshold (`0.7678`) cut 2018 FPR `0.1795 → 0.1002` | **`F1 = 0.8987`** (+0.0175 vs. Phase 3) | **Research-only** (2017-trained); keep 2018-trained prod model |

## Key Files
- [phishing_ablation_report.md](file:///Users/pc/Documents/My%20Projects/CyberAi/artifacts/training_candidates/phase3_1_robustness/phishing/phishing_ablation_report.md)
- [network_generalization_report.md](file:///Users/pc/Documents/My%20Projects/CyberAi/artifacts/training_candidates/phase3_1_robustness/network/network_generalization_report.md)
- [malware_threshold_report.md](file:///Users/pc/Documents/My%20Projects/CyberAi/artifacts/training_candidates/phase3_1_robustness/malware/malware_threshold_report.md)
- [phase3_1_experiment_manifest.json](file:///Users/pc/Documents/My%20Projects/CyberAi/artifacts/training_candidates/phase3_1_robustness/phase3_1_experiment_manifest.json)
