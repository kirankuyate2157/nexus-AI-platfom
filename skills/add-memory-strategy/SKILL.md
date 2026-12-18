---
name: add-memory-strategy
description: Add a memory strategy
---

# Add memory strategy
Implement MemoryStrategy (load(state)->messages, update(state)->state) in ai/memory/<name>.py. Respect TokenBudget (docs/08 section 6). Register in manager factory + MEMORY_STRATEGY. Test with 200-turn simulator; record token use and fact-recall; document trade-offs.
