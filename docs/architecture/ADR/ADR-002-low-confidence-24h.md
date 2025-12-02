# ADR-002: Low-Confidence Handling, Conservative Fallback, and 24-Hour Temporary Retention

## Status
Accepted

## Context
The classifier sometimes receives ambiguous or low-quality images. We need to:
- Avoid confidently wrong recommendations
- Improve the model using difficult cases
- Protect user privacy by limiting image retention (epecially for cases where the item or the background may contain private information)
- Provide a safe user experience when confidence is low

Options considered:
1. **Store all images indefinitely for future retraining**
2. **Store no images at all (privacy-maximal)**
3. **Store only low-confidence images for a short period**
4. **Automatically adjust the confidence threshold over time**

## Decision
We use a fixed confidence threshold of 0.6 at inference time.

If `confidence < 0.6`, Lambda:
- Flags the prediction (`flagged = true`)
- Saves the raw image (stripped of metadata) to an S3 bucket in the same region
- Lets S3 lifecycle rules delete all images automatically after 24 hours

Flagged images may later be manually reviewed offline and used to retrain the model or reconsider the chosen threshold, but the production system does not auto-tune the threshold.

## Rationale
- Balances accuracy, safety, and privacy  
- Eliminates the risk of storing personal images long-term  
- Fixed threshold is easier to audit than auto-tuning  
- Hard images can still be used for controlled offline retraining  
- The conservative fallback avoids wrong guidance when rules vary by municipality

## Consequences
**Positive**
- Strong privacy guarantee (24h max retention)
- Clear and predictable behavior for users
- Keeps only the minimum necessary data for improvement
- Auditable and easy to explain to graders

**Negative**
- Model improvement depends on manual offline retraining
- Some borderline cases may be flagged more often
- 24h limit may delete potentially useful training data quickly

## Notes on De-Identification
- Only raw pixel data is stored; EXIF and metadata are ignored or stripped  
- DynamoDB stores prediction metadata only (no user identifiers)
