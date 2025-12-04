# Operability Runbook

This runbook guides operators during **normal operations and mild abnormalities**.  
It covers day-to-day checks, early-warning triage, and safe adjustments while the system is still healthy enough to serve traffic.

# 1. When to Use This Runbook

Use this runbook for routine operations **and** for small deviations that have not yet become incidents:

- Monthly costs trending higher than normal  
- S3 bucket size growing faster than expected  
- Low-confidence rate drifting upward  
- Traffic volume increasing beyond usual baseline  
- Lambda concurrency approaching its limit  
- Kill switches being considered (not yet required)  
- Demo suite beginning to show intermittent failures  

# 2. Quick Triage Checklist

Perform these checks in order:

1. **Review CloudWatch Metrics**
   - p95 latency  
   - Error rate  
   - Low-confidence percentage  
   - S3 bucket total size  
   - Lambda concurrency utilization  

2. **Check recent deployments or config changes**
   - Model file updates  
   - Confidence threshold changes  
   - Environment variable modifications  

3. **Inspect structured logs using `id` (SHA-256) correlation**
   - Look for repeated failures from similar inputs  

4. **Evaluate whether a kill switch is appropriate**
   - Storage kill switch  
   - Model-safe-mode  

5. **Optionally run the demo suite**
   - Confirms baseline classification stability  
   - Ensures end-to-end path is functioning correctly  

# 3. Common Situations & Recommended Responses

### 3.1 Traffic Surge

**Symptoms**
- Concurrency close to 10  
- Latency increasing  
- More classification requests than normal  
- S3 write volume spikes  

**Recommended Actions**
1. Enable **storage kill switch** (`DISABLE_IMAGE_STORAGE=true`)  
2. Temporarily enforce a stricter image size limit if necessary  
3. If model becomes unstable → enable **model-safe-mode**  
4. Re-run the demo suite to confirm overall stability  
5. Document event in ops log 

### 3.2 Low-Confidence Spike

**Symptoms**
- Low-confidence > 40% over a 5–10 minute window  
- Demo suite “low_confidence” cases start failing  

**Recommended Actions**
1. Enable **model-safe-mode**  
2. Validate model file integrity (hash, size, timestamp)  
3. Verify threshold configuration  
4. If problem persists → roll back Lambda to last known-good version  
5. Add notes to ops log for follow-up analysis  

### 3.3 Rapid S3 Storage Growth

**Symptoms**
- Faster-than-expected daily storage increase  
- 30-day lifecycle rule not reducing usage  
- Demo suite “too_large_error” tests failing  

**Recommended Actions**
1. Confirm lifecycle rule is active  
2. Inspect distribution of uploaded image sizes  
3. Activate **storage kill switch**  
4. Clean problematic prefixes if needed  
5. Investigate client retry loops or malformed uploads  

### 3.4 High CloudWatch Logs Costs

**Symptoms**
- Unexpected CloudWatch billing increase  
- Log ingestion volume spike  

**Recommended Actions**
1. Reduce logging verbosity  
2. Ensure logs only contain structured, minimal fields  
3. Remove unused log groups if safe  

# 4. Communication Template (In Production)

This is a template for what we would tell users if protective controls (like kill switches) were activated in a real production system:

> We are seeing higher-than-normal load and have temporarily enabled safety controls.  
> Classifications are still available, but image storage may be limited until things return to normal.  
> No action is needed from users.