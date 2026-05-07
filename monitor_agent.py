"""
Monitor Agent
Proactive anomaly detection — surfaces issues before they become incidents.
"""

import asyncio
import json
import time
from collections import deque
from datetime import datetime
from typing import Any

import anthropic

from config.settings import Settings


class MonitorAgent:
    """
    Continuously monitors service metrics and logs,
    using Claude to detect anomalies and predict failures.
    """

    SYSTEM_PROMPT = """You are a proactive DevOps monitoring agent. 
Analyze the provided metrics snapshot and identify:
1. Anomalies that deviate significantly from baseline
2. Trends that may lead to failures within the next 30 minutes
3. Specific services at risk

Respond ONLY with valid JSON with keys: anomalies (list), at_risk_services (list), severity (low/medium/high/critical), summary (string)
"""

    def __init__(self, settings: Settings, interval: int = 30):
        self.settings = settings
        self.interval = interval
        self.client = anthropic.Anthropic(api_key=settings.anthropic_api_key)
        self.metrics_history: deque = deque(maxlen=20)  # rolling window

    async def run_forever(self):
        print(f"[MonitorAgent] Started. Checking every {self.interval}s...")
        while True:
            try:
                snapshot = await self._collect_metrics()
                self.metrics_history.append(snapshot)

                if len(self.metrics_history) >= 3:
                    result = await self._analyze_with_claude()
                    self._handle_result(result)
                else:
                    print(f"[MonitorAgent] Collecting baseline... ({len(self.metrics_history)}/3)")

            except Exception as e:
                print(f"[MonitorAgent] Error during check: {e}")

            await asyncio.sleep(self.interval)

    async def _collect_metrics(self) -> dict[str, Any]:
        """Collect current system metrics snapshot."""
        import psutil

        try:
            cpu = psutil.cpu_percent(interval=1)
            mem = psutil.virtual_memory()
            disk = psutil.disk_usage("/")

            return {
                "timestamp": datetime.utcnow().isoformat(),
                "cpu_pct": cpu,
                "mem_pct": mem.percent,
                "mem_available_gb": round(mem.available / 1e9, 2),
                "disk_pct": disk.percent,
                "disk_free_gb": round(disk.free / 1e9, 2),
            }
        except ImportError:
            # psutil not installed — return mock data
            return {
                "timestamp": datetime.utcnow().isoformat(),
                "cpu_pct": 45.0,
                "mem_pct": 62.0,
                "mem_available_gb": 3.2,
                "disk_pct": 71.0,
                "disk_free_gb": 28.5,
                "note": "psutil not installed; using mock metrics",
            }

    async def _analyze_with_claude(self) -> dict[str, Any]:
        history_list = list(self.metrics_history)
        message = f"""
Analyze this metrics history for anomalies and risks:

{json.dumps(history_list, indent=2)}

Focus on trends, sudden spikes, or patterns that suggest imminent failure.
"""
        response = self.client.messages.create(
            model=self.settings.model,
            max_tokens=800,
            system=self.SYSTEM_PROMPT,
            messages=[{"role": "user", "content": message}],
        )
        raw = response.content[0].text.strip()
        return json.loads(raw)

    def _handle_result(self, result: dict[str, Any]):
        severity = result.get("severity", "low")
        summary = result.get("summary", "")
        anomalies = result.get("anomalies", [])
        at_risk = result.get("at_risk_services", [])

        timestamp = datetime.utcnow().strftime("%H:%M:%S")
        print(f"\n[{timestamp}] Monitor Report — Severity: {severity.upper()}")
        print(f"  Summary: {summary}")

        if anomalies:
            print(f"  Anomalies ({len(anomalies)}):")
            for a in anomalies:
                print(f"    - {a}")

        if at_risk:
            print(f"  At-risk services: {', '.join(at_risk)}")

        if severity in ("high", "critical"):
            print(f"  [ALERT] High severity detected! Consider triggering incident response.")
