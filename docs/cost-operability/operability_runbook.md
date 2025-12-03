# Operability Runbook  
Trash Sorter ML Web App

This runbook guides operators through **non-outage incidents**:  
cost spikes, storage growth, traffic surges, and unexpected behaviour while the system is still operating.

---

# 1. When to Use This Runbook

Use this runbook when:
- Costs spike unexpectedly  
- S3 storage is growing too fast  
- Low-confidence rate suddenly increases  
- Traffic surges beyond expected levels  
- Concurrency limits are being hit  
- Kill switches may need activation  

This is **operational triage**, not disaster recovery.

---

# 2. Quick Triage Checklist

1. **Check metrics**
   - p95 latency  
   - Error rate  
   - Low-confidence rate  
   - S3 bucket size  
   - Lambda concurrency  
2. **Review last deployment**  
3. **Inspect logs with request_id correlation**  
4. Decide if kill switch activation is needed

---

# 3. Common Situations & Responses

## 3.1 Unexpected Traffic Surge

**Symptoms:**
- Lambda concurrency nearing cap  
- Latency trending up  
- S3 writes spike  

**Actions:**
1. Activate **storage kill switch**  
2. Reduce max image size (temporary)  
3. If surge continues → enable **model-safe-mode**  
4. Record incident in ops log

---

## 3.2 Low-Confidence Spike

**Symptoms:**
- Low-confidence > 40 percent in 10-minute window

**Actions:**
1. Enable **model-safe-mode**  
2. Verify model file integrity  
3. Check threshold configuration  
4. Roll back Lambda if needed  

---

## 3.3 S3 Storage Growth Too Fast

**Symptoms:**
- Unexpected GB-per-day increase

**Actions:**
1. Confirm 30-day lifecycle rule enabled  
2. Check image size distribution  
3. Activate **storage kill switch**  
4. Manually clean problematic objects (if needed)  

---

## 3.4 High CloudWatch Charges

**Actions:**
1. Reduce log verbosity  
2. Switch structured logs to “info only”  
3. Delete older log groups if safe  

---

# 4. Communication Template (If This Were Production)

> We are experiencing higher-than-expected traffic resulting in temporary activation of safety controls.  
> Classification remains available.  
> Image storage may be limited until load stabilizes.

---

# 5. Summary

This runbook ensures that during abnormal but non-fatal conditions, the system remains stable, cost-safe, and predictable through intentional operator actions.
