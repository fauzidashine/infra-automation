#!/usr/bin/env python3
"""
AI-powered log analyzer — real-time anomaly detection and root cause analysis.
Processes logs from 12 servers, classifies issues, and triggers remediation.
"""

import asyncio
import json
import logging
import re
from datetime import datetime, timedelta
from pathlib import Path
from typing import List, Optional
from dataclasses import dataclass

import aiohttp

logging.basicConfig(level=logging.INFO, format='%(asctime)s [%(levelname)s] %(message)s')
logger = logging.getLogger(__name__)

# LLM Configuration
LLM_CONFIG = {
    "primary": {
        "endpoint": "https://api.xiaomimimo.com/v1/chat/completions",
        "model": "MiMo-V2.5-Reasoning",
        "key_env": "XIAOMI_API_KEY",
    },
    "fallback": {
        "endpoint": "https://api.deepseek.com/v1/chat/completions",
        "model": "deepseek-chat",
        "key_env": "DEEPSEEK_API_KEY",
    }
}

# Server fleet
SERVERS = {
    "worker-01": {"ip": "62.169.25.70", "role": "worker", "provider": "contabo"},
    "worker-02": {"ip": "62.169.25.71", "role": "worker", "provider": "contabo"},
    "worker-03": {"ip": "62.169.25.72", "role": "worker", "provider": "contabo"},
    "worker-04": {"ip": "62.169.25.73", "role": "worker", "provider": "contabo"},
    "svc-01": {"ip": "185.215.180.10", "role": "service", "provider": "contabo"},
    "svc-02": {"ip": "185.215.180.11", "role": "service", "provider": "contabo"},
    "svc-03": {"ip": "185.215.180.12", "role": "service", "provider": "contabo"},
    "svc-04": {"ip": "185.215.180.13", "role": "service", "provider": "contabo"},
    "k8s-01": {"ip": "49.13.45.100", "role": "kubernetes", "provider": "hetzner"},
    "k8s-02": {"ip": "49.13.45.101", "role": "kubernetes", "provider": "hetzner"},
    "gpu-01": {"ip": "88.99.120.50", "role": "gpu", "provider": "hetzner"},
    "gpu-02": {"ip": "88.99.120.51", "role": "gpu", "provider": "hetzner"},
}

# Severity patterns
CRITICAL_PATTERNS = [
    r"OOM|Out of memory|Cannot allocate",
    r"disk full|No space left on device",
    r"connection refused|ECONNREFUSED",
    r"segfault|core dumped|SIGSEGV",
    r"certificate expired|SSL_ERROR",
]

WARNING_PATTERNS = [
    r"high cpu|load average: [0-9]{2,}",
    r"retry|timeout|timed out",
    r"deprecated|warning",
    r"slow query|deadlock",
]


@dataclass
class LogEvent:
    timestamp: datetime
    server: str
    level: str
    message: str
    service: Optional[str] = None


@dataclass
class Incident:
    id: str
    severity: str
    server: str
    summary: str
    root_cause: str
    remediation: str
    timestamp: datetime


