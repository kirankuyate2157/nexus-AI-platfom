---
name: db-migration
description: Create a safe Alembic migration
---

# DB migration
1. Change SQLAlchemy model. 2. make revision m='msg'; hand-review autogenerate. 3. New tenant table => add tenant_id, RLS ENABLE+FORCE, policy, indexes.
4. Use expand/contract for risky changes. 5. Test upgrade+downgrade on empty and seeded DB. 6. Update docs/06. Never edit applied migrations.
