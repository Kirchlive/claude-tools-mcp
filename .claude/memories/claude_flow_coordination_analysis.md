# Claude-Flow MCP Coordination Patterns Analysis

## Executive Summary

Claude-flow implements a sophisticated MCP-based agent coordination system with three key architectural layers:

1. **AgentTracker** - In-memory real-time state tracking
2. **Specialized Manager Classes** - Domain-specific coordination logic (DAA, Workflow, Performance)
3. **Shared Memory Store** - Persistent coordination state across sessions

This analysis extracts proven patterns for implementing claude-tools-mcp's agent orchestration system.

---

## 1. Core Architecture Patterns

### 1.1 Three-Layer State Management

Claude-flow uses a sophisticated three-tier approach:

```javascript
// Layer 1: In-Memory Tracker (Real-time, volatile)
class AgentTracker {
  constructor() {
    this.agents = new Map();      // Active agent instances
    this.swarms = new Map();       // Swarm configurations
    this.tasks = new Map();        // Task execution state
  }

  trackAgent(agentId, agentData) {
    this.agents.set(agentId, {
      ...agentData,
      createdAt: new Date().toISOString(),
      lastActive: new Date().toISOString(),
    });
  }
}

// Layer 2: Persistent Memory Store (Cross-session)
await this.memoryStore.store(`agent:${swarmId}:${agentId}`, JSON.stringify(agentData), {
  namespace: 'agents',
  metadata: { type: 'agent_data', swarmId: swarmId, sessionId: this.sessionId }
});

// Layer 3: Global Singleton Access
if (typeof global !== 'undefined') {
  global.agentTracker = tracker;
}
```

**Key Insight**: AgentTracker provides fast in-memory access, while memoryStore ensures persistence. Check tracker first, fall back to memoryStore.

### 1.2 Hierarchical Namespace Strategy

```javascript
// System-level coordination
namespace: 'system'
key: 'active_swarm'

// Entity-scoped storage
namespace: 'swarms'
key: `swarm:${swarmId}`

namespace: 'agents'
key: `agent:${swarmId}:${agentId}`

namespace: 'tasks'
key: `task:${swarmId}:${taskId}`
```

**Pattern**: `{entity}:{parent_id}:{entity_id}` for hierarchical relationships.

---

## 2. Agent Coordination Patterns

### 2.1 Agent Spawning Flow

```javascript
// 1. Generate unique ID
const agentId = `agent_${Date.now()}_${Math.random().toString(36).substr(2, 6)}`;

// 2. Create agent data structure
const agentData = {
  id: agentId,
  swarmId: args.swarmId || (await this.getActiveSwarmId()),
  name: args.name || `${type}-${Date.now()}`,
  type: type,
  status: 'active',
  capabilities: JSON.stringify(args.capabilities || []),
  metadata: JSON.stringify({
    sessionId: this.sessionId,
    createdBy: 'mcp-server',
    spawnedAt: new Date().toISOString(),
  })
};

// 3. Persist to memory store
await this.memoryStore.store(
  `agent:${swarmId}:${agentId}`,
  JSON.stringify(agentData),
  { namespace: 'agents', metadata: { type: 'agent_data', swarmId, sessionId } }
);

// 4. Track in real-time tracker
if (global.agentTracker) {
  global.agentTracker.trackAgent(agentId, agentData);
}

// 5. Update parent swarm counts
if (agentData.swarmId && this.swarms.has(agentData.swarmId)) {
  const swarm = this.swarms.get(agentData.swarmId);
  swarm.agentCount = (swarm.agentCount || 0) + 1;
  swarm.activeAgents = (swarm.activeAgents || 0) + 1;
}
```

**Key Pattern**: Always track in BOTH memory store (persistence) AND tracker (real-time). Update parent aggregates immediately.

### 2.2 Capability-Based Agent Matching

