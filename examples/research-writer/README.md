# Research-Writer-Publisher Pipeline

This example demonstrates a complete content creation pipeline with three specialized agents working in sequence.

## Architecture

```
Research Request → Researcher → Writer → Publisher → Published Article
```

## Agents

1. **Researcher**: Uses web search to gather current information on any topic
2. **Writer**: Creates comprehensive articles based on research findings
3. **Publisher**: Reviews, formats, and optimizes articles with metadata and SEO

## Quick Start

```bash
# Deploy the system
agent-compose up examples/research-writer/agent-compose.yml

# Test the complete pipeline
agent-compose test examples/research-writer/agent-compose.yml --type simple_workflow

# View logs from each agent
agent-compose logs researcher
agent-compose logs writer
agent-compose logs publisher

# Cleanup
agent-compose down examples/research-writer/agent-compose.yml
```

## Message Flow

1. **research_requests** → researcher (web search) → **research_results**
2. **research_results** → writer (article creation) → **draft_articles**
3. **draft_articles** → publisher (formatting & SEO) → **published_articles**

## Features

- **Real-time Web Search**: Researcher uses OpenAI's built-in web search for current information
- **Quality Content**: Writer creates comprehensive, well-structured articles
- **Publication Ready**: Publisher adds metadata, SEO optimization, and final formatting
- **Cost Optimization**: Uses appropriate models for each task (GPT-4o-search for research, GPT-3.5 for writing, GPT-4 for publishing)

## Example Topics

Try these research requests:

```bash
# Technology trends
"Research the latest developments in artificial intelligence and machine learning"

# Industry analysis
"Analyze the current state of renewable energy adoption globally"

# Market research
"Research emerging trends in e-commerce and digital payments"
```

## Resource Usage

- Total CPU: 1.5 cores
- Total Memory: 1.5GB
- Estimated Cost: ~$10/hour at full utilization
