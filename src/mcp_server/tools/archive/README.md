# Archived Tools

This directory contains deprecated tools from the v2.x → v3.0.0 refactoring.

## Why Archived?

These tools have been replaced by consolidated versions in v3.0.0:

| Archived Tool | Replaced By | Reason |
|---------------|-------------|--------|
| task_orchestrate.py | plan_tasks.py | Merged with batch version |
| task_orchestrate_batch.py | plan_tasks.py | Merged with single version |
| agent_register.py | register_agents.py | Merged with batch version |
| agent_register_batch.py | register_agents.py | Merged with single version |
| get_agent_invocation.py | prepare_execution.py | Merged with metadata version |
| get_agent_metadata.py | prepare_execution.py | Merged with invocation version |
| spawn_agent.py | define_agent.py | Renamed for clarity |
| swarm_init.py | init_coordination.py | Renamed for clarity |
| invoke_agent.py | (removed) | Deprecated in v2.x |

## Date Archived

2025-10-11

## Can I Use These?

**NO** - These files are here for historical reference only. They are not imported or registered with the MCP server.

Use the new consolidated tools instead. See MIGRATION.md for upgrade guide.
