# ADR-003: Single-Region Deployment for Data Residency Compliance

## Status
Accepted

## Context
User-uploaded images may contain personally identifiable content.  
Waste-management rules differ by jurisdiction, and many institutions require that data remain within their legal region.

Options considered:
1. **Global multi-region active-active deployment**
2. **Cross-region replication (S3 + DynamoDB global tables)**
3. **Single-region deployment for each jurisdiction**

## Decision
The Trash Sorter system is deployed as a **self-contained stack per region** (e.g., ca-central-1 for Canada). All components — API Gateway, Lambda, S3 buckets, and DynamoDB tables — exist only in that region. No cross-region replication is enabled.

## Rationale
- Ensures clear compliance with regional data regulations  
- Simplifies auditing and testing: All resources are deployed in a single AWS region (for example, ca-central-1) and there is no cross-region replication
- Avoids accidental leakage of personal images across borders  
- Straightforward for a capstone deliverable

## Consequences
**Positive**
- Strong data residency story  
- Easy to verify with automated red-bar tests  
- Simplified infrastructure

**Negative**
- No failover if the region goes down  
- No global redundancy  
- Scaling internationally requires deploying one stack per jurisdiction

## Future Work
Scaling beyond Canada would involve:
- Deploying the same stack in additional permitted regions  
- Using a router (client-side or DNS) that directs users to their nearest allowed region  
- Ensuring each region maintains its own S3 bucket and lifecycle policies
