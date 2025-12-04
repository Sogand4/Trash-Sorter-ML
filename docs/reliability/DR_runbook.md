# Disaster Recovery & Operations Runbook

For requests where `no_store` is `false` (or omitted), images uploaded to the
system are stored in S3 for 30 days under a lifecycle rule.  
Low-confidence predictions are flagged using metadata in DynamoDB.

Requests with `no_store = true` do not create S3 objects, but their prediction
metadata is still recorded.

# 1. Components

- API Gateway  
- Lambda classifier  
- S3 image bucket (30-day TTL for all objects)  
- DynamoDB prediction log  
- IAM roles  
- Frontend application

# 2. Global DR Rule — Safe Degradation Mode

If any core dependency (API Gateway, Lambda, S3, DynamoDB) is partially
unavailable:

1. Temporarily disable `/classify` by returning stable JSON:  
   `{ "error": "Service temporarily unavailable" }`
2. Do not attempt partial writes to S3 or DynamoDB.
3. UI must show consistent fallback messaging.
4. Re-enable the endpoint only when all dependencies are healthy.

This prevents misleading or inconsistent behavior during partial outages.

# 3. Global DR Rule — Post-Restore Retention Verification

After restoring a bucket or recovering from a region issue:

1. Re-apply the S3 lifecycle rule (`Expiration = 30 days`).
2. Confirm no objects older than 30 days exist.
3. Verify bucket policy matches pre-disaster configuration.

This preserves the system’s 30-day privacy promise after recovery.

# 4. Global DR Rule — Post-Restore Idempotency

After restore or bucket recreation:

1. Verify object keys remain `<request_id>.jpg`.
2. Confirm retries map to the same object.
3. Ensure DynamoDB `request_id` entries still match stored images.

This preserves idempotent behavior after DR.


# 5. Scenario A — Classification Endpoint Down

**Symptoms**  
- Repeated 5xx or timeouts  
- Lambda errors spike  

**Steps**  
1. Test with curl → `POST /classify`  
2. Check CloudWatch logs for exceptions  
3. Roll back Lambda to previous version  
4. Confirm S3 permissions intact  
5. Log incident in `ops/log.md`

# 6. Scenario B — S3 Upload Failures

**Symptoms**  
- AccessDenied errors  
- Missing image objects  
- Low-confidence flag not written  

**Steps**  
1. Check IAM Put/Delete permissions  
2. Confirm correct bucket name and region  
3. Restore IAM policy from IaC  
4. Upload a test image  
5. Document resolution in ops log  

# 7. Scenario C — Retention Check Fails

**Symptoms**  
- Objects older than 30 days found in any prefix  

**Steps**  
1. Manually delete old objects  
2. Confirm lifecycle rule exists  
3. Confirm any cleanup Lambda succeeded  
4. Re-run retention test  
5. Document root cause  

# 8. Scenario D — Low-Confidence Spike

**Symptoms**  
- Low-confidence > 40%  
- Misclassification complaints  

**Steps**  
1. Inspect logs  
2. Roll back model / Lambda version  
3. Validate with known dataset  
4. Document findings  

# 9. Scenario E — Region Instability

**Symptoms**  
- AWS regional outage  

**Steps**  
1. Acknowledge single-region limitation  
2. Pause deployments  
3. Document downtime window  
4. (Future) plan multi-region resilience 

# 10. Routine Operations Checklist

Before deployment:

1. Deploy to test alias  
2. Run:  
   - health check  
   - light load test (L1)  
   - retention test (≤ 30 days)  
3. Deploy to prod alias  
4. Update `ops/log.md`

# 11. Clause → Control → Test Mapping

| Clause (Promise)                                              | Control                                             | Test                                     |
|---------------------------------------------------------------|-----------------------------------------------------|------------------------------------------|
| All images retained ≤ 30 days                                 | S3 lifecycle rule on image bucket                   | `test_s3_deletion_within_30_days`        |
| DR plan must preserve the ≤ 30-day retention promise          | DR docs require re-applying lifecycle rule on restore | `test_dr_retention_30_days_referenced`   |
| System must degrade safely during partial outages             | Safe-degradation mode documented in DR runbook      | `test_dr_degrade_safely_documented`      |
| Idempotency must still hold after failover / restore          | DR procedures validate `request_id → object` mapping | `test_dr_retry_idempotency_preserved`    |