class LogAnalyzer:
    def __init__(self):
        self.buffer: List[LogEvent] = []
        self.incidents: List[Incident] = []
        self.alert_cooldown = {}  # Prevent alert spam

    async def ingest_logs(self, server: str, logs: List[str]):
        """Ingest raw log lines from a server."""
        for line in logs:
            event = self._parse_log_line(server, line)
            if event:
                self.buffer.append(event)

                # Check for critical patterns
                if self._is_critical(event.message):
                    await self._analyze_incident(event)

        # Batch analysis every 100 events
        if len(self.buffer) >= 100:
            await self._batch_analysis()
            self.buffer = self.buffer[-20:]  # Keep recent context

    def _parse_log_line(self, server: str, line: str) -> Optional[LogEvent]:
        """Parse a raw log line into structured event."""
        # Common log format: timestamp level [service] message
        match = re.match(
            r'(\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}:\d{2})\s+(\w+)\s+\[?(\w+)?\]?\s*(.*)',
            line
        )
        if match:
            return LogEvent(
                timestamp=datetime.fromisoformat(match.group(1)),
                server=server,
                level=match.group(2).upper(),
                service=match.group(3),
                message=match.group(4)
            )
        return None

    def _is_critical(self, message: str) -> bool:
        return any(re.search(p, message, re.IGNORECASE) for p in CRITICAL_PATTERNS)

    async def _analyze_incident(self, event: LogEvent):
        """Use LLM to analyze a critical event and determine root cause."""
        # Cooldown check
        key = f"{event.server}:{event.message[:50]}"
        if key in self.alert_cooldown:
            if datetime.now() - self.alert_cooldown[key] < timedelta(minutes=15):
                return
        self.alert_cooldown[key] = datetime.now()

        # Get surrounding context
        context_logs = [e.message for e in self.buffer[-20:] if e.server == event.server]

        prompt = f"""You are a senior DevOps engineer. Analyze this server incident:

Server: {event.server} ({SERVERS[event.server]['role']})
Critical event: {event.message}
Recent logs from same server:
{chr(10).join(context_logs[-10:])}

Provide:
1. Root cause (1-2 sentences)
2. Severity (critical/high/medium)
3. Immediate remediation steps
4. Prevention recommendation

Format as JSON."""

        analysis = await self._call_llm(prompt)

        try:
            result = json.loads(analysis)
            incident = Incident(
                id=f"INC-{datetime.now().strftime('%Y%m%d%H%M%S')}",
                severity=result.get("severity", "high"),
                server=event.server,
                summary=event.message[:200],
                root_cause=result.get("root_cause", "Unknown"),
                remediation=result.get("remediation", "Manual investigation needed"),
                timestamp=datetime.now()
            )
            self.incidents.append(incident)
            await self._send_alert(incident)
            logger.info(f"Incident created: {incident.id} ({incident.severity})")
        except json.JSONDecodeError:
            logger.error("Failed to parse LLM analysis response")

    async def _batch_analysis(self):
        """Periodic batch analysis for subtle patterns."""
        error_count = sum(1 for e in self.buffer if e.level in ("ERROR", "CRITICAL"))
        if error_count > 10:
            logger.warning(f"High error rate detected: {error_count} errors in buffer")

    async def _call_llm(self, prompt: str) -> str:
        """Call LLM with fallback."""
        import os
        for config_key in ["primary", "fallback"]:
            config = LLM_CONFIG[config_key]
            api_key = os.getenv(config["key_env"], "")
            if not api_key:
                continue
            try:
                async with aiohttp.ClientSession() as session:
                    resp = await session.post(
                        config["endpoint"],
                        json={
                            "model": config["model"],
                            "messages": [{"role": "user", "content": prompt}],
                            "max_tokens": 1000,
                            "temperature": 0.1,
                        },
                        headers={"Authorization": f"Bearer {api_key}"},
                        timeout=aiohttp.ClientTimeout(total=30)
                    )
                    data = await resp.json()
                    return data["choices"][0]["message"]["content"]
            except Exception as e:
                logger.warning(f"LLM {config_key} failed: {e}")
                continue
        return "{}"

    async def _send_alert(self, incident: Incident):
        """Send incident alert to Telegram."""
        import os
        bot_token = os.getenv("TELEGRAM_BOT_TOKEN", "")
        chat_id = os.getenv("TELEGRAM_CHAT_ID", "")
        if not bot_token:
            return

        message = (
            f"🚨 <b>{incident.severity.upper()}</b> — {incident.server}\n"
            f"<b>Issue:</b> {incident.summary[:100]}\n"
            f"<b>Root cause:</b> {incident.root_cause}\n"
            f"<b>Fix:</b> {incident.remediation}\n"
            f"<code>{incident.id}</code>"
        )

        async with aiohttp.ClientSession() as session:
            await session.post(
                f"https://api.telegram.org/bot{bot_token}/sendMessage",
                json={"chat_id": chat_id, "text": message, "parse_mode": "HTML"}
            )


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--server", default="all")
    parser.add_argument("--mode", default="realtime", choices=["realtime", "batch"])
    args = parser.parse_args()

    analyzer = LogAnalyzer()
    logger.info(f"Log analyzer started. Monitoring: {args.server}, Mode: {args.mode}")
    logger.info(f"Servers in fleet: {len(SERVERS)}")

    # In production, this connects to log streams via Loki/journald
    asyncio.run(analyzer.ingest_logs("worker-01", ["2026-05-26T10:00:00 ERROR [nginx] upstream timed out"]))
