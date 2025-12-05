# Kill Switches & Back-Pressure Controls

This document defines operational safety mechanisms to protect reliability *and* cost.  
These controls prevent runaway S3 storage, Lambda execution storms, and model-driven low-confidence floods.

# 1. Back-Pressure Controls

## 1.1 Request Rate Limiting (Frontend)
- Frontend blocks accidental double-submissions  
- Max 1 request every 1.5s  
- Prevents UI storms from network retries

## 1.2 Request Size Guardrail
- Design goal: reject images > 5 MB.
- Prevents pathological S3 growth.
- Reduces Lambda execution time.
- **Status:** not yet enforced in `handler.py`; currently tracked as a failing red-bar test and a future improvement.

## 1.3 Concurrency Cap (Lambda)
- Reserved concurrency set to 10  
- Caps cost during traffic bursts  
- Forces queued requests to fail fast (predictable behaviour > runaway scaling)

# 2. Kill Switches

## 2.1 Storage Kill Switch  
**Purpose:** Protect S3 cost during a surge.

**Behaviour:**  
- Lambda writes classification result *without* storing the image  
- Returns safe UI message: “Storage temporarily disabled; classification still available.”

**Activation:**  
- Env variable `DISABLE_IMAGE_STORAGE=true`  
- Or triggered manually during surge incident

> Note: This storage kill switch is **not implemented in the current handler**.

## 2.2 Model Safe Mode  
**Purpose:** Protect reliability when model is unstable or expensive.

**Behaviour:**  
- Model not invoked  
- All requests return low-confidence conservative message  
- No S3 writes for images beyond minimal metadata.

**Activation:**  
- Env variable `MODEL_SAFE_MODE=true` 

> Note: This switch is **not yet wired into the current Lambda handler**.

## 2.3 Low-Confidence Flood Protection  

If low-confidence rate exceeds threshold:
1. Activate **model-safe-mode**  
2. Alert in CloudWatch  
3. Investigate model file, threshold, or input distribution

# 3. Clause → Control → Test Mapping

| Clause | Control | Test |
|--------|---------|------|
| System must remain cost-safe during surges | Storage kill switch | `test_storage_kill_switch` |
| System must not crash under model instability | Model-safe-mode | `test_model_safe_mode_enabled` |
| Excessive low-confidence must trigger safe state | Spike threshold | `test_low_confidence_spike_triggers_safe_state` |