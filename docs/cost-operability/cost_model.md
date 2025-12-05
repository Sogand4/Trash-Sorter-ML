# Cost Model  

This document models expected AWS costs under idle, steady, and surge
conditions, and defines cost guardrails that ensure predictable spending.

All cost examples below assume the **worst case** where every request sets
`no_store = false`, so that each classification stores an image in S3 for
30 days.

Region: `ca-central-1` (Canada Central)  
Lambda config: `128 MB`, average `1500 ms` per request

# 1. Cost Drivers and Pricing Used

### 1.1 API Gateway (HTTP API)

Billing per request and data transferred out.  

Pricing used (Canada Central, HTTP APIs):  
- First 300 million requests per month: **$1.11 per million requests**  
- HTTP APIs are metered in 512 KB increments

Per request cost:  
- `$1.11 / 1,000,000 ≈ $0.00000111` per call

### 1.2 Lambda (Classifier) 

Pricing used (Canada Central, x86, first tier):  
- Duration: **$0.0000166667 per GB second**  
- Requests: **$0.20 per 1,000,000 requests**  

- Memory: `128 MB = 0.125 GB`  
- Average duration: `1500 ms = 1.5 s`  

GB seconds per request:  
- `0.125 GB × 1.5 s = 0.1875 GB seconds`  

Duration cost per request:  
- `0.1875 × 0.0000166667 ≈ $0.000003125`  

Request charge per request:  
- `0.20 / 1,000,000 = $0.00000020`  

Total Lambda cost per request:  
- `≈ 0.000003125 + 0.00000020 ≈ $0.000003325`  

### 1.3 S3 (Standard) Storage and Requests

All images go to S3 Standard and are kept for 30 days.

Pricing used (Canada Central, S3 Standard):  
- Storage: **$0.025 per GB month** (first 50 TB)  
- PUT, COPY, POST, LIST: **$0.0055 per 1,000 requests**  
- GET and other reads: **$0.00044 per 1,000 requests**  

Assumptions for this app:  
- One PUT per image upload  
- Very few GETs per image (review or debugging only)  
- Storage volume is well below 1 GB per month in all profiles  

Per request request cost (one PUT plus one GET worst case):  
- PUT cost per request: `0.0055 / 1000 = $0.0000055`  
- GET cost per request: `0.00044 / 1000 = $0.00000044`  
- Total S3 request cost per request: `≈ $0.00000594`  

Storage cost (examples, 30 days):  
- 5 MB ≈ 0.005 GB → `0.005 × 0.025 ≈ $0.000125`  
- 200 MB ≈ 0.195 GB → `≈ $0.0049`  
- 750 MB ≈ 0.732 GB → `≈ $0.0183`

### 1.4 DynamoDB (Metadata)

Store light metadata per image keyed by SHA 256 (one write plus one read per image).

Pricing used (Canada Central, DynamoDB Standard, on demand):  
- Write request units: **$0.6875 per 1,000,000 WRU**  
- Read request units: **$0.1375 per 1,000,000 RRU**  
- Storage: **$0.275 per GB month** after free 25 GB  

Per request metadata cost (one write plus one read):  
- `(0.6875 + 0.1375) / 1,000,000 ≈ $0.000000825`

### 1.5 CloudWatch Logs

Log one small entry per request.

Pricing used (Canada Central, Logs Standard):  
- Ingestion: **$0.55 per GB**  

Assumption:  
- About 1 KB of logs per request on average  

Per request log ingestion cost:  
- `1 KB = 1 / (1024 × 1024) GB ≈ 0.0000009537 GB`  
- `0.55 × 0.0000009537 ≈ $0.000000524`  

### 1.6 Total Per Request Cost

Combine the per request pieces:

- API Gateway: `≈ 0.00000111`  
- Lambda compute plus request: `≈ 0.000003325`  
- S3 requests (PUT plus GET): `≈ 0.00000594`  
- DynamoDB read plus write: `≈ 0.000000825`  
- CloudWatch logs ingestion: `≈ 0.000000524`  

Total per request:  
- `≈ $0.0000117`  
- About **$0.0117 per 1,000 requests**  
- About **$0.117 per 10,000 requests**

# 2. Usage Profiles and Monthly Cost

## 2.1 Idle (eg. personal development)

- Requests: about `200` per month  
- Image volume: `1–5 MB` per month  

Cost estimate:  
- Compute plus API plus S3 requests plus DynamoDB plus logs:  
  - `200 × 0.0000117 ≈ $0.0023`  
- S3 storage for up to 5 MB: `≈ $0.0001`  

**Estimated total:** **about $0.0024 per month**

## 2.2 Steady (eg. classroom demo or capstone judging)

- Requests: `5,000` per month  
- Image volume: `200 MB` per month  

Cost estimate:  
- Compute plus API plus requests plus logs: 
  - At 5,000 requests: `5000 × 0.0000117 ≈ $0.059`  
- S3 storage:
  - 200 MB: `≈ $0.0049`  

**Estimated total:** **about $0.06 per month**

## 2.3 Surge (eg. student event or high load test)

- Requests: `50,000` per month  
- Image volume: `750 MB` per month  

Cost estimate:  
- Compute plus API plus requests plus logs:   
  - At 50,000 requests: `50000 × 0.0000117 ≈ $0.585`  
- S3 storage:
  - 750 MB: `≈ $0.0183`  

**Estimated total:** **about $0.6 per month**

Even in a surge scenario, the app stays well under one dollar per month before any AWS free tier credits.

# 3. Cost Guardrails

| Guardrail | Purpose | Enforcement |
|-----------|---------|-------------|
| Max 10 concurrency for Lambda | Prevent runaway cost during traffic storms | Function level reserved concurrency |
| Max 5 MB per image (reject larger) | Avoid unexpected S3 growth | Validate in frontend and Lambda |
| 30 day TTL on images | Limit storage growth | S3 lifecycle rule |
| Kill switch: disable storage | Protect budget during sustained surge | See kill switches file |
| Kill switch: model safe mode | Low cost fallback path | See kill switches file |

# 4. Clause → Control → Test Mapping

| Clause | Control | Test |
|--------|---------|------|
| Monthly cost must remain predictable | Lambda concurrency cap | `test_concurrency_cap_defined` |
| Storage must not exceed 30 days | Lifecycle rule | `test_s3_deletion_within_30_days` |
| Runaway low confidence leads to cost risk | Spike detector | `test_low_confidence_spike_incident_runbook` |
| Metadata writes must stay near zero | DynamoDB on demand mode | `test_dynamodb_low_write_volume` |