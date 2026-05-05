# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

CrewAI demo project exploring multi-agent orchestration with Alibaba Cloud Dashscope (Qwen) models. Written in Chinese context.

## Commands

- **Run minimal demo**: `python crewai_minimal.py`
- **Run Claude Code CLI integration**: `python crewai_claude_code.py` (must run outside an active Claude Code session)
- **Run custom prompt demo**: `python crewai_custom_prompt.py`
- **Install dependencies**: `pip install -r requirements.txt`
- **Python interpreter**: `D:/devTools/conndaEnv/deepagent-test1/python.exe` (conda env: `deepagent-test1`)

## Environment Variables

- `DASHSCOPE_API_KEY` — Required for all scripts. Alibaba Cloud Dashscope API key.
  - PowerShell: `$env:DASHSCOPE_API_KEY='your-key'`

## Architecture

All scripts use the same LLM configuration pattern — Alibaba Qwen via Dashscope OpenAI-compatible endpoint:

```python
LLM(
    model="qwen3.6-flash",
    api_key=DASHSCOPE_API_KEY,
    base_url="https://dashscope.aliyuncs.com/compatible-mode/v1",
    provider="dashscope",
)
```

**Three scripts, three patterns:**

| Script | Pattern | Description |
|---|---|---|
| `crewai_minimal.py` | Sequential multi-agent | Researcher → Writer, two agents with sequential process |
| `crewai_claude_code.py` | External CLI tool integration | CrewAI agent invokes `claude --print` via `subprocess`; strips `CLAUDECODE` env var to avoid nesting detection |
| `crewai_custom_prompt.py` | Custom system template | Single agent with `system_template` / `use_system_template=True` override |

## Key Design Notes

- `crewai_claude_code.py` uses `BaseTool` + Pydantic `args_schema` to wrap `claude --print` as a CrewAI tool. The `env.pop("CLAUDECODE", None)` is required to bypass Claude Code's nested-session detection.
- The `LLM` variable in `crewai_custom_prompt.py` shadows the `LLM` class name — be aware of this when modifying that file.
- All scripts are standalone entry points (no shared modules or package structure).

## Coding Rules

- **所有注释和文档字符串必须使用中文** — pre-commit hook 会自动检查。行内注释（`#`）和文档字符串（docstring）均需包含中文字符。
