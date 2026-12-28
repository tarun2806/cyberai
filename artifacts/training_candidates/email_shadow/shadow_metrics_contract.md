# Shadow Metrics Contract

`EmailShadowScoringService.get_tenant_metrics(tenant_id)` exposes tenant-isolated metrics:

| Field | Description |
|---|---|
| `total_observations` | Total shadow scoring attempts for tenant |
| `successful_inferences` | Count with `status == "ok"` |
| `failed_inferences` | Count with `status in {"error", "unavailable", "timeout", "invalid_input"}` |
| `prediction_agreement_count` / `comparable_count` / `prediction_agreement_rate` | Agreement between production label and candidate label |
| `score_delta_mean` | Mean `(candidate_probability - production_score)` |
| `latency_ms_p50` / `latency_ms_p95` | Candidate inference latency percentiles (ms) |
| `model_version_distribution` | Count per candidate `model_version` |
| `verified_human_reviews` | Count of observations with explicit human-verified label (`0`/`1`) |
| `verified_outcomes` | `{tp, tn, fp, fn}` computed **strictly** from human-verified labels (`None` if zero reviews) |

## Integrity Rule
Real-world `precision`, `recall`, and `accuracy` are **intentionally omitted** until verified human labels exist. Historical benchmark metrics (`email_phase/`) remain strictly separate from live shadow traffic metrics.
