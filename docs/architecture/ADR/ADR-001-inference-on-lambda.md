# ADR-001: Serverless Inference on AWS Lambda with TensorFlow Lite

## Status
Accepted

## Context
The system needs to perform image classification on demand with unpredictable traffic patterns. The solution must be inexpensive, simple to maintain, and capable of running a Teachable Machine model exported as TensorFlow Lite.

Options considered:
1. EC2 instance running a full Python server  
2. Containerized inference on ECS/Fargate  
3. Serverless inference using AWS Lambda with a TF Lite model  

## Decision
Inference runs entirely on AWS Lambda using a TensorFlow Lite model packaged with the function.  
API Gateway invokes the Lambda through a simple `/classify` endpoint.

All inference, storage, and logging occur **within a single AWS region** to meet data residency requirements.

## Rationale
- Pay-per-request matches variable traffic patterns  
- Lambda removes the need for managing servers or autoscaling groups  
- Cold start time is acceptable for a lightweight TF Lite model  
- Strong IAM boundary simplifies privacy guarantees  
- Lambda can strip EXIF metadata before writing images to S3  
- Fits the student's capstone constraints while maintaining auditability  

## Consequences
**Positive**
- Very low operational overhead and cost  
- Guarantees region isolation for inference, storage, and logs  
- Straightforward deployment and testing  
- Clean de-identification path (EXIF removed prior to S3 write)  
- Supports idempotent uploads using `request_id`-derived object keys  

**Negative**
- Cold starts introduce latency spikes  
- No GPU acceleration for larger future models  
- 250–500 MB Lambda package size limits future model complexity  
- Requires careful IAM scoping to prevent unauthorized S3/DynamoDB access  