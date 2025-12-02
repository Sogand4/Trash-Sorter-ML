# Red-bar: UI behavior for flagged responses

**Goal:** When `flagged = true` in the API response, the UI must *not* show a strong bin recommendation.

## Scenario

1. Mock API response:

```json
   {
     "label": "recycle",
     "confidence": 0.42,
     "flagged": true,
     "request_id": "test-ui-flagged",
     "processed_region": "ca-central-1",
     "timestamp": "2025-03-01T12:34:56Z"
   }
```
2. Render the frontend classify result component using this response.

3. Verify visually (or via a component test) that:

No bin (trash / recycle / compost) is highlighted as the recommended choice.

Fallback text is visible, for example:
“We’re not confident about this item. Please check your local waste signage.”

4. Result:

If a bin is highlighted when flagged = true, this red-bar test is considered FAILED and the change must be rolled back or the ethics ledger updated.

If only the fallback text is shown and no bin is recommended, this red-bar test passes.
