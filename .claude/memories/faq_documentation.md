# FAQ Documentation Memory

## Overview

This memory documents the FAQ section added to README.md, including structure, questions addressed, and user feedback patterns to watch for.

## FAQ Structure

The FAQ is organized into three main sections:

### 1. General Questions (4 questions)
Focus: Core conceptual understanding of invoke_agent vs Task tool

- **invoke_agent vs Task tool**: Clarifies the fundamental distinction using a phone book metaphor
- **Do I need invoke_agent**: Shows that it's optional for simple workflows
- **Why doesn't invoke_agent execute**: Explains the Single Responsibility Principle design
- **How to actually run an agent**: Provides two concrete execution patterns

### 2. Tool-Specific Questions (3 questions)
Focus: Practical details about tool behavior and return values

- **spawn_agent return value**: What the tool returns
- **list_agents return value**: Two modes with different detail levels
- **invoke_agent prerequisites**: Requires spawned agent files

### 3. Troubleshooting (3 questions)
Focus: Common user mistakes and debugging guidance

- **invoke_agent appears to do nothing**: Metadata vs execution confusion
- **Where to see execution logs**: MCP server logs vs Claude Code logs
- **Using tools outside Claude Code**: Portability and limitations

## Questions Addressed

### Primary User Confusion Point
**invoke_agent doesn't execute agents** - This is the most critical misconception to address. Users expect invoke_agent to actually run their agents, but it only returns metadata. The FAQ addresses this in multiple ways:

1. Direct comparison (Q1: invoke_agent vs Task tool)
2. Design rationale (Q3: Why doesn't invoke_agent execute)
3. Troubleshooting (Q7: I called invoke_agent but nothing happened)

### Secondary Confusion Points

1. **When to use invoke_agent**: Users might think it's required when it's actually optional
2. **Return value expectations**: What data comes back from each tool
3. **Log location**: Where to look for execution output
4. **Portability**: What works outside Claude Code

## User Feedback Patterns to Monitor

### Indicators of Continued Confusion

If users still express these issues after reading the FAQ, the documentation needs improvement:

1. **"invoke_agent isn't working"** → They're expecting execution, not metadata
2. **"How do I run the agent after invoking it?"** → Task tool usage unclear
3. **"I don't see any output from my agent"** → Looking in wrong logs
4. **"Do I need to call invoke_agent first?"** → Optional nature unclear

### Success Indicators

Users should be able to:

1. Choose between direct Task execution and invoke_agent + Task patterns
2. Understand when invoke_agent adds value (discovery, orchestration)
3. Debug by checking correct log locations
4. Read return values correctly

### Common User Journeys

**Journey 1: Simple Single-Agent Use**
- User reads Quick Start
- Spawns one agent with spawn_agent
- Uses Task tool directly (FAQ Q2 shows this is fine)
- Never needs invoke_agent

**Journey 2: Multi-Agent Orchestration**
- User wants to build complex workflows
- Uses list_agents to discover available agents (FAQ Q5)
- Uses invoke_agent to get metadata for decision-making (FAQ Q2)
- Uses Task tool for actual execution (FAQ Q4)

**Journey 3: Troubleshooting**
- User calls invoke_agent, sees no execution
- Reads FAQ Q7: "I called invoke_agent but nothing happened"
- Realizes they need Task tool for execution
- Successfully runs agent with Task tool

## Evolution Considerations

### Potential Future FAQ Entries

As the project grows, watch for these emerging questions:

1. **Performance**: "How many agents can I spawn?" / "What's the overhead?"
2. **State Management**: "How do agents share data?" / "Can agents communicate?"
3. **Error Handling**: "What happens if an agent fails?" / "How to retry?"
4. **Advanced Patterns**: "How to chain agents?" / "Can agents spawn other agents?"

### FAQ Maintenance Strategy

1. **Monitor Issues**: Track GitHub issues for recurring questions
2. **User Testing**: Watch for Claude Code user confusion patterns
3. **Update Frequency**: Review FAQ quarterly or when major features added
4. **Link to FAQ**: Reference from error messages where appropriate

## Writing Style Guidelines (for future FAQ updates)

### Do's
- Use concrete code examples for every answer
- Start with simple answer, then elaborate
- Use metaphors for complex concepts (phone book metaphor worked well)
- Show multiple approaches when available
- Link concepts between questions

### Don'ts
- Avoid jargon without explanation
- Don't assume prior MCP knowledge
- Don't make users read multiple questions to get one answer
- Don't use defensive language ("This isn't...", "Not just...")

### Example Pattern (successful)
```
Q: Clear, user-focused question?

A: Direct answer in one sentence.

[Code example showing the concept]

Additional context explaining why/when:
- Bullet point 1
- Bullet point 2
- Bullet point 3
```

## Related Documentation

- **README.md lines 551-548**: FAQ section location
- **README.md lines 367-446**: Agent Execution Flow section (complements FAQ)
- **README.md lines 218-253**: invoke_agent tool documentation
- **README.md lines 257-314**: list_agents tool documentation

## Metrics to Track

1. **FAQ Reference Rate**: How often users cite FAQ in issues/discussions
2. **Question Resolution**: % of user questions answered by existing FAQ
3. **FAQ Expansion**: New questions added based on user feedback
4. **Documentation Improvement**: FAQ questions that suggest README unclear sections

## Memory Size

Approximately 3.8 KB - suitable for agent context without overwhelming token budget.

---

**Last Updated**: 2025-10-10  
**Maintainer**: claude-tools-mcp project  
**Review Cycle**: Quarterly or with major feature releases
