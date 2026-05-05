"""
CrewAI 调用 Claude Code CLI 的示例
注意：需要在独立进程中运行（不能在 Claude Code 会话内运行）
"""

# 导入 CrewAI 核心组件
from crewai import Agent, Task, Crew, Process, LLM
from crewai.tools import BaseTool
from pydantic import BaseModel, Field
import subprocess
import os
from typing import Type


class ClaudeCodeInput(BaseModel):
    """Claude Code 输入"""
    prompt: str = Field(..., description="发送给 Claude Code 的提示")


class ClaudeCodeTool(BaseTool):
    """调用 Claude Code CLI 工具"""
    name: str = "claude_code"
    description: str = "调用 Claude Code CLI 执行任务"
    args_schema: Type[BaseModel] = ClaudeCodeInput

    def _run(self, prompt: str) -> str:
        """执行 claude --print 命令并返回输出"""
        # 取消嵌套检查环境变量，避免被识别为嵌套会话
        env = os.environ.copy()
        env.pop("CLAUDECODE", None)

        # 调用 Claude Code CLI 执行任务
        result = subprocess.run(
            ["claude", "--print", prompt],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=120,
            cwd=os.getcwd(),
            env=env,
        )
        # 返回执行结果或错误信息
        if result.returncode == 0:
            return result.stdout.strip()
        return f"Error: {result.stderr.strip()}"



def main():
    """主入口：配置 LLM、创建 Agent 和 Crew，执行任务"""
    # 校验环境变量
    api_key = os.getenv("DASHSCOPE_API_KEY", "")
    if not api_key:
        print("请设置环境变量: DASHSCOPE_API_KEY")
        exit(1)

    # 配置阿里云 Dashscope LLM（Qwen 模型）
    llm = LLM(
        model="qwen3.6-flash",
        api_key=api_key,
        base_url="https://dashscope.aliyuncs.com/compatible-mode/v1",
        provider="dashscope",
    )

    # Agent 使用 Claude Code 工具
    claude_agent = Agent(
        role="Claude Code Executor",
        goal="通过 Claude Code CLI 执行代码任务",
        backstory="能够调用 Claude Code 的智能代理",
        verbose=True,
        tools=[ClaudeCodeTool()],
        llm=llm,
    )

    # 定义 Agent 要执行的任务
    task = Task(
        description="使用 claude_code 工具执行: 列出当前目录的 Python 文件并简要说明",
        agent=claude_agent,
        expected_output="Python 文件列表及说明",
    )

    # 创建 Crew，按顺序执行任务
    crew = Crew(
        agents=[claude_agent],
        tasks=[task],
        process=Process.sequential,
    )

    print("=" * 50)
    print("CrewAI + Claude Code CLI Demo")
    print("=" * 50)

    # 启动 Crew 执行
    result = crew.kickoff()

    # 输出最终结果
    print("\n" + "=" * 50)
    print("Result:")
    print("=" * 50)
    print(result)


# 入口：直接运行时启动主流程
if __name__ == "__main__":
    main()