---
name: add-guardrail
description: Add a guardrail stage (PII, injection, moderation)
---

# Add guardrail
Implement Guardrail protocol (async check(ctx)->GuardrailResult). Place in ai/guardrails/<area>/. Register in pipeline order + per-tenant config. Never log raw PII. Add positive/negative tests and false-positive measurement. Document in docs/09.
