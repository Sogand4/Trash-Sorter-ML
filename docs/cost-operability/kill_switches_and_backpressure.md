# Kill Switches & Back-Pressure Controls  
Trash Sorter ML Web App

This document defines operational safety mechanisms to protect reliability *and* cost.  
These controls prevent runaway S3 storage, Lambda execution storms, and model-driven low-confidence floods.

---

# 1. Back-Pressure Controls

## 1.1 Request Rate Limiting (Frontend)
- Frontend blocks accidental double-submissions  
- Max 1 request every 1.5s  
- Prevents UI storms from network retries

## 1.2 Request Size Guardrail
- Reject images > 5 MB  
- Prevents pathological S3 growth  
- Reduces Lambda execution time

## 1.3 Concurrency Cap (Lambda)
- Reserved concurrency set to 10  
- Caps cost during traffic bursts  
- Forces queued requests to fail fast (predictable behaviour > runaway scaling)

---

# 2. Kill Switches

## 2.1 Storage Kill Switch  
**Purpose:** Protect S3 cost during a surge.

**Behaviour:**  
- Lambda writes classification result *without* storing the image  
- Returns safe UI message: “Storage temporarily disabled; classification still available.”

**Activation:**  
- Env variable `DISABLE_IMAGE_STORAGE=true`  
- Or triggered manually during surge incident

---

## 2.2 Model Safe Mode  
**Purpose:** Protect reliability when model is unstable or expensive.

**Behaviour:**  
- Model not invoked  
- All requests return low-confidence conservative message  
- No S3 metadata beyond base object

**Activation:**  
- Env variable `MODEL_SAFE_MODE=true`  

---

## 2.3 Low-Confidence Flood Protection  
If low-confidence rate exceeds threshold (e.g., 40 percent in 5 minutes):

Actions:
1. Activate **model-safe-mode**  
2. Alert in CloudWatch  
3. Investigate model file, threshold, or input distribution

---

# 3. Clause → Control → Test Mapping

| Clause | Control | Test |
|--------|---------|------|
| System must remain cost-safe during surges | Storage kill switch | `test_storage_kill_switch` |
| System must not crash under model instability | Model-safe-mode | `test_model_safe_mode_enabled` |
| Excessive low-confidence must trigger safe state | Spike threshold | `test_low_confidence_spike_threshold` |

---

# 4. Summary

Kill switches and back-pressure mechanisms guarantee that unexpected load or model issues result in **safe, predictable, low-cost behaviour**, without harming user experience.
