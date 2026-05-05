"""
CrewAI 自定义提示词示例 - 使用阿里云 Qwen 模型

演示如何使用 system_template 自定义 Agent 的系统提示词
"""
from crewai import Agent, Task, Crew, Process, LLM
import os

# 配置 LLM 实例 - 使用 Qwen3 模型通过 Dashscope 接口
LLM = LLM(
    model="qwen3.6-flash",  
    api_key=os.getenv("DASHSCOPE_API_KEY", ""),
    base_url="https://dashscope.aliyuncs.com/compatible-mode/v1",
    provider="dashscope",
)

system_template="""
    Task: {input}

    Please complete this task thoughtfully.
"""
agent = Agent(
    role="Data Analyst",
    goal="Analyze data and provide insights",
    backstory="You are an expert data analyst with 10 years of experience.",
    verbose=True,
    system_template=system_template,
    use_system_template=True,
    llm=LLM,
)

task = Task(
    description="Analyze the sales data and identify trends",
    expected_output="A detailed analysis with key insights and trends",
    agent=agent
)

crew = Crew(
    agents=[agent], 
    tasks=[task],
    process=Process.sequential,
)
if __name__ == "__main__":
    print("CrewAI Custom Prompt Demo Started")
    result = crew.kickoff()
    print("\nResult:")
    print(result)

