# Customer Support Pipeline

This example demonstrates a multi-agent customer support system that processes inquiries through a quality-controlled pipeline.

## Architecture

```
Customer Inquiry → Classifier → Knowledge Retriever → Response Generator → Quality Checker → Approved Response
```

## Agents

1. **Classifier**: Categorizes incoming customer inquiries by type, urgency, and routing requirements
2. **Knowledge Retriever**: Searches internal knowledge base and web for relevant information
3. **Response Generator**: Creates helpful, accurate customer support responses
4. **Quality Checker**: Reviews responses for accuracy, tone, and completeness

## Quick Start

```bash
# Deploy the system
agent-compose up examples/customer-support/agent-compose.yml

# Test with a sample inquiry
agent-compose test examples/customer-support/agent-compose.yml

# View logs
agent-compose logs classifier
agent-compose logs knowledge_retriever
agent-compose logs response_generator
agent-compose logs quality_checker

# Cleanup
agent-compose down examples/customer-support/agent-compose.yml
```

## Message Flow

1. **customer_inquiries** → classifier → **classified_tickets**
2. **classified_tickets** → knowledge_retriever → **knowledge_results**
3. **knowledge_results** → response_generator → **draft_responses**
4. **draft_responses** → quality_checker → **approved_responses**

## Features

- **Automatic Classification**: Routes inquiries based on content analysis
- **Knowledge Integration**: Combines internal knowledge with web search
- **Quality Assurance**: Multi-layer review process
- **Cost Optimization**: Efficient model selection (GPT-3.5 for classification, GPT-4 for generation)
- **Scalability**: Independent scaling of each processing stage

## Resource Usage

- Total CPU: 1.6 cores
- Total Memory: 1.5GB
- Estimated Cost: ~$10/hour at full utilization
