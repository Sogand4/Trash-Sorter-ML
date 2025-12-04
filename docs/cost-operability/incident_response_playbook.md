# Incident Response Playbook

A concise, high-quality guide for triaging and resolving operational incidents related to cost, load, or model behaviour.

# 1. Severity Levels

| Severity | Definition |
|----------|------------|
| SEV-1 | Major cost surge, runaway storage, concurrency exhaustion, or model failure likely to harm budget |
| SEV-2 | Moderate cost increase or storage anomaly with no outage |
| SEV-3 | Minor anomaly, safe to monitor |

# 2. SEV-1 Response (Immediate Action)

### Trigger Examples
- Storage increasing uncontrollably  
- Lambda concurrency maxed for > 3 minutes  
- Low-confidence > 70 percent suddenly  
- AWS bill projection spikes > 3× baseline  

### Required Steps
1. Enable **storage kill switch**  
2. Enable **model-safe-mode**  
3. Pause deployments  
4. Sample logs for anomalies  
5. Identify root cause: traffic spike? corrupted model? large inputs?  
6. Document incident

# 3. SEV-2 Response (Investigate but not urgent)

### Trigger Examples
- Gradual cost increase  
- Slow S3 growth  
- Low-confidence trending upward  

### Steps
1. Check last deployment  
2. Verify threshold configuration  
3. Perform manual retention check  
4. Consider temporarily enabling kill switches  
5. Record findings  

# 4. SEV-3 Response (Monitor)

### Trigger Examples
- Slight latency drift  
- Slight increase in CloudWatch costs  

### Steps
- Add metrics to dashboard  
- Check again in 24 hours  

# 5. Root Cause Analysis Template

After any incident:

Document the incident ID, date/time, severity, summary, immediate actions taken, root cause, corrective action, and preventive follow-up.


# 6. Clause → Control → Test Mapping

| Clause | Control | Test |
|--------|---------|------|
| Cost anomalies must trigger safe state | Kill switches | `test_kill_switch_activation_runbook` |
| Traffic surges must not cause runaway spend | Back-pressure | `test_traffic_surge_backpressure_documented` |
| Low-confidence spikes must be caught | Monitoring + spike threshold | `test_low_confidence_spike_incident_runbook` |