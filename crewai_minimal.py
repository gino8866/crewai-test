"""
CrewAI 最小示例 - 使用阿里云 Qwen 模型
"""
from crewai import Agent, Task, Crew, Process, LLM
import os

# ========== 配置区域 ==========
# 请设置你的 Dashscope API Key
DASHSCOPE_API_KEY = os.getenv("DASHSCOPE_API_KEY", "")

if not DASHSCOPE_API_KEY:
    print("请设置环境变量: DASHSCOPE_API_KEY")
    print("PowerShell: $env:DASHSCOPE_API_KEY='your-key'")
    exit(1)

# 创建 LLM 实例 - 使用 Qwen3-8B-Flash（阿里云 Dashscope 原生支持）
llm = LLM(
    model="qwen3.6-flash",
    api_key=DASHSCOPE_API_KEY,
    base_url="https://dashscope.aliyuncs.com/compatible-mode/v1",
    provider="dashscope",
)


def main():
    """Run the CrewAI demo with researcher and writer agents."""
    topic = "人工智能最新发展"

    # Agent 1: 研究员
    researcher = Agent(
        role="Researcher",
        goal="Research and summarize AI trends",
        backstory="Professional researcher analyzing tech trends",
        verbose=True,
        llm=llm,
    )

    # Agent 2: 作家
    writer = Agent(
        role="Tech Writer",
        goal="Write engaging articles",
        backstory="Experienced tech writer",
        verbose=True,
        llm=llm, 
    )

    # Task 1: 研究任务
    research_task = Task(
        description=f"Analyze {topic} trends",
        agent=researcher,
        expected_output="Summary of AI trends",
    )

    # Task 2: 写作任务
    writing_task = Task(
        description="Write 300-word article",
        agent=writer,
        expected_output="Article content",
    )

    # 创建 Crew - 顺序执行
    crew = Crew(
        agents=[researcher, writer],
        tasks=[research_task, writing_task],
        process=Process.sequential,
    )

    print("CrewAI Demo Started")
    result = crew.kickoff()
    print("\nResult:\n", result)


if __name__ == "__main__":
    main()