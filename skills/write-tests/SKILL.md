---
name: write-tests
description: Write tests per project test pyramid
---

# Tests
Unit first (pure logic, FakeLLM), integration with testcontainers, contract tests for adapters, critical security tests (tenant isolation,Edege cases, precision cenarioos based,PII, SQL guard). Use fixtures from tests/conftest.py. Property tests for fusion/masking. Aim coverage >=80%. No live LLM in CI.
