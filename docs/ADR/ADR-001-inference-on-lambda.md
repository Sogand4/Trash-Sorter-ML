# ADR-001: Serverless Inference on AWS Lambda with TensorFlow Lite

## Status
Accepted

## Context
The system needs to perform image classification on demand with unpredictable traffic patterns. The solution must be inexpensive, simple to maintain, and capable of running a Teachable Machine model exported as TensorFlow Lite.

Options considered:
1. **EC2 instance running a full Python server**
2. **Containerized inference on ECS/Fargate**
3. **Serverless inference using AWS Lambda with a TF Lite model**

## Decision
We run inference entirely on AWS Lambda using a TensorFlow Lite model packaged with the function. API Gateway invokes the Lambda through a simple `/classify` endpoint.

## Rationale
- Pay-per-request matches the variable traffic pattern
- Lambda removes the need for managing servers or autoscaling groups
- Cold start time is acceptable because the TF Lite model is lightweight
- Simplifies deployment for a student capstone
- Strong built-in IAM isolation for privacy and region constraints

## Consequences
**Positive**
- Very low operational overhead and cost  
- Easy to deploy a full region-isolated stack  
- Simple runtime and clear auditability

**Negative**
- Cold starts introduce latency spikes  
- No GPU acceleration  
- 250–500 MB package size limit restricts future model size
