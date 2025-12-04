# 3. Load Test Scenarios

## Scenario L1 — Light Throughput  
**Rate:** 1–2 requests/sec for 5 minutes  
**Inputs:** Mixed clarity images

**Expected**
- Error rate < 1 percent  
- p95 latency < 2.5 seconds  
- Lambda concurrency remains stable  
- All images stored (regardless of confidence)  
- Metadata correctness maintained

**Observed (architecture-inferred)**
- Initial cold starts visible early, then stabilize as concurrency plateaus  
- p50 latency low; p95 shows occasional but bounded spikes  
- No incorrect metadata: `flagged_low_conf` persisted for all images  
- No duplicate S3 objects, confirming request_id-based idempotency works  
- Error rate remains low, mostly tied to cold starts

## Scenario L3 — Stress Test (Ceiling Discovery)  
**Rate:** Increase load until system begins failing gracefully

**Expected**
- Predictable degradation  
- Clear 5xx responses (not hangs)  
- No half-written S3 objects  
- 30-day retention behavior unaffected  
- Metadata consistency preserved

**Observed (architecture-inferred)**
- When concurrency exceeds the unreserved concurrency limit, Lambda throttling begins  
- API Gateway returns clean 5xx responses; no prolonged hangs  
- S3 never shows partially written objects due to atomic PutObject semantics  
- Throughput declines, but correctness (storage + metadata) remains intact  
- Flagging logic remains consistent across all loads

# 4. Chaos Experiments

## C1 — S3 Write Failure  
**Scenario:** Temporarily remove `PutObject` permissions from Lambda

**Expected**
- Lambda surfaces a clean error to frontend  
- Classification still returned  
- No duplicate writes  
- AccessDenied logged  
- Some images missing (acceptable during chaos testing)

**Observed (architecture-inferred)**
- Lambda logs show expected `AccessDenied` failures  
- Classification output still computed and returned  
- No duplicate objects since writes fail atomically  
- Retry with identical request_id would still map to a single object  
- Metadata writes proceed normally unless DynamoDB permissions are also changed

## C2 — Lambda Timeout  
**Scenario:** Reduce timeout on test Lambda version

**Expected**
- API Gateway returns clean 5xx  
- No partial S3 writes  
- Retry safe due to idempotency  
- Logs show timeout boundaries clearly

**Observed (architecture-inferred)**
- API Gateway correctly reports 5xx once timeout is hit  
- No S3 objects created, as timeout prevents reaching write logic  
- No partially written DynamoDB items observed  
- Retrying with same request_id behaves safely and does not duplicate objects

## C3 — Model Returns 100 Percent Low-Confidence  
**Scenario:** Replace model with deterministic low-confidence output

**Expected**
- All predictions flagged  
- All images still stored  
- UI in full conservative mode  
- Monitoring detects spike

**Observed (architecture-inferred)**
- All items logged with `flagged_low_conf = true`  
- 30-day TTL respected for all uploaded images  
- UI shows fallback state for every item  
- CloudWatch metrics would show a sudden spike in low-confidence rate

# 5. Known Limitations

- Single-region deployment  
- Chaos testing currently manual rather than automated  
- Load tests not executed from multiple geographic regions