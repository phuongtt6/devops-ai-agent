#!/usr/bin/env python3
"""
DevOps AI Agent Platform
Entry point for CLI usage.
"""

import argparse
import asyncio
import sys
from pathlib import Path

from core.orchestrator import AgentOrchestrator
from agents.monitor_agent import MonitorAgent
from config.settings import Settings


def parse_args():
    parser = argparse.ArgumentParser(
        description="DevOps AI Agent Platform — Powered by Claude"
    )
    subparsers = parser.add_subparsers(dest="command", help="Command to run")

    # Analyze command
    analyze_parser = subparsers.add_parser("analyze", help="Analyze a pipeline log")
    analyze_parser.add_argument("--log", required=True, help="Path to log file")
    analyze_parser.add_argument("--service", default=None, help="Service name (optional)")

    # Monitor command
    monitor_parser = subparsers.add_parser("monitor", help="Start monitoring agent")
    monitor_parser.add_argument("--interval", type=int, default=30, help="Check interval in seconds")

    # Full run command
    run_parser = subparsers.add_parser("run", help="Run full agent orchestration")
    run_parser.add_argument("--mode", choices=["full", "lite"], default="full")

    return parser.parse_args()


async def main():
    args = parse_args()
    settings = Settings.load()

    if args.command == "analyze":
        log_path = Path(args.log)
        if not log_path.exists():
            print(f"[ERROR] Log file not found: {log_path}")
            sys.exit(1)

        print(f"[*] Analyzing log: {log_path}")
        orchestrator = AgentOrchestrator(settings)
        result = await orchestrator.analyze_failure(log_path, service=args.service)
        print("\n=== Analysis Report ===")
        print(result.summary)
        print(f"\nRoot cause: {result.root_cause}")
        print(f"Recommended action: {result.recommended_action}")
        print(f"Confidence: {result.confidence:.0%}")

    elif args.command == "monitor":
        print(f"[*] Starting monitor agent (interval: {args.interval}s)")
        agent = MonitorAgent(settings, interval=args.interval)
        await agent.run_forever()

    elif args.command == "run":
        print(f"[*] Running full orchestration (mode: {args.mode})")
        orchestrator = AgentOrchestrator(settings)
        await orchestrator.run(mode=args.mode)

    else:
        print("No command specified. Use --help for usage.")
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main())
