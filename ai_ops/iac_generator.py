#!/usr/bin/env python3
"""
AI-powered Infrastructure as Code generator.
Converts natural language descriptions to Terraform/Ansible code.
"""

import asyncio
import json
import os
from pathlib import Path

import aiohttp


async def generate_terraform(prompt: str, output_dir: str = "generated/terraform"):
    """Generate Terraform module from natural language description."""
    system_prompt = """You are an expert Terraform engineer. Generate production-ready 
    Terraform code based on the user's description. Include:
    - Provider configuration
    - Resource definitions with proper naming
    - Variables with descriptions and defaults
    - Outputs for important values
    - Comments explaining each section
    
    Use Terraform 1.8+ syntax. Target providers: hetzner, contabo, aws.
    Return only valid HCL code."""

    api_key = os.getenv("XIAOMI_API_KEY", "")
    async with aiohttp.ClientSession() as session:
        resp = await session.post(
            "https://api.xiaomimimo.com/v1/chat/completions",
            json={
                "model": "MiMo-V2.5-Reasoning",
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": prompt}
                ],
                "max_tokens": 4096,
                "temperature": 0.2,
            },
            headers={"Authorization": f"Bearer {api_key}"}
        )
        data = await resp.json()
        code = data["choices"][0]["message"]["content"]

    # Save generated code
    Path(output_dir).mkdir(parents=True, exist_ok=True)
    output_path = Path(output_dir) / "main.tf"
    output_path.write_text(code)
    print(f"Generated: {output_path}")
    return code


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--prompt", required=True, help="Natural language infrastructure description")
    args = parser.parse_args()

    asyncio.run(generate_terraform(args.prompt))