```javascript
// From daa-tools.js - Capability Matching System
daa_capability_match(args) {
  const requirements = args.task_requirements || [];
  const matches = [];

  // Check all available agents
  const agentsToCheck = availableAgents.length > 0
    ? availableAgents.map(id => this.agents.get(id)).filter(Boolean)
    : Array.from(this.agents.values());

  for (const agent of agentsToCheck) {
    if (agent.status !== 'active') continue;

    // Calculate capability match score
    const score = this.calculateCapabilityScore(agent.capabilities, requirements);
    if (score > 0) {
      matches.push({
        agentId: agent.id,
        score: score,
        capabilities: agent.capabilities,
        matchedRequirements: agent.capabilities.filter(cap =>
          requirements.some(req => this.matchCapability(cap, req))
        ),
      });
    }
  }

  // Sort by score descending
  matches.sort((a, b) => b.score - a.score);

  return {
    success: true,
    matches: matches,
    bestMatch: matches[0] || null
  };
}

calculateCapabilityScore(agentCaps, requirements) {
  let matches = 0;
  for (const req of requirements) {
    if (agentCaps.some(cap => this.matchCapability(cap, req))) {
      matches++;
    }
  }
  return requirements.length > 0 ? (matches / requirements.length) : 0;
}
```

**Application**: Use this for `invoke_agent` tool - match task requirements to agent capabilities before delegation.

### 2.3 Task Orchestration Pattern

```javascript
// From mcp-server.js - Task Orchestration
const taskId = `task_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`;

// 1. Track in AgentTracker immediately
if (global.agentTracker) {
  global.agentTracker.trackTask(taskId, {
    task: args.task,
    strategy: args.strategy || 'parallel',
    priority: args.priority || 'medium',
    status: 'pending',
    swarmId: args.swarmId,
  });
}

// 2. Store in memory for persistence
const taskData = {
  id: taskId,
  swarmId: swarmIdForTask,
  description: args.task,
  priority: args.priority || 'medium',
  strategy: args.strategy || 'auto',
  status: 'pending',
  dependencies: JSON.stringify(args.dependencies || []),
  assignedAgents: JSON.stringify([]),
  metadata: JSON.stringify({
    sessionId: this.sessionId,
    createdBy: 'mcp-server',
    orchestratedAt: new Date().toISOString(),
  })
};

await this.memoryStore.store(
  `task:${swarmIdForTask}:${taskId}`,
  JSON.stringify(taskData),
  { namespace: 'tasks', metadata: { type: 'task_data', swarmId: swarmIdForTask } }
);

// 3. Update swarm task counts
if (taskData.swarmId && this.swarms.has(taskData.swarmId)) {
  const swarm = this.swarms.get(taskData.swarmId);
  swarm.taskCount = (swarm.taskCount || 0) + 1;
  swarm.pendingTasks = (swarm.pendingTasks || 0) + 1;
}
```

---

## 3. Inter-Agent Communication Patterns

### 3.1 DAA Communication System

```javascript
// From daa-tools.js
daa_communication(args) {
  const from = args.from;
  const to = args.to;
  const message = args.message;

  const messageId = `msg_${Date.now()}_${Math.random().toString(36).substr(2, 6)}`;
  const communication = {
    id: messageId,
    from: from,
    to: to,
    message: message,
    timestamp: new Date().toISOString(),
    delivered: false,
  };

  // Validate sender and receiver exist
  const sender = this.agents.get(from);
  const receiver = this.agents.get(to);

  if (!sender || !receiver) {
    return { success: false, error: 'Agent not found' };
  }

  // Store communication
  this.communications.set(messageId, communication);

  // Update delivery status
  communication.delivered = true;
  communication.deliveredAt = new Date().toISOString();

  // Update agent activity timestamps
  sender.lastActivity = new Date().toISOString();
  receiver.lastActivity = new Date().toISOString();

  return { success: true, messageId, delivered: true };
}
```

**Pattern**: Message-passing with delivery confirmation and activity tracking.

### 3.2 Consensus Mechanism

