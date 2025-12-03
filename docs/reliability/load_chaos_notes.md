# Reliability Evidence — Load & Chaos Test Notes  
Trash Sorter ML Web App

This document summarizes the load tests, chaos experiments, expected behaviours, and reliability conclusions for the Trash Sorter service.

---

# 1. Scope

These tests focus on the reliability of the main user-facing path:

User → API Gateway → Lambda (model inference) → S3 (low-confidence storage)

These components directly affect:  
1) Response correctness  
2) System stability under load  
3) 30-day deletion guarantees

---

# 2. Load Testing Strategy

The goal is not to benchmark the Lambda model like a production SRE team, but to validate **baseline stability**, **latency bounds**, and **predictable degradation**.

### 2.1 Tooling
- Locust or k6 (local laptop run)
- A small fixed batch of sample images (easy, medium, confusing)

### 2.2 Metrics measured
- HTTP status codes  
- p50 / p90 / p95 latency (API Gateway + Lambda)  
- Lambda concurrency usage  
- S3 object count for low-confidence images  

### 2.3 Test Scenarios

#### **Load Scenario L1**

1–2 requests/sec for 5 minutes
Mix of clear + confusing images

**Expected:**  
- No Lambda errors  
- p95 latency < 2 seconds  
- Low-confidence images stored correctly  

**Observed:**  
- *Simulated placeholder until execution*  

---

#### **Load Scenario L2**

5–10 requests/sec ramp-up for 10 minutes

**Expected:**  
- Error rate < 1 percent  
- p95 latency < 2.5 seconds  
- Concurrency remains below Lambda account limits

**Observed:**  
- *Simulated placeholder until execution*

---

#### **Load Scenario L3 (Stress / Ceiling Test)**

Ramp-up until first degradation signs (timeouts or throttling)

**Expected:**  
- Graceful degradation  
- No data corruption  
- Frontend receives clean error messages, not ambiguous hangs  

**Observed:**  
- *Simulated placeholder until execution*

---

# 3. Chaos Experiments

These experiments validate predictable behaviour when dependencies fail.

A template identical to Project 3’s chaos log structure is used.

---

## Experiment C1 — S3 Low-Confidence Bucket Access Failure

**Scenario:**  
Temporarily remove the Lambda's PutObject permission to the low-confidence bucket.

**Expected:**  
- Classification still returns a user-facing result  
- System falls back to a conservative UI message  
- Lambda logs contain S3 AccessDenied with full context  
- No crash or retry storm  

**Observed:**  
- *Simulated, to be validated in future run*

**Follow-up:**  
- Add clearer logging around S3 failures

---

## Experiment C2 — Lambda Timeout / Slow Model

**Scenario:**  
Set an artificially low timeout on a test Lambda version.

**Expected:**  
- API Gateway gives a clean 5xx  
- No partial S3 writes  
- Retry is safe due to idempotency plan  

**Observed:**  
- *Simulated*

**Follow-up:**  
- Increase default timeout to safe value (e.g., 5–7 seconds)

---

## Experiment C3 — “Model Always Returns Low Confidence”

**Scenario:**  
Deploy a dummy model returning < 0.6 confidence for all images.

**Expected:**  
- System stays safe and conservative  
- Low-confidence bucket begins filling (expected)  
- Alerts fire if the low-confidence rate spikes abnormally  

**Observed:**  
- *Simulated*

**Follow-up:**  
- Document judgement threshold rationale in README

---

# 4. Known Limitations

- Load tests are local-only and do not emulate global traffic  
- Full chaos automation is out of scope  
- Single-region deployment → no multi-region failover  

---

# 5. Future Work

- Add per-commit load smoke test  
- Integrate a small chaos script into a pre-deploy checklist  
- Expand metrics dashboard for p95 latency and error rates
