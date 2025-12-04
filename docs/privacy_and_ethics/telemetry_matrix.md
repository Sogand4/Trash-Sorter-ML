# Telemetry Matrix

# 1. Telemetry Overview (Clause-Aligned)

| Metric | Source | Related guardrail | Aggregation | Alert condition | Purpose |
|-------|--------|-------------------|-------------|-----------------|---------|
| Count of S3 objects older than 30 days | S3 list-objects (script or Lambda) | Image retention ≤ 30 days | Daily count | > 0 objects | Detects lifecycle failures or over-retention. |
| Percentage of low-confidence requests | Lambda/API logs | Low-confidence flagging and handling | Daily percentage | Sudden spike/drop | Detects model drift or incorrect threshold behavior. |
| Inference latency (p50, p95) | CloudWatch | Performance SLO (latency) | 5-min windows | p95 > 500ms | Ensures responsiveness. |
| Lambda internal error rate (HTTP 5xx returned by the function) | CloudWatch | Reliability SLO (error rate) | 5-min windows | > 1% | Detects inference or package regressions. |
| Data residency compliance status | Script checking AWS regions | Single-region residency guarantee | Boolean | Any mismatch | Ensures region-only processing. |
| Weekly offline accuracy per class | Offline notebook | Model bias / accuracy guardrail | Weekly | Any class < target | Detects bias or degradation. |
| UI flagged behavior correctness | Frontend test/manual | Conservative fallback in UI for low-confidence | Per release | Fallback missing | Prevents misleading recommendations. |
| Export k-anonymity compliance (k ≥ 20) | Export job logs or validation script | Monetization guardrail – aggregate insights only | Per export batch | Any batch with k < 20 or identifiers present | Ensures paid reports remain aggregate-only and privacy-safe. |

# 2. Telemetry Decision Matrix (Value vs Privacy vs Effort)

**Scores:**  
- **Value (1–5):** Importance to safety, correctness, user trust, or reliability  
- **Invasive (1–5):** Privacy impact (1 = minimal, 5 = highly sensitive)  
- **Effort (1–5):** Engineering cost to collect and maintain  
- **Keep?:** Whether the metric is retained under privacy ethics

## Decision Matrix

| Metric | Purpose | Value (1–5) | Invasive (1–5) | Effort (1–5) | Retention | Access | Keep? |
|--------|---------|-------------|----------------|--------------|-----------|--------|--------|
| Count of S3 objects older than 30 days | Validate deletion promise | 5 | 1 | 2 | 30 days only | Admin only | **Yes** |
| Inference latency (p50/p95) | Ensure responsiveness | 4 | 1 | 1 | CloudWatch default | Admin only | **Yes** |
| Lambda error rate | Detect regressions | 4 | 1 | 1 | CloudWatch default | Admin only | **Yes** |
| Data residency compliance result | Ensure region-only processing | 5 | 1 | 2 | Monthly summary | Admin only | **Yes** |
| Class-by-class offline accuracy | Detect bias or degradation | 5 | 1 | 3 | Stored in reports | Admin only | **Yes** |
| UI flagged behavior check | Prevent misleading recommendations | 4 | 1 | 1 | Per release | Developer only | **Yes** |
| Export k-anonymity compliance | Ensure monetization exports stay aggregate-only and anonymous | 4 | 1 | 2 | Per export batch; summary 90 days | Admin only | **Yes** |
| Raw image logs | Would allow deep debugging | 2 | 5 | 3 | N/A | None | **No** (highly invasive) |
| Per-user behavioral tracking | Funnel analytics | 1 | 4 | 3 | N/A | None | **No** (highly invasive) |

# 3. Telemetry Discipline

The system follows strict telemetry discipline aligned with privacy and residency constraints:

1. **Minimal Collection**  
   - No raw images in logs.  
   - No user identifiers collected.  
   - Aggregated metrics only for monetization exports.

2. **Region-Limited Measurements**  
   - All telemetry originates from the same AWS region as the deployment.  
   - Residency checks ensure no cross-region storage.

3. **Ethics-Aligned Retention**  
   - Metrics about image retention (S3 age counts) do not store any image content.  
   - CloudWatch metrics follow default short retention.  
   - Export compliance metrics are kept at batch level only, with no per-user identifiers.

4. **Bias/Model Monitoring Without User Data**  
   - Model performance is checked offline using a curated test set, not user uploads.

# 4. Connection to Red-Bar Tests

| Red-Bar Test | Related Metric | Related guardrail |
|--------------|----------------|-------------------|
| `test_s3_deletion_within_30_days()` | Count of S3 objects older than 30 days | Image retention ≤ 30 days |
| `test_data_residency_single_region()` | Data residency compliance status | Single-region residency guarantee |
| `test_low_confidence_flagging_persisted()` | Percentage of low-confidence requests | Low-confidence flagging and handling |
| `test_ui_flagged_behavior_contract()` | UI flagged behavior correctness | Conservative fallback in UI for low-confidence |
| `test_no_external_sinks_for_images()` | (absence of invasive telemetry) | Ethics guardrail – no external sinks for images |
| `test_export_k_anonymity_threshold()` | Export k-anonymity compliance | Monetization guardrail – aggregate insights only |