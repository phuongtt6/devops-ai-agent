# DevOps AI Agent Platform

An intelligent DevOps automation platform powered by Claude AI (multi-agent architecture) for small and mid-sized engineering teams.

## 🚀 Overview

Traditional CI/CD pipelines are difficult to configure, slow to debug, and completely lack intelligent failure analysis. This platform solves that by using Claude as a primary reasoning agent coordinating multiple specialized sub-agents.

## 🧠 Architecture

```
┌─────────────────────────────────────────────┐
│              Primary Agent (Claude)          │
│   - Parses pipeline logs                    │
│   - Identifies root causes                  │
│   - Orchestrates sub-agents                 │
└────────────┬────────────────────────────────┘
             │
   ┌─────────┼──────────┬──────────────┐
   ▼         ▼          ▼              ▼
EnvAgent  DepAgent  RollbackAgent  MonitorAgent
(env check) (deps)  (auto rollback) (anomaly detection)
```

## ✨ Features

- **Intelligent Log Analysis** — Claude parses CI/CD logs and pinpoints root causes across 12+ interdependent services
- **Multi-Agent Coordination** — Specialized agents for environment checking, dependency resolution, and automated rollbacks
- **Long-Chain Reasoning** — Traces failures through complex service dependency graphs
- **Proactive Monitoring** — Anomaly detection before incidents escalate
- **~70% faster incident response** compared to manual debugging

## 📦 Installation

```bash
git clone https://github.com/phuongtt6/devops-ai-agent.git
cd devops-ai-agent
pip install -r requirements.txt
cp config/config.example.yaml config/config.yaml
# Add your Anthropic API key to config.yaml
```

## ⚙️ Configuration

```yaml
# config/config.yaml
anthropic:
  api_key: "your-api-key-here"
  model: "claude-opus-4-5"

pipeline:
  log_path: "./logs"
  max_retries: 3
  rollback_threshold: 0.85

monitoring:
  interval_seconds: 30
  anomaly_sensitivity: 0.7
```

## 🖥️ Usage

```bash
# Analyze a failed pipeline log
python main.py analyze --log ./logs/build_failure.log

# Start monitoring agent
python main.py monitor --interval 30

# Run full agent orchestration
python main.py run --mode full
```

## 🗂️ Project Structure

```
devops-ai-agent/
├── main.py                  # Entry point
├── core/
│   ├── orchestrator.py      # Primary agent orchestrator
│   ├── log_parser.py        # Log ingestion & preprocessing
│   └── dependency_graph.py  # Service dependency mapping
├── agents/
│   ├── env_agent.py         # Environment checking agent
│   ├── dep_agent.py         # Dependency resolution agent
│   ├── rollback_agent.py    # Automated rollback agent
│   └── monitor_agent.py     # Proactive monitoring agent
├── config/
│   ├── config.example.yaml
│   └── settings.py
├── tests/
│   ├── test_orchestrator.py
│   └── test_agents.py
└── .github/
    └── workflows/
        └── ci.yml
```

## 📊 Results

| Metric | Before | After |
|--------|--------|-------|
| Incident response time | ~4 hours | ~72 minutes |
| Manual debugging effort | High | Significantly reduced |
| Anomaly detection | Reactive | Proactive |
| Daily token consumption | — | 3–5M tokens/day |

## 🤝 Contributing

Pull requests are welcome. For major changes, please open an issue first.

## 📄 License

MIT
