from email import message
from serpapi import SerpApiClient
import os
import re
from dotenv import load_dotenv
from my_code.llm_base import HelloAgentsLLM
import ast
load_dotenv()

PLANNER_PROMPT_TEMPLATE = """
你是一个顶级的AI规划专家。你的任务是将用户提出的复杂问题分解成一个由多个简单步骤组成的行动计划。
请确保计划中的每个步骤都是一个独立的、可执行的子任务，并且严格按照逻辑顺序排列。
你的输出必须是一个Python列表，其中每个元素都是一个描述子任务的字符串。

问题: {question}

请严格按照以下格式输出你的计划,```python与```作为前后缀是必要的:
```python
["步骤1", "步骤2", "步骤3", ...]
```
"""

EXECUTOR_PROMPT_TEMPLATE = """
你是一位顶级的AI执行专家。你的任务是严格按照给定的计划，一步步地解决问题。
你将收到原始问题、完整的计划、以及到目前为止已经完成的步骤和结果。
请你专注于解决“当前步骤”，并仅输出该步骤的最终答案，不要输出任何额外的解释或对话。

# 原始问题:
{question}

# 完整计划:
{plan}

# 历史步骤与结果:
{history}

# 当前步骤:
{current_step}

请仅输出针对“当前步骤”的回答:
"""

class planner(HelloAgentsLLM):
    def __init__(self, llm_client: HelloAgentsLLM):
        self.llm_client = llm_client
    def plan(self, question: str) -> list[str]:
        plan_question = PLANNER_PROMPT_TEMPLATE.format(question=question)
        messages = [{"role": "user", "content": plan_question}]
        print("==================正在生成计划==================")
        response = self.llm_client.think(messages)
        print(f"✅ 计划已生成:\n{response}")
        try:
            plan_str = response.split("```python")[1].split("```")[0].strip()
            plan = ast.literal_eval(plan_str)
            return plan if isinstance(plan, list) else []
        except (ValueError, SyntaxError, IndexError) as e:
            print(f"❌ 解析计划时出错: {e}")
            print(f"原始响应: {response_text}")
            return []
        except Exception as e:
            print(f"❌ 解析计划时发生未知错误: {e}")
            return []

class executor(HelloAgentsLLM):
    def __init__(self, llm_client: HelloAgentsLLM):
        self.llm_client = llm_client
    def execute(self, question: str, plan: list[str]) -> str:  
        history = ""
        print("==================正在执行计划==================")
        for i, step in enumerate(plan):
            print(f"当前步骤: {step}")
            executor_question = EXECUTOR_PROMPT_TEMPLATE.format(
                question=question, 
                plan=plan, 
                history=history, 
                current_step=step
                )
            message = [{"role": "user", "content": executor_question}]
            response_text = self.llm_client.think(message)
            history += f"步骤 {i+1}: {step}\n结果: {response_text}\n\n"
            
            print(f"✅ 步骤 {i+1} 已完成，结果: {response_text}")

        # 循环结束后，最后一步的响应就是最终答案
        final_answer = response_text
        return final_answer

class Plan_and_resolve_Agent(HelloAgentsLLM):
    def __init__(self, llm_client: HelloAgentsLLM):
        self.llm_client = llm_client
        self.planner = planner(self.llm_client)
        self.executor = executor(self.llm_client)
    def run(self, question: str):
        print(f"\n--- 开始处理问题 ---\n问题: {question}")
        plan = self.planner.plan(question)
        if not plan:
            print("❌ 计划生成失败")
            return
        final_answer = self.executor.execute(
            question=question,
            plan=plan,
        )
        print(f"🎉 最终答案: {final_answer}")

if __name__ == '__main__':
    llm = HelloAgentsLLM()
    agent = Plan_and_resolve_Agent(llm)
    question = "一个水果店周一卖出了15个苹果。周二卖出的苹果数量是周一的两倍。周三卖出的数量比周二少了5个。请问这三天总共卖出了多少个苹果？"
    agent.run(question)
