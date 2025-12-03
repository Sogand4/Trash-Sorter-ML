# Disaster Recovery & Operations Runbook  
Trash Sorter ML Web App

All images uploaded to the system are stored for 30 days.  
Low-confidence images are additionally flagged via metadata.

This runbook outlines response steps for common failures.

---

# 1. Components

- API Gateway  
- Lambda classifier  
- S3 image bucket (30-day TTL for all objects)  
- IAM roles  
- Frontend application  

---

# 2. Scenario A — Classification Endpoint Down

**Symptoms**  
- Repeated 5xx or timeouts  
- Lambda errors spike  

**Steps**  
1. Confirm with curl → `POST /classify`  
2. Check CloudWatch logs for exceptions  
3. Roll back Lambda to previous version  
4. Confirm S3 permissions intact  
5. Log incident in `ops/log.md`

---

# 3. Scenario B — S3 Upload Failures

**Symptoms**  
- AccessDenied errors  
- Missing image objects in S3  
- Low-confidence flag not written  

**Steps**  
1. Check IAM role for PutObject/DeleteObject  
2. Confirm bucket name & region  
3. Restore policy from IaC definition  
4. Upload a test image to confirm fix  
5. Note resolution in ops log  

---

# 4. Scenario C — 30-Day Retention Check Fails

**Symptoms**  
- Retention test finds objects > 30 days old (any prefix)

**Steps**  
1. Manually delete old objects  
2. Confirm lifecycle rule exists & matches 30 days  
3. If scheduled cleanup Lambda exists, confirm last run success  
4. Re-run retention test  
5. Document root cause  

---

# 5. Scenario D — Low-Confidence Spike (Model Issue)

**Symptoms**  
- Low-confidence rate suddenly very high (> 40 percent)  
- Misclassifications reported by users  

**Steps**  
1. Inspect sample logs  
2. Roll back the model file / Lambda version  
3. Test with known validation set  
4. Record incident in changes log  

---

# 6. Scenario E — Region Instability

**Symptoms**  
- Widespread AWS service issues  

**Steps**  
1. Acknowledge single-region limitation  
2. Pause deploys  
3. Document downtime window  
4. (Future) plan for multi-region replication  

---

# 7. Routine Operations Checklist

Before deployment:

1. Deploy to test alias  
2. Run:  
   - quick health check  
   - light load test (L1)  
   - retention test (≤ 30 days across all images)  
3. Deploy to prod alias  
4. Add entry to `ops/log.md`

---

# 8. Clause → Control → Test Mapping

| Clause | Control | Test |
|--------|----------|------|
| All images retained ≤ 30 days | S3 lifecycle rule | `test_retention_30_days` |
| System must degrade safely | Chaos tests | C1–C3 |
| Retries must not duplicate images | Idempotency (request_id) | `test_retry_one_object` |