```javascript
// From daa-tools.js - Multi-Agent Consensus
daa_consensus(args) {
  const agents = args.agents || [];
  const proposal = args.proposal || {};

  const consensusId = `consensus_${Date.now()}_${Math.random().toString(36).substr(2, 6)}`;
  const votes = new Map();

  // Collect votes from each agent
  for (const agentId of agents) {
    const agent = this.agents.get(agentId);
    if (agent && agent.status === 'active') {
      const vote = this.evaluateProposal(agent, proposal); // Implementation-specific
      votes.set(agentId, vote);
    }
  }

  const totalVotes = votes.size;
  const approvals = Array.from(votes.values()).filter(v => v).length;
  const approved = approvals > totalVotes / 2;

  return {
    success: true,
    consensusId,
    approved,
    votes: Object.fromEntries(votes),
    summary: {
      total: totalVotes,
      approvals,
      rejections: totalVotes - approvals,
      approvalRate: totalVotes > 0 ? (approvals / totalVotes) : 0,
    }
  };
}
```

**Use Case**: For critical decisions requiring multi-agent agreement.

---

## 4. Workflow Coordination Patterns

### 4.1 Workflow Creation & Execution

```javascript
// From workflow-tools.js
class WorkflowManager {
  workflow_create(args) {
    const workflowId = `workflow_${Date.now()}_${Math.random().toString(36).substr(2, 6)}`;
    const workflow = {
      id: workflowId,
      name: args.name,
      steps: args.steps || [],
      triggers: args.triggers || [],
      created: new Date().toISOString(),
      status: 'active',
      executions: 0,
    };

    this.workflows.set(workflowId, workflow);
    return { success: true, workflowId, workflow };
  }

  workflow_execute(args) {
    const workflow = this.workflows.get(args.workflowId);
    if (!workflow) {
      return { success: false, error: 'Workflow not found' };
    }

    const executionId = `exec_${Date.now()}_${Math.random().toString(36).substr(2, 6)}`;
    const execution = {
      id: executionId,
      workflowId: args.workflowId,
      params: args.params || {},
      status: 'running',
      startTime: new Date().toISOString(),
      completedSteps: [],
      currentStep: 0,
    };

    this.executions.set(executionId, execution);
    workflow.executions++;

    // Simulate async execution
    this.executeWorkflowSteps(execution, workflow);

    return { success: true, executionId, status: 'running' };
  }
}
```

### 4.2 Parallel Task Execution

```javascript
// From workflow-tools.js
parallel_execute(args) {
  const tasks = args.tasks || [];
  const jobId = `parallel_${Date.now()}_${Math.random().toString(36).substr(2, 6)}`;

  const job = {
    id: jobId,
    tasks: tasks.map((task, index) => ({
      id: `task_${index}`,
      ...task,
      status: 'pending',
    })),
    status: 'running',
    startTime: new Date().toISOString(),
    completedTasks: 0,
    totalTasks: tasks.length,
  };

  this.parallelTasks.set(jobId, job);

  // Execute all tasks in parallel
  job.tasks.forEach((task, index) => {
    this.executeTask(task).then(() => {
      task.status = 'completed';
      task.completedAt = new Date().toISOString();
      job.completedTasks++;

      if (job.completedTasks === job.totalTasks) {
        job.status = 'completed';
        job.endTime = new Date().toISOString();
      }
    });
  });

  return { success: true, jobId, taskCount: tasks.length, status: 'running' };
}
```

---

## 5. Memory & Persistence Patterns

### 5.1 Unified Memory Tool Pattern

```javascript
// Single tool handles all memory operations
async handleMemoryUsage(args) {
  switch (args.action) {
    case 'store':
      const result = await this.memoryStore.store(args.key, args.value, {
        namespace: args.namespace || 'default',
        ttl: args.ttl,
        metadata: {
          sessionId: this.sessionId,
          storedBy: 'mcp-server',
          type: args.type || 'knowledge',
        }
      });
      return { success: true, action: 'store', key: args.key, id: result.id };

    case 'retrieve':
      const value = await this.memoryStore.retrieve(args.key, {
        namespace: args.namespace || 'default',
      });
      return { success: true, action: 'retrieve', value, found: value !== null };

    case 'list':
      const entries = await this.memoryStore.list({
        namespace: args.namespace || 'default',
        limit: 100,
      });
      return { success: true, entries, count: entries.length };

    case 'search':
      const results = await this.memoryStore.search(args.pattern, {
        namespace: args.namespace || 'default',
        limit: 50,
      });
      return { success: true, results, count: results.length };

    case 'delete':
      const deleted = await this.memoryStore.delete(args.key, {
        namespace: args.namespace || 'default',
      });
      return { success: true, deleted };
  }
}
```

