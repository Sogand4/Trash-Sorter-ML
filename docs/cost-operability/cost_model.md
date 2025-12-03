# Cost Model  
Trash Sorter ML Web App

This document models expected AWS costs under **idle**, **steady**, and **surge** conditions, and defines cost guardrails that ensure predictable, student-appropriate spending.  
All images are stored for 30 days in S3.

---

# 1. Cost Drivers

### 1.1 API Gateway  
Billing per request.

### 1.2 Lambda (Classifier)  
Billing = requests × execution time × memory.

### 1.3 S3  
- 30-day storage for all uploaded images  
- Metadata for low-confidence images

### 1.4 CloudWatch  
Logs + metrics (low but non-zero in long runs).

---

# 2. Usage Profiles

## 2.1 Idle (personal development)

~200 requests/month
~1–5 MB images/month
Lambda avg duration: 450–800 ms


**Estimated cost:**  
≈ $0.10–$0.50 / month

---

## 2.2 Steady (classroom demo or capstone judging)

~2,000–5,000 requests/month
~50–200 MB images/month
Lambda duration stable at 500–900 ms


**Estimated cost:**  
≈ $1.50–$4.00 / month

---

## 2.3 Surge (student event or high-load test)

~20,000–40,000 requests/month
~300–750 MB images/month


**Estimated cost:**  
≈ $8–$15 / month

---

# 3. Cost Guardrails

| Guardrail | Purpose | Enforcement |
|-----------|---------|-------------|
| Max 10 concurrency for Lambda | Prevent runaway cost during traffic storms | Function-level reserved concurrency |
| Max 5 MB per image (reject larger) | Avoid unexpected S3 growth | Validate in frontend & Lambda |
| 30-day TTL on images | Limit storage growth | S3 lifecycle rule |
| Kill switch: disable storage | Protect budget during sustained surge | See kill-switches file |
| Kill switch: model-safe-mode | Very low-cost fallback path | See kill-switches file |

---

# 4. Clause → Control → Test Mapping

| Clause | Control | Test |
|--------|---------|------|
| Monthly cost must remain predictable | Lambda concurrency cap | `test_concurrency_cap_defined` |
| Storage must not exceed 30 days | Lifecycle rule | `test_retention_30_days` |
| Runaway low-confidence → cost risk | Spike detector | `test_low_confidence_spike_threshold` |

---

# 5. Summary

The application maintains predictable, low cost across all usage profiles.  
Guardrails and kill switches ensure that any unexpected load results in **safe degradation** rather than uncontrolled spending.
