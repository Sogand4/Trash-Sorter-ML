# Reliability Evidence — Load & Chaos Test Notes  
Trash Sorter ML Web App

This document summarizes load tests, chaos experiments, and expected behaviours.  
All images uploaded to the system are stored for **30 days**, and only low-confidence images receive a special metadata flag.

---

# 1. Scope

These tests target reliability of the end-to-end image classification path:

User → API Gateway → Lambda → S3 (30-day storage)

Focus areas:
- Latency and error rate under load  
- Behaviour when S3 or Lambda partially fail  
- Correct 30-day storage behaviour (all images retained; low-confidence flagged)  

---

# 2. Load Testing Strategy

Goal: Validate *baseline system stability* and *predictable degradation*, not production benchmarking.

### Test tooling
- Locust or k6 (local laptop)
- Small fixed dataset of “clear”, “medium”, and “confusing” images

### Metrics recorded
- HTTP 2xx/4xx/5xx counts  
- Latency distribution (p50, p90, p95)  
- Lambda concurrency  
- S3 object presence + metadata (`low_confidence=true/false`)  

---

# 3. Load Test Scenarios

## Scenario L1 — Light throughput

1–2 requests/sec for 5 minutes
Inputs: mixed clarity


**Expected**
- Error rate < 1 percent  
- p95 < 2.5 seconds  
- Lambda concurrency stable  
- All images stored (regardless of confidence)  
- Metadata correctness maintained  

**Observed**  
- *Simulated placeholder*

---

## Scenario L3 — Stress test (establish ceiling)

Increase until failures begin


**Expected**
- Graceful degradation  
- Clear error messages instead of hangs  
- No corrupted or partially written S3 objects  
- Storage behaviour unchanged: all images retained 30 days  

**Observed**  
- *Simulated placeholder*

---

# 4. Chaos Experiments

## C1 — S3 write failure

**Scenario:**  
Remove PutObject permission temporarily.

**Expected:**  
- Lambda returns cautionary error to frontend (not silent failure)  
- Classification still computed  
- No duplicate writes (idempotency)  
- Logged S3 AccessDenied  
- Some images may be missing during the test (acceptable for chaos exercise)  

**Observed:**  
- *Simulated*

---

## C2 — Lambda timeout

**Scenario:**  
Intentionally reduce timeout on a test Lambda version.

**Expected:**  
- API Gateway returns clean 5xx  
- No orphaned or half-written S3 objects  
- Retry with same request ID is safe  

**Observed:**  
- *Simulated*

---

## C3 — Model returns 100 percent low-confidence

**Scenario:**  
Dummy model that always gives confidence < threshold.

**Expected:**  
- All images still stored for 30 days  
- All flagged appropriately  
- System stable, UI conservative  
- Monitoring detects unusual spike in low-confidence distribution  

**Observed:**  
- *Simulated*

---

# 5. Known Limitations

- Single-region deployment  
- Manual chaos setup rather than automated fault injection  
- Load testing not run from multiple geographies  

---

# 6. Future Work

- Add automatic pre-deploy smoke load test  
- Create automated chaos scripts  
- Add object-age dashboard for verifying 30-day retention