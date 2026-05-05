# CrewAI Demo

## 使用方法

1. **安装依赖**:
   ```bash
   pip install -r requirements.txt
   ```

2. **设置 OpenAI API Key**:

   方式一 - 创建 `.env` 文件:
   ```
   OPENAI_API_KEY=sk-your-actual-key-here
   ```

   方式二 - 命令行设置:
   ```bash
   export OPENAI_API_KEY=sk-your-actual-key-here  # Linux/Mac
   set OPENAI_API_KEY=sk-your-actual-key-here      # Windows CMD
   $env:OPENAI_API_KEY="sk-your-actual-key-here"    # Windows PowerShell
   ```

3. **运行**:
   ```bash
   python crewai_minimal.py
   ```

## 代码说明

- **Agent**: 代理，可以理解为"角色"，每个 agent 有自己的角色、目标和背景故事
- **Task**: 任务，定义具体要做什么
- **Crew**: 团队，包含多个 agent 和任务，按一定流程执行
- **Process.sequential**: 顺序执行，先完成 research_task，再执行 writing_task

## 项目结构

```
crewaiTest/
├── crewai_minimal.py    # 主程序
├── requirements.txt      # 依赖列表
└── .env                  # API Key 配置（需要自己创建）
```