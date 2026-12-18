---
name: add-langgraph-agent
description: Create a LangGraph agent graph
---

# Add an agent graph
1. Read docs/08. 2. File ai/agents/graphs/<name>.py with State TypedDict + reducers, nodes (pure async functions), conditional edges, max_steps guard.
3. Compile with AsyncPostgresSaver checkpointer; thread_id = our thread uuid. 4. Inject llm/retriever/tools via config['configurable'], not state.
5. Stream via astream(stream_mode=['messages','updates']) and map to SSE events (docs/10).
6. Tests with FakeLLM: happy path, tool error, loop cap, resume from checkpoint. 7. Add trajectory eval. 8. Trace tags: tenant, thread, graph name.
