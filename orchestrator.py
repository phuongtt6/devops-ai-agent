"""
Primary Agent Orchestrator
Claude acts as the reasoning backbone, coordinating all sub-agents.
"""

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

import anthropic

from agents.env_agent import EnvAgent
from agents.dep_agent import DepAgent
from agents.rollback_agent import RollbackAgent
from core.log_parser import LogParser
from core.dependency_graph import DependencyGraph
from config.settings import Settings


@dataclass
class AnalysisResult:
    summary: str
    root_cause: str
    recommended_action: str
    confidence: float
    affected_services: list[str]
    rollback_triggered: bool = False


class AgentOrchestrator:
    """
    Primary orchestrator using Claude for long-chain reasoning across
    multiple specialized sub-agents.
    """

    SYSTEM_PROMPT = """You are an expert DevOps AI agent. Your job is to analyze CI/CD pipeline failures,
identify root causes through multi-service dependency tracing, and coordinate remediation actions.

When analyzing failures:
1. Parse logs carefully for error signatures
2. Trace failures through service dependency chains
3. Identify the exact breaking change or misconfiguration
4. Recommend precise remediation steps
5. Assess confidence level (0.0-1.0)

Always respond in valid JSON with keys: summary, root_cause, recommended_action, confidence, affected_services
"""

    def __init__(self, settings: Settings):
        self.settings = settings
        self.client = anthropic.Anthropic(api_key=settings.anthropic_api_key)
        self.log_parser = LogParser()
        self.dep_graph = DependencyGraph()
        self.env_agent = EnvAgent(settings)
        self.dep_agent = DepAgent(settings)
        self.rollback_agent = RollbackAgent(settings)

    async def analyze_failure(
        self, log_path: Path, service: Optional[str] = None
    ) -> AnalysisResult:
        """
        Full analysis pipeline:
        1. Parse log
        2. Build service context
        3. Run Claude reasoning
        4. Coordinate sub-agents
        5. Optionally trigger rollback
        """
        print("[1/5] Parsing pipeline log...")
        log_content = self.log_parser.parse(log_path)

        print("[2/5] Building dependency context...")
        dep_context = self.dep_graph.get_context(service)

        print("[3/5] Running environment checks...")
        env_status = await self.env_agent.check()

        print("[4/5] Resolving dependency state...")
        dep_status = await self.dep_agent.resolve(log_content.detected_deps)

        print("[5/5] Running Claude root cause analysis...")
        result = await self._run_claude_analysis(
            log_content=log_content.raw,
            dep_context=dep_context,
            env_status=env_status,
            dep_status=dep_status,
        )

        # Auto-rollback if confidence is high and issue is deployment-related
        if (
            result.confidence >= self.settings.rollback_threshold
            and "deployment" in result.root_cause.lower()
        ):
            print("[!] High-confidence deployment failure — triggering rollback...")
            await self.rollback_agent.execute(result.affected_services)
            result.rollback_triggered = True

        return result

    async def _run_claude_analysis(
        self, log_content: str, dep_context: dict, env_status: dict, dep_status: dict
    ) -> AnalysisResult:
        user_message = f"""
Analyze this CI/CD pipeline failure and provide root cause analysis.

## Pipeline Log
```
{log_content[:8000]}
```

## Service Dependency Context
{json.dumps(dep_context, indent=2)}

## Environment Status
{json.dumps(env_status, indent=2)}

## Dependency Resolution Status
{json.dumps(dep_status, indent=2)}

Respond ONLY with valid JSON.
"""
        response = self.client.messages.create(
            model=self.settings.model,
            max_tokens=2000,
            system=self.SYSTEM_PROMPT,
            messages=[{"role": "user", "content": user_message}],
        )

        raw = response.content[0].text.strip()
        data = json.loads(raw)

        return AnalysisResult(
            summary=data.get("summary", ""),
            root_cause=data.get("root_cause", ""),
            recommended_action=data.get("recommended_action", ""),
            confidence=float(data.get("confidence", 0.0)),
            affected_services=data.get("affected_services", []),
        )

    async def run(self, mode: str = "full"):
        """Run continuous orchestration loop."""
        print(f"[Orchestrator] Running in {mode} mode. Watching for failures...")
        log_dir = Path(self.settings.log_path)
        processed = set()

        import time
        while True:
            for log_file in log_dir.glob("*.log"):
                if log_file.name not in processed:
                    print(f"[Orchestrator] New log detected: {log_file.name}")
                    result = await self.analyze_failure(log_file)
                    print(f"[Orchestrator] Done. Root cause: {result.root_cause}")
                    processed.add(log_file.name)
            time.sleep(10)
