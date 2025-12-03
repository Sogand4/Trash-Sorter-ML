# SLOs & Alerting Configuration  
Trash Sorter ML Web App

All uploaded images (low-confidence or not) are stored for **30 days**.  
Low-confidence images are flagged via metadata.

This document defines service reliability targets and alerting rules.

---

# 1. Core Indicators

We measure reliability through:

1. Latency (p95)  
2. Availability (success rate)  
3. 30-day retention compliance  
4. Low-confidence spike detection  

---

# 2. Service Level Indicators (SLIs)

## 2.1 Latency SLI

**Definition:**  
p95 latency for image classification requests.

**SLO:**  
**p95 ≤ 2 seconds** (7-day rolling window)

**Measurement:**  
- API Gateway metrics  
- Lambda duration  
- Manual k6 run for capstone

---

## 2.2 Availability SLI

**Definition:**  
Percentage of successful HTTP 2xx responses.

**SLO:**  
**≥ 99 percent availability**

**Error budget:**  
1 percent per 7 days.

---

## 2.3 30-Day Image Retention SLI

**Definition:**  
All S3 objects in `images/` prefix must be **≤ 30 days old**.

**SLO:**  
**100 percent compliance**.

This applies to **all images**, not just low-confidence ones.

**Measurement:**  
A red-bar script that:
- lists all objects  
- checks their LastModified timestamps  
- asserts all age_days ≤ 30  

---

## 2.4 Low-Confidence Rate Monitoring

**Definition:**  
Proportion of images flagged `low_confidence=true`.

**Trigger:**  
Alert if sudden spike beyond expected baseline (e.g., > 40 percent in a 10-min window).

**Purpose:**  
Detect model degradation or input distribution drift.

---

# 3. Alerts

## High Latency
Trigger:  
p95 > 2 seconds for 5 minutes.

Action:
- Investigate concurrency or model issues  
- Roll back to last good Lambda version  

---

## High Error Rate
Trigger:  
> 2 percent error rate for 5 minutes.

Action:
- Pause load tests  
- Investigate IAM/S3 issues or bad deploy  
- Roll back if needed  

---

## Retention Violation
Trigger:  
Any S3 object older than 30 days.

Action:
- Manually purge stale objects  
- Fix lifecycle rule  
- Re-run retention test  

---

## Low-Confidence Spike
Trigger:  
Low-confidence rate significantly higher than baseline.

Action:
- Check model file  
- Roll back if necessary  
- Run validation sample  

---

# 4. Observability Requirements

### Logs (structured JSON)
Must include:
- request_id  
- confidence score  
- low_confidence flag  
- classification result  
- S3 write result  
- error_code (if present)

### Metrics (manual or CloudWatch)
| Metric | Target | Purpose |
|--------|--------|----------|
| p95 latency | ≤ 2s | User experience |
| Availability | ≥ 99 percent | SLO |
| Object age | ≤ 30 days | Retention rule |
| Low-confidence rate | Alert if spike | Model safety |

---

# 5. Known Limitations

- No PagerDuty or SNS paging (academic project)  
- Single-region dependency  
- No auto-rollback pipeline  

---

# 6. Future Work

- Add SNS email alerts  
- Add per-deploy automated smoke tests  