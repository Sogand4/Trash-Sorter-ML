# Ethics Ledger

This ledger tracks the major ethical decisions made in the Trash Sorter ML Web App, as well as current ethics debt, planned improvements, and tests that verify we are meeting our commitments. It is a living document and should be updated whenever new product features or monetization ideas introduce risk.

---

# 1. Current Ethical Decisions (Implemented)

### 1.1 30-Day Image Retention (Default)
- **What:** All user images are retained for at most 30 days.
- **Why:** Images may contain identifiable backgrounds and are useful for debugging and quality monitoring over a short window. A 30-day cap balances privacy with practicality.
- **How:** Enforced by an S3 lifecycle rule (`Expiration = 30 days`) on the main image bucket.
- **Test:** `tests/redbar/test_s3_deletion.py` (checks for objects older than 30 days)

### 1.2 Region-Limited Processing
- **What:** All data storage and processing occurs in a single AWS region chosen by deployment.
- **Why:** Ensures compliance with data residency expectations (e.g., Canadian user data stays in Canada).
- **How:** API Gateway, Lambda, S3, DynamoDB all deployed in same region.
- **Test:** `tests/redbar/test_data_residency.py`

### 1.3 Conservative Behavior on Ambiguous Items
- **What:** When the model confidence is below 0.6, no bin recommendation is provided.
- **Why:** Prevents user harm by giving incorrect recycling advice.
- **How:** API sets `flagged = true` → frontend shows fallback message.
- **Test:** Manual/UI test `test_ui_flagged_behavior`

### 1.4 De-Identification of Stored Images
- **What:** Only raw pixel bytes (no EXIF or embedded metadata) are stored for all images.
- **Why:** Avoids collecting location, device identifiers, or other sensitive metadata.
- **How:** Image processing step strips EXIF and other metadata before upload.
- **Test:** Covered indirectly by handler tests and spot-checks of stored objects to verify absence of EXIF metadata.

---

# 2. Ethics Debt (Known Gaps, Planned Improvements)

These are intentionally deferred ethical improvements due to scope/complexity. They are tracked here to ensure transparency.

### 2.1 User Opt-Out of Temporary Storage
- **Harm / Issue:** Users may not want even low-confidence images retained.
- **Stakeholder Affected:** Consumers ("empty chair")
- **Planned Fix:** Add `no_store=true` client flag, skip S3 write if present.
- **Owner:** Developer
- **Associated Test:** `tests/redbar/test_opt_out_flag.py` (placeholder)

### 2.2 International Scaling and Residency Compliance
- **Harm / Issue:** Scaling outside Canada may violate residency unless new buckets are region-specific.
- **Stakeholder:** International users
- **Planned Fix:** Create additional S3 buckets per jurisdiction; enforce region mapping.
- **Owner:** Developer
- **Associated Test:** Part of `test_data_residency`

---

# 3. Monetization-Related Ethics Risks

Even though the capstone uses a free ad-supported model, future monetization introduces new ethical considerations. These must be logged here.

| Date | Harm / Stakeholder | Description | Owner | Planned Fix | Associated Test |
|------|--------------------|-------------|-------|-------------|-----------------|
| 2025-03-01 | Empty chair: general users | If ads or analytics ever access uploaded images, this violates privacy expectations. | Developer | Restrict monetization to page-level ads only; no image-level personalization; document this restriction. | `test_no_external_sinks.py` |
| 2025-03-01 | Empty chair: privacy-sensitive users | Even anonymized images could reveal personal spaces. | Developer | Maintain a strict 30-day retention cap; do not train models on user images without explicit opt-in. | `test_s3_deletion()` |
| 2025-03-01 | Empty chair: international users | Monetization partnerships in other regions may require different privacy law compliance (GDPR, etc.). | Developer | Require per-region deployments; do not route images cross-region. | `test_data_residency()` |

---

# 4. Ethics Debt Ledger Table (General Format)

Following the required template:

| Date | Harm / Stakeholder | Description | Owner | Planned Fix | Associated Test |
|------|--------------------|-------------|-------|-------------|-----------------|
| 2025-03-01 | Empty chair: consumer privacy | User cannot explicitly opt out of low-confidence image storage. | Developer | Add client flag `no_store=true` to skip S3 write. | `test_opt_out_flag.py` |
| 2025-03-01 | Empty chair: model fairness | Model biased toward certain lighting/background conditions. | Developer | Collect anonymized flagged samples for offline improvement; monitor per-class accuracy. | Offline evaluation notebook |

---

# 5. Ethics Disclosures (User-Facing)

The system provides or will provide the following disclosures:

- Images may be stored temporarily for at most **30 days**. Low-confidence items are flagged in logs but are not stored longer than others. 
- No images are ever used for training without explicit opt-in.  
- No ads or third-party analytics systems access image data.  
- Data is never transferred outside the deployment region.  
- The system may fail on ambiguous items; users should check local signage when results are flagged as low confidence.

These disclosures reduce potential user harm and build trust.

---

# 6. Summary

This ledger makes ethical trade-offs explicit, tracks current protections, lists ethics debt, and ensures every risk is tied to a testable control. It must be updated whenever new features, monetization strategies, or data flows are introduced.
