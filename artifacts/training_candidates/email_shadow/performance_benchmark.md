# Performance Benchmark — Email Shadow Scoring (Corrected, Zero Ambiguity)

Script: `backend/scripts/benchmark_email_shadow.py` (`warmup_count = 10`, `sample_count = 100`, `max_workers = 2`, `max_inflight = 8`).

> **Correction note:** The earlier `score_bounded_wait_p50 = 0.020 ms` figure occurred because a preceding 100-request burst saturated all 8 permits, so `score()` measured **`QUEUE_FULL` rejection**, not completed inference. Below are clean, non-interfering measurements.

| Measurement | Samples | p50 | p95 | Max | Outcome |
|---|---:|---:|---:|---:|---|
| Cold model load (SHA-256 + `joblib.load`) | 1 | `3,492.78 ms` | — | `3,492.78 ms` | `ok` |
| Warm TF-IDF transform (direct) | 100 | `0.4244 ms` | `0.7620 ms` | `1.1813 ms` | `ok` |
| Warm `LogisticRegression.predict_proba` (direct) | 100 | `0.1459 ms` | `0.2273 ms` | `0.5738 ms` | `ok` |
| Warm total direct inference | 100 | `0.5722 ms` | `0.9542 ms` | `1.7551 ms` | `ok` |
| End-to-end `score()` caller wait (`status == "ok"`) | 100 | **`0.7687 ms`** | **`1.7126 ms`** | `2.3431 ms` | `100 ok / 0 fail / 0 drop` |
| End-to-end worker-reported inference | 100 | **`0.6330 ms`** | **`1.3790 ms`** | — | `100 ok` |
| Disabled `submit_shadow()` | 100 | `0.0019 ms` | `0.0021 ms` | `0.0096 ms` | `100 disabled` |
| Burst non-blocking `submit_shadow()` | 100 | `0.0125 ms` | `0.0288 ms` | `1.8339 ms` | `11 queued / 89 queue_full / 0 fail` |

## Recovery After Timeout
`first_call_status = "timeout"` → `during_hang_submit_status = "queue_full"` → **`post_release_status = "ok"`**.
