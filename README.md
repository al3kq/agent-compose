# Agent Compose

**Governance & Testing for Multi-Agent AI Systems** - Declarative budgets, policy guard-rails, and one-command integration tests for Docker-style agent workflows.

> _Agent Compose layers policy, cost controls, and a full testing harness on top of ordinary `compose.yaml` files. Point it at your existing spec (or write our superset YAML) and get automatic rate-limits, spend ceilings, and integration tests—without touching your agent code._

[![PyPI version](https://img.shields.io/pypi/v/agent-compose)](https://pypi.org/project/agent-compose)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

**Already using Docker's new `agents:` block?** Point `agent-compose` at the same file—no migration needed.

## Quick Start

```bash
# Clone and install
git clone https://github.com/yourusername/agent-compose
cd agent-compose
pip install -e .

# Set your OpenAI API key
export OPENAI_API_KEY="your-api-key-here"

# Deploy a multi-agent research workflow
agent-compose up examples/research-writer/agent-compose.yml

# Test the workflow
agent-compose test examples/research-writer/agent-compose.yml

# View logs
agent-compose logs researcher

# Cleanup
agent-compose down examples/research-writer/agent-compose.yml
```

## Before → After: Add governance to any agent workflow

```yaml
# docker-compose.yaml (vanilla Docker, works today)
services:
  researcher:
    image: openai/agent:latest
    environment:
      OPENAI_API_KEY: ${OPENAI_API_KEY}
    ...

# agent-compose.yaml (adds governance layer)
agents:
  researcher:
    runtime: generic
    model: gpt-3.5-turbo
    goal: "Research topics and gather information"
    channels:
      in: "research_requests"
      out: "research_results"
    permissions:
      tools: ["web_search"]
      egress_allow: ["api.openai.com"]
      max_tokens_per_min: 1000
      max_usd_per_hour: 5.0  # 🔒 Automatic spend caps
    restart: on-failure       # 🔄 Built-in reliability
```

The superset YAML adds cost controls, egress policies, and testing—without changing your agent code.

## Why Agent Compose?

| Pain today                       | Vanilla Docker     | **Agent Compose**            |
| -------------------------------- | ------------------ | ---------------------------- |
| Per-agent spend caps             | ❌                 | ✅ USD/hour + token ceilings |
| Declarative egress allow-lists   | ⚠️ manual iptables | ✅ YAML one-liner            |
| One-command integration tests    | ❌                 | ✅ `agent-compose test`      |
| Framework-agnostic runtimes      | Limited examples   | ✅ plug-in adapters          |
| Schema with VS Code autocomplete | ❌                 | ✅ JSON Schema               |
| Message flow testing             | ❌                 | ✅ Built-in workflow tests   |

### The problem: governance gap

Docker handles container orchestration perfectly, but AI agents need additional controls:

- **Cost runaway**: A buggy agent can burn through your OpenAI budget in minutes
- **Security boundaries**: Agents need controlled access to external APIs
- **Integration testing**: Multi-agent workflows are hard to test reliably
- **Framework lock-in**: Each AI framework has its own deployment story

## Architecture

```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   Researcher    │    │     Writer      │    │   Publisher     │
│   Container     │    │   Container     │    │   Container     │
│                 │    │                 │    │                 │
│ ┌─────────────┐ │    │ ┌─────────────┐ │    │ ┌─────────────┐ │
│ │   Runtime   │ │    │ │   Runtime   │ │    │ │   Runtime   │ │
│ │  (OpenAI)   │ │    │ │  (OpenAI)   │ │    │ │  (OpenAI)   │ │
│ └─────────────┘ │    │ └─────────────┘ │    │ └─────────────┘ │
└─────────┬───────┘    └─────────┬───────┘    └─────────┬───────┘
          │                      │                      │
          └──────────────────────┼──────────────────────┘
                                 │
                    ┌─────────────────┐
                    │  Redis Message  │
                    │      Bus        │
                    └─────────────────┘
```

## Core Commands

```bash
# Validate configuration
agent-compose validate config.yml

# Deploy agent system
agent-compose up config.yml

# Run workflow tests
agent-compose test config.yml

# View agent logs
agent-compose logs [agent-name]

# Stop system
agent-compose down config.yml
```

<details>
<summary>Configuration reference</summary>

### Agent definition

```yaml
agents:
  agent_name:
    runtime: generic # Runtime type (generic, crewai, langgraph)
    model: gpt-3.5-turbo # AI model to use
    goal: "Agent's objective" # What the agent should accomplish
    channels:
      in: "input_channel" # Redis channel to listen on
      out: "output_channel" # Redis channel to publish to
    permissions:
      tools: ["web_search"] # Available tools
      egress_allow: # Allowed external domains
        - "api.openai.com"
      max_tokens_per_min: 1000 # Rate limiting
      max_usd_per_hour: 10.0 # Cost controls
    depends_on: [other_agent] # Startup dependencies
```

### Available tools

- **web_search**: Real-time web search via OpenAI's built-in search capability
- More tools coming soon (database access, file operations, API calls)

</details>

<details>
<summary>Testing framework</summary>

Agent Compose includes a full testing framework:

```bash
# Run all tests
pytest

# Test specific workflow
agent-compose test examples/research-writer/agent-compose.yml --type simple_workflow

# Test with Docker containers (recommended)
agent-compose test examples/research-writer/agent-compose.yml --docker
```

</details>

<details>
<summary>Security & resource management</summary>

**Network isolation**: Agents run in isolated Docker networks with controlled egress via proxy.

**Resource limits**: Built-in CPU, memory, and cost controls prevent runaway resource usage.

**Egress control**: Explicit allow-lists for external API access.

**Cost management**: Per-agent token rate limiting and hourly spend limits.

</details>

## Examples

The `examples/` directory contains complete working examples:

- **research-writer**: Three-agent pipeline for research, writing, and publishing content
- **customer-support**: Four-agent customer service system with classification, knowledge retrieval, response generation, and quality checking

## Supported Runtimes

- **generic**: OpenAI API integration with web search, function calling
- **crewai**: CrewAI framework integration (planned)
- **langgraph**: LangGraph workflow support (planned)

## Requirements

- Python 3.8+
- Docker and Docker Compose
- OpenAI API key

## Installation

```bash
# From source
git clone https://github.com/yourusername/agent-compose
cd agent-compose
pip install -e .

# Or via pip (when published)
pip install agent-compose
```

## Contributing

1. Fork the repository
2. Create a feature branch
3. Add tests for new functionality
4. Run the test suite: `pytest`
5. Submit a pull request

## License

MIT License - see LICENSE file for details.

<details>
<summary>Why these design decisions?</summary>

**Docker-first architecture**: Container orchestration is a solved problem with 15+ years of best practices. Rather than reinvent orchestration, we apply proven patterns to AI agents.

**Redis message bus**: Provides reliable, asynchronous communication without tight coupling. Agents can be developed, deployed, and scaled independently.

**YAML configuration**: Familiar to anyone using Docker Compose, Kubernetes, or CI/CD systems. Human-readable, version-controllable, and IDE-friendly.

**Template-based generation**: Jinja2 templates convert agent configurations to Docker Compose files. This keeps the system transparent, debuggable, and extensible to other deployment targets.

**Framework agnostic**: Runtime adapters allow any AI framework (OpenAI, Anthropic, CrewAI, LangGraph) to plug into the same orchestration layer.

</details>

---

**Agent Compose makes multi-agent AI systems as easy to deploy as web applications.**
