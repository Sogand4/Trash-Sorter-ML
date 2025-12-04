## AI Collaboration Log

Using ChatGPT 5.1

| Date | Prompt Summary | AI Output Summary | Decision | Notes |
|------|----------------|------------------|----------|-------|
| Nov 29 | Asked how to package Python dependencies for Lambda | Provided Linux build steps; recommended using `tflite_runtime` wheels | **Keep** | Adjusted instructions to match Windows + WSL constraints. |
| Nov 30 | Asked for reliability template (Clause→Control→Test) | Provided a coherent template based on Project 3 | **Modify** | Shortened wording and adapted to Trash Sorter context. |
| Dec 1 | Asked how to write cost model | Provided detailed idle/surge cost model and backpressure ideas | **Keep** | Integrated most content into Cost & Operability file. |
| Dec 1 | Asked for demo suite design | AI proposed folder-based image validation framework | **Keep** | Implemented it with minor path changes (`tests/images_*`). |
| Dec 1 | Asked how to structure deletion policy for low-confidence images | AI suggested 24-hour TTL for flagged images only | **Discard** | We instead applied a uniform 30-day TTL to all images for simplicity and fairness. |
| Dec 2 | Asked how to design idempotent hashing scheme | Proposed SHA-256 over EXIF-stripped bytes | **Keep** | Adopted exact approach for S3 and DynamoDB keys. |
| Dec 2 | Asked for deploy script | AI generated full `deploy_backend.sh` with IAM + S3 + Dynamo | **Modify** | Added Windows-safe zip fallback using Python. |
| Dec 3 | Asked to create smoke test | Provided shell script using base64 + curl | **Modify** | Added Windows compatibility. |
| Dec 3 | Asked about adding timeout-based degraded mode | Provided AbortController + fallback copy design | **Keep** | Implemented degraded-mode UI behavior. |
| Dec 3 | Asked for help diagnosing Lambda import errors | AI explained missing Pillow and packaging issues | **Keep** | Fixed packaging and rebuilt Lambda zip. |
| Dec 3 | Asked how to auto-load `.env` in Python | Suggested lightweight loader | **Keep** | Added simplified loader to demo suite. |
| Dec 3 | Asked about runbook vs DR runbook difference | Provided explanation and examples for both | **Keep** | Included separate DR and incident response runbooks. |
| Dec 3 | Asked to finalize README sections | Provided smoke/demosuite sections and formatting | **Keep** | Included directly in repo. |
| Dec 4 | Asked how to structure additional reliability tests | Provided pytest templates for idempotency and metadata stability | **Keep** | Integrated working E2E tests; documentation-only tests left red. |
| Dec 4 | Asked how to cleanly log request IDs | Provided structured logging pattern | **Keep** | Implemented hashed ID logging in Lambda. |
| Dec 4 | Asked whether EXIF stripping should be mandatory | Confirmed it improves privacy and stabilizes hashing | **Keep** | Added permanent EXIF removal step in handler. |
| Dec 4 | Asked how to strip EXIF reliably | Provided Pillow-based EXIF removal snippet | **Keep** | Added to Lambda before hashing to stabilize IDs. |
| Dec 4 | Asked how to handle browser-side `.env` | Explained why `.env` cannot be read by frontend and suggested build-time injection | **Discard** | Kept inline endpoint constant for simplicity. |
| Dec 4 | Asked whether automatic threshold tuning is advisable | Suggested avoiding dynamic thresholds for auditability | **Discard** | Stuck with fixed threshold per region for safety. |

