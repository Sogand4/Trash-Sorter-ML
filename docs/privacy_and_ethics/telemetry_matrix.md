# Telemetry Matrix

This document specifies the telemetry collected by the Trash Sorter ML Web App, its purpose, how it is aggregated, and its privacy trade-offs. It includes both the system telemetry overview and a telemetry decision matrix to justify what we keep and why.

---

# 1. Telemetry Overview (Clause-Aligned)

| Metric | Source | Related clause | Aggregation | Alert condition | Purpose |
|-------|--------|----------------|-------------|-----------------|---------|
| Count of S3 objects older than 24 hours | S3 list-objects (script or Lambda) | Clause 1 – deletion within 24h | Daily count | > 0 objects | Detects lifecycle failures or over-retention. |
| Percentage of low-confidence requests | Lambda/API logs | Clause 3 – low-confidence handling | Daily percentage | Sudden spike/drop | Detects model drift or incorrect threshold behavior. |
| Inference latency (p50, p95) | CloudWatch | Performance SLO | 5-min windows | p95 > 500ms | Ensures responsiveness. |
| Lambda error rate (5xx) | CloudWatch | Reliability | 5-min windows | > 1% | Detects inference or package regressions. |
| Data residency compliance status | Script checking AWS regions | Clause 2 – region guarantee | Boolean | Any mismatch | Ensures region-only processing. |
| Weekly offline accuracy per class | Offline notebook | Model bias | Weekly | Any class < target | Detects bias or degradation. |
| UI flagged behavior correctness | Frontend test/manual | Clause 4 – conservative fallback | Per release | Fallback missing | Prevents misleading recommendations. |

---

# 2. Telemetry Decision Matrix (Value vs Privacy vs Effort)

This matrix justifies each metric using the required 1–5 scoring system.

**Scores:**  
- **Value (1–5):** Importance to safety, correctness, user trust, or reliability  
- **Invasive (1–5):** Privacy impact (1 = minimal, 5 = highly sensitive)  
- **Effort (1–5):** Engineering cost to collect and maintain  
- **Keep?:** Whether the metric is retained under privacy ethics

---

## Decision Matrix

| Metric | Purpose | Value (1–5) | Invasive (1–5) | Effort (1–5) | Retention | Access | Keep? |
|--------|---------|-------------|----------------|--------------|-----------|--------|--------|
| Count of S3 objects older than 24h | Validate deletion promise | 5 | 1 | 2 | 24h only | Admin only | **Yes** |
| Percentage of low-confidence classifications | Monitor model drift | 4 | 1 | 2 | Aggregated daily | Admin only | **Yes** |
| Inference latency (p50/p95) | Ensure responsiveness | 4 | 1 | 1 | CloudWatch default | Admin only | **Yes** |
| Lambda error rate | Detect regressions | 4 | 1 | 1 | CloudWatch default | Admin only | **Yes** |
| Data residency compliance result | Ensure region-only processing | 5 | 1 | 2 | Monthly summary | Admin only | **Yes** |
| Class-by-class offline accuracy | Detect bias or degradation | 5 | 1 | 3 | Stored in reports | Admin only | **Yes** |
| UI flagged behavior check | Prevent misleading recommendations | 4 | 1 | 1 | Per release | Developer only | **Yes** |
| Raw image logs | Would allow deep debugging | 2 | **5** (highly invasive) | 3 | N/A (prohibited) | None | **No** |
| Per-user behavioral tracking | Funnel analytics | 1 | **4** | 3 | N/A | None | **No** |

---

# 3. Telemetry Discipline

The system follows strict telemetry discipline aligned with privacy and residency constraints:

1. **Minimal Collection**  
   - No raw images in logs.  
   - No user identifiers collected.  
   - Aggregated metrics only.

2. **Region-Limited Measurements**  
   - All telemetry originates from the same AWS region as the deployment.  
   - Residency checks ensure no cross-region storage.

3. **Ethics-Aligned Retention**  
   - Metrics about image retention (S3 age counts) do not store any image content.  
   - CloudWatch metrics follow default short retention.

4. **Bias/Model Monitoring Without User Data**  
   - Model performance is checked offline using a curated test set, not user uploads.

---

# 4. Connection to Red-Bar Tests

| Red-Bar Test | Related Metric | Clause |
|--------------|----------------|--------|
| `test_s3_deletion()` | Count of S3 objects older than 24h | Clause 1 |
| `test_data_residency()` | Residency compliance | Clause 2 |
| `test_confidence_filter()` | Percent low-confidence | Clause 3 |
| `test_ui_flagged_behavior()` | UI flagged behavior check | Clause 4 |
| `test_no_external_sinks()` | Invasive=5 metrics (should be absent) | Ethics guardrail |

Red-bar tests ensure guardrails are not silently broken.  
Telemetry ensures guardrails continue to work over time.