**Key Insight**: Single memory_usage tool with action parameter is cleaner than separate tools.

### 5.2 Fallback Strategy Pattern

```javascript
// Always check tracker first (fast), then memory store (persistent)
case 'agent_list':
  // Layer 1: Check in-memory tracker first
  if (global.agentTracker) {
    const swarmId = args.swarmId || (await this.getActiveSwarmId());
    const trackedAgents = global.agentTracker.getAgents(swarmId);

    if (trackedAgents.length > 0) {
      return { success: true, agents: trackedAgents };
    }
  }

  // Layer 2: Fall back to memory store
  if (this.memoryStore) {
    const swarmId = args.swarmId || (await this.getActiveSwarmId());
    const agentsData = await this.memoryStore.list({
      namespace: 'agents',
      limit: 100,
    });

    const swarmAgents = agentsData
      .filter(entry => entry.key.startsWith(`agent:${swarmId}:`))
      .map(entry => JSON.parse(entry.value));

    return { success: true, agents: swarmAgents };
  }

  // Layer 3: Mock fallback for development
  return { success: true, agents: mockAgents };
```

---

## 6. Tool Design Best Practices

### 6.1 Tool Naming Convention

```javascript
// Pattern: {domain}_{action}
'swarm_init'           // Swarm domain, init action
'agent_spawn'          // Agent domain, spawn action
'daa_capability_match' // DAA domain, capability_match action
'memory_usage'         // Memory domain, usage action (multi-action)
'workflow_create'      // Workflow domain, create action
```

### 6.2 Input Schema Patterns

```javascript
// Enum for constrained values
{
  topology: {
    type: 'string',
    enum: ['hierarchical', 'mesh', 'ring', 'star']
  }
}

// Optional with defaults
{
  strategy: {
    type: 'string',
    default: 'auto'
  }
}

// Required fields
{
  properties: { ... },
  required: ['type', 'name']
}

// Flexible action-based tools
{
  action: {
    type: 'string',
    enum: ['store', 'retrieve', 'list', 'delete', 'search']
  },
  key: { type: 'string' },
  value: { type: 'string' }
}
```

### 6.3 Response Structure Pattern

```javascript
// Always include:
return {
  success: true,              // Boolean status
  [entityType + 'Id']: id,   // Entity ID (agentId, taskId, etc.)
  ...relevantData,           // Core data
  timestamp: new Date().toISOString(), // ISO timestamp
};

// For errors:
return {
  success: false,
  error: 'Descriptive error message',
  timestamp: new Date().toISOString(),
};
```

---

## 7. Integration with Claude Code Task Tool

### 7.1 Coordination → Execution Handoff

```javascript
// MCP Tools handle coordination ONLY
// They prepare data structures and track state
// Actual work delegation happens via Claude Code's Task tool

// Example Flow:
// 1. MCP: agent_spawn creates agent definition
// 2. MCP: task_orchestrate assigns task to agent
// 3. MCP: Returns task assignment data to Claude
// 4. Claude: Uses Task tool to actually delegate work to agent
// 5. Agent: Executes using its own tools (Read, Write, Bash, etc.)
// 6. MCP: task_results stores/retrieves completion data
```

**Critical**: MCP tools are for COORDINATION, not execution. They don't call other MCP tools or agents directly.

### 7.2 State Update Pattern

