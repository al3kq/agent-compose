# Agent Compose

**Docker Compose for AI Agents** - Orchestrate multi-agent AI systems with the simplicity of container workflows.

Agent Compose brings battle-tested container orchestration patterns to AI agent systems. Define your agent workflows in simple YAML files and deploy them as isolated, scalable containers.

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

## Example: Research & Writing Pipeline

```yaml
# agent-compose.yml
version: "0.1"
agents:
  researcher:
    runtime: generic
    model: gpt-4o-search-preview
    goal: "Research topics and gather information"
    channels:
      in: "research_requests"
      out: "research_results"
    permissions:
      tools: ["web_search"]
      max_usd_per_hour: 5.0

  writer:
    runtime: generic
    model: gpt-3.5-turbo
    goal: "Write articles based on research"
    channels:
      in: "research_results"
      out: "final_articles"
    depends_on: [researcher]
```

This creates a two-agent pipeline: the researcher agent performs web searches and gathers information, then passes results to the writer agent which creates comprehensive articles.

## Why Agent Compose?

### Problem: Multi-Agent Complexity

Building production multi-agent systems today requires:

- Custom orchestration code for agent coordination
- Ad-hoc solutions for inter-agent communication
- Manual resource management and scaling
- Complex deployment and monitoring setups

### Solution: Container-Native Architecture

Agent Compose applies proven container orchestration principles:

**Isolation**: Each agent runs in its own container with explicit resource limits and restart policies. Agent failures don't crash the entire system.

**Communication**: Redis pub/sub provides reliable, asynchronous message passing between agents. No tight coupling or direct API dependencies.

**Deployment**: Standard Docker tooling works everywhere - development, staging, production, and cloud environments.

**Observability**: Built-in health checks, logging, and message flow monitoring.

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

# Generate Docker Compose files (optional)
agent-compose generate config.yml

# Deploy agent system
agent-compose up config.yml

# Run workflow tests
agent-compose test config.yml

# View agent logs
agent-compose logs [agent-name]

# Stop system
agent-compose down config.yml
```

## Configuration

### Agent Definition

```yaml
agents:
  agent_name:
    runtime: generic # Runtime type (generic, crewai, langgraph)
    model: gpt-4 # AI model to use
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

### Available Tools

- **web_search**: Real-time web search via OpenAI's built-in search capability
- More tools coming soon (database access, file operations, API calls)

## Testing

Agent Compose includes a comprehensive testing framework:

```bash
# Run all tests
pytest

# Test specific workflow
agent-compose test examples/research-writer/agent-compose.yml --type simple_workflow

# Test with Docker containers (recommended)
agent-compose test examples/research-writer/agent-compose.yml --docker
```

## Security & Resource Management

**Network Isolation**: Agents run in isolated Docker networks with controlled egress via proxy.

**Resource Limits**: Built-in CPU, memory, and cost controls prevent runaway resource usage.

**Egress Control**: Explicit allow-lists for external API access.

**Cost Management**: Per-agent token rate limiting and hourly spend limits.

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

## Why These Design Decisions?

**Docker-First Architecture**: Container orchestration is a solved problem with 15+ years of best practices. Rather than reinvent orchestration, we apply proven patterns to AI agents.

**Redis Message Bus**: Provides reliable, asynchronous communication without tight coupling. Agents can be developed, deployed, and scaled independently.

**YAML Configuration**: Familiar to anyone using Docker Compose, Kubernetes, or CI/CD systems. Human-readable, version-controllable, and IDE-friendly.

**Template-Based Generation**: Jinja2 templates convert agent configurations to Docker Compose files. This keeps the system transparent, debuggable, and extensible to other deployment targets.

**Framework Agnostic**: Runtime adapters allow any AI framework (OpenAI, Anthropic, CrewAI, LangGraph) to plug into the same orchestration layer.

---

**Agent Compose makes multi-agent AI systems as easy to deploy as web applications.**
