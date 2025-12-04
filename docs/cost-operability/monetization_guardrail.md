# Monetization Guardrail: Aggregate Insights Subscription

This project uses a free ad-supported model for casual users and offers an
optional monetization path where organizations (schools, offices, municipalities)
can subscribe to **weekly aggregate recycling insights**. All reports are strictly
anonymized and contain only high-level trends.

# 1. Monetization Event

### 1.1 Free Tier (Ad-Supported)
The free tier may display **generic, non-personalized ads**.  
- Ads do *not* access uploaded images  
- Ads do *not* access classification metadata  
- No tracking, profiling, or data sharing occurs  
- Ads exist solely to subsidize hosting cost in a real deployment scenario  

### 1.2 Paid Tier: Aggregate Insights Subscription
Organizations can purchase weekly anonymized reports containing:
- total classifications per category (trash / recycle / compost)  
- percentage of low-confidence items  
- most-confused label pairs  
- weekly changes in behavior or accuracy  

These help organizations understand recycling patterns and common mistakes.

# 2. Guardrail (Clause → Control → Test)

## Clause
Paid reports may only contain **fully anonymized**, **aggregate** statistics.  
No raw images, no identifiers, and no timestamp-granular traces may ever appear.

All exports must meet **k-anonymity ≥ 20**, meaning no group smaller than 20
items is included in any report.

## Control
The export generator:
- aggregates records only at the **weekly** level  
- removes all hashed IDs  
- drops timestamps shorter than day-level granularity  
- drops any category with fewer than **20** examples  
- uses a fixed export schema:  
  `week_start`, `label_stats`, `low_conf_rate`, `sample_size`

## Test
`tests/redbar/test_export_k_anonymity.py` asserts that:
- no export contains groups smaller than k = 20  
- no raw images or identifiers appear  
- only aggregated metadata is exported  
- no day-level breakdown is shown if batch size < 20 

# 3. Policy Footprint

### Privacy / Data Use Disclosures
- “Aggregate insights for paid customers are derived only from anonymized
  classification metadata. No images, filenames, or identifiers are ever used.”
- “The free tier may show generic, non-personalized ads. Ads do not access
  uploaded images or classification metadata and do not track users.”

### Terms of Service Disclosures
- “Paid reports are limited to weekly aggregate statistics. Individual-level data
  is never shared, sold, or made visible to partners.”  
- “The service does not provide per-user analytics or raw image access at any
  monetization tier.”

# 4. Ethics Alignment

This monetization design:
- introduces **no new data collection**  
- maintains the existing **30-day S3 retention limit**  
- prevents user-level profiling  
- aligns with sustainability and education goals  
- limits monetization to aggregate, anonymous insights  
- protects future users (empty chair) by avoiding behavioral tracking