```javascript
// Track task results
storeTaskResult(taskId, result) {
  if (this.tasks.has(taskId)) {
    const task = this.tasks.get(taskId);
    task.result = result;
    task.completedAt = new Date().toISOString();
    this.updateTaskStatus(taskId, 'completed');
    return true;
  }

  // Store even if not tracked (resilience)
  this.tasks.set(taskId, {
    id: taskId,
    result: result,
    status: 'completed',
    completedAt: new Date().toISOString(),
  });
  return true;
}

// Update with cascade effects
updateTaskStatus(taskId, status) {
  const task = this.tasks.get(taskId);
  const oldStatus = task.status;
  task.status = status;

  // Update parent swarm counts
  if (task.swarmId && this.swarms.has(task.swarmId)) {
    const swarm = this.swarms.get(task.swarmId);

    if (oldStatus === 'pending' && status !== 'pending') {
      swarm.pendingTasks = Math.max(0, (swarm.pendingTasks || 0) - 1);
    }
    if (status === 'completed' && oldStatus !== 'completed') {
      swarm.completedTasks = (swarm.completedTasks || 0) + 1;
    }
  }
}
```

---

## 8. Recommendations for claude-tools-mcp

### 8.1 Tool Set Design

**Phase 1 - Core Coordination:**
```
spawn_agent(name, description, system_prompt, tools, model)
invoke_agent(agent_id, task_description, context)
list_agents(filter?)
agent_status(agent_id)
```

**Phase 2 - Advanced Coordination:**
```
capability_match(requirements, available_agents?)
agent_communicate(from_id, to_id, message)
workflow_create(name, steps)
workflow_execute(workflow_id, params)
```

**Phase 3 - State Management:**
```
memory_operation(action, key, value?, namespace?, ttl?)
  - actions: store, retrieve, list, search, delete
task_orchestrate(description, strategy, assigned_agents)
task_status(task_id)
task_results(task_id)
```

### 8.2 State Management Strategy

```python
# Python equivalent of claude-flow pattern
class AgentTracker:
    def __init__(self):
        self.agents: Dict[str, AgentData] = {}
        self.tasks: Dict[str, TaskData] = {}

    def track_agent(self, agent_id: str, data: AgentData):
        self.agents[agent_id] = {
            **data,
            'created_at': datetime.now().isoformat(),
            'last_active': datetime.now().isoformat()
        }

# Use FastMCP's Context for coordination
@mcp.tool()
async def spawn_agent(
    name: str,
    description: str,
    system_prompt: str,
    tools: List[str] = None,
    model: str = "sonnet",
    ctx: Context = None
) -> dict:
    agent_id = f"agent_{int(time.time())}_{secrets.token_hex(3)}"

    # Create agent file in .claude/agents/
    agent_path = Path(".claude/agents") / f"{name}.md"
    agent_path.write_text(f"""---
name: {name}
description: {description}
tools: {', '.join(tools or ['Read', 'Write', 'Edit', 'Bash'])}
model: {model}
---

{system_prompt}
""")

    # Track in global singleton
    agent_tracker.track_agent(agent_id, {
        'name': name,
        'path': str(agent_path),
        'status': 'spawned'
    })

    await ctx.info(f"Agent '{name}' spawned successfully")

    return {
        'success': True,
        'agent_id': agent_id,
        'path': str(agent_path),
        'status': 'spawned'
    }
```

### 8.3 Critical Patterns to Implement

1. **Dual-layer state** (in-memory tracker + persistent store)
2. **Hierarchical namespacing** (`entity:parent:child`)
3. **Capability-based matching** for intelligent agent selection
4. **Cascade updates** (child state changes update parent counts)
5. **Fallback strategy** (tracker → store → mock)
6. **Unified memory tool** (action-based, not separate tools)
7. **Coordination-only MCP** (no direct execution)

---

## 9. Key Takeaways

1. **Separation of Concerns**: MCP tools coordinate, Claude Code Task tool executes
2. **Multiple State Layers**: Fast in-memory + persistent storage + singleton access
3. **Hierarchical Keys**: `{type}:{parent}:{entity}` pattern for relationships
4. **Capability Matching**: Score-based agent selection for intelligent delegation
5. **Cascade Updates**: Child state changes automatically update parent aggregates
6. **Resilient Fallbacks**: Always check tracker → store → mock
7. **Tool Consolidation**: Use action-based tools (memory_usage) over proliferation
8. **Metadata Rich**: Every entity has sessionId, timestamps, type for debugging

This architecture enables scalable, fault-tolerant agent coordination while maintaining clean separation between coordination (MCP) and execution (Claude Code).
