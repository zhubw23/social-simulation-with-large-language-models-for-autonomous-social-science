"""Title and abstract screening with glm-4-32b-0414.

Both historical scripts were named screening.py. This review copy reads the
API key and the service URL from environment variables. Set both before
running it. A live run sends titles and abstracts to the configured service.

Environment variables: GLM_SCREENING_API_KEY and SCREENING_BASE_URL.
Python packages: pandas, openpyxl, httpx, zhipuai and tqdm.

Run from the 02_Screening directory. Screening_records.xlsx is an author-
compiled review copy. Only the first 52 source columns are read. The
title is D and the abstract is AM. The remaining columns document decisions
and are withheld from the model. The original input was named
metaall.xlsx. The archived GLM output retains the title and abstract
fields. The loop starts at Excel row 2 and failures are coded as 0.

The script writes LLM_agent_simulation_result in rerun_glm.xlsx.
The archived decisions are in column H of "Model decisions" in
02_Screening_log.xlsx. Column B identifies the original Excel row. The
English prompt translation appears in "Model prompt".
"""

import pandas as pd
import httpx
from tqdm import tqdm
from zhipuai import ZhipuAI
import re
import os
import concurrent.futures

# API配置
api_keys = os.getenv("GLM_SCREENING_API_KEY", "").strip()
SCREENING_BASE_URL = os.getenv("SCREENING_BASE_URL", "").strip()

# 文件配置
input_excel = "Screening_records.xlsx"
output_excel = "rerun_glm.xlsx"
title_col = 3  # 第4列包含标题
abstract_col = 38  # 第39列包含摘要
result_col = 52  # 结果列
start_row = 0  # 从第一行开始处理

MAX_WORKERS = 8

def make_prompt(title: str, abstract: str) -> str:

    return f"""
你是一个科研文献筛选助手。请根据以下文献信息判断它是否属于指定主题。

【主题标准】
判断该文献是否研究“大语言模型（Large Language Model, LLM）智能体模拟人类进行行为实验的效果”。

更严格地说，**符合主题的文献** 需要同时满足以下条件：
1. 涉及大语言模型（LLM）或其智能体（AI agent）。
2. 行为实验具体指以大语言模型充当实验参与者（agent），在与人类相同的任务或社会互动框架中生成行为或决策输出，以比较或模拟人类行为模式的实验设计。
3. 明确分析了LLM与人类在行为、决策或社会互动等任务上的相似性或差异性，或计算了模拟准确性、对齐程度等。

【文献信息】
标题：{title}
摘要：{abstract}

【判断要求】
- 若文献同时包含LLM与人类行为实验数据（或结果）并比较两者的表现，请输出 1。
- 若仅涉及LLM的行为模拟、语言任务或性能评估，而未包含人类实验或人类结果，请输出 0。
- 若研究的实验不属于行为实验或仅研究人类实验、未涉及LLM，请输出 0。
- 仅输出数字 1 或 0，不要添加解释。
"""

def extract_result(answer: str) -> int:

    """从API返回中提取0或1"""
    if not answer:
        return 0

    # 提取第一个数字字符
    match = re.search(r'[01]', answer)
    if match:
        return int(match.group())

    # 如果没有找到数字，根据关键词判断
    answer_lower = answer.lower()
    if any(word in answer_lower for word in ['是', '符合', '相关', '研究', '模拟', '实验', 'agent', 'simulation']):
        return 1
    else:
        return 0

def process_single_row(row_data):
    """
    处理单行数据的函数，每个线程将独立执行此函数。
    """
    idx, title, abstract = row_data

    # 跳过空值
    if (not title or title == 'nan' or len(title) < 5) and (not abstract or abstract == 'nan' or len(abstract) < 20):
        return idx, 0

    try:
        # 在每个线程内部创建独立的客户端实例，避免并发问题
        client = ZhipuAI(
            base_url=SCREENING_BASE_URL,
            api_key=api_keys,
        )

        # 构建提示
        prompt = make_prompt(title, abstract)

        # 调用API (调用参数完全未修改)
        response = client.chat.completions.create(
            model="glm-4-32b-0414",
            messages=[
                {"role": "user", "content": prompt},
            ],
        )

        # 提取答案
        answer = response.choices[0].message.content
        result = extract_result(answer)

        return idx, result

    except Exception as e:
        # 打印错误信息，包含行号，便于调试
        print(f"\n❌ 第{idx+1}篇处理出错: {e}")
        return idx, 0 # 出错时返回0

def main():
    if not api_keys or not SCREENING_BASE_URL:
        raise SystemExit("Set GLM_SCREENING_API_KEY and SCREENING_BASE_URL before running.")

    print("🚀 开始处理文献筛选...")

    # 检查文件是否存在
    if not os.path.exists(input_excel):
        print(f"❌ 文件不存在: {input_excel}")
        return

    # 读取数据
    try:
        df = pd.read_excel(input_excel, usecols=range(52))
        print(f"📊 成功读取 {len(df)} 篇文献，{df.shape[1]} 列")
    except Exception as e:
        print(f"❌ 读取Excel失败: {e}")
        return

    # 验证列索引
    if title_col >= df.shape[1] or abstract_col >= df.shape[1]:
        print(f"❌ 列索引超出范围。数据只有{df.shape[1]}列")
        return

    print(f"📋 使用标题列: {title_col}, 摘要列: {abstract_col}")
    print(f"🔧 使用并行数: {MAX_WORKERS}")

    # 添加结果列
    result_col_name = f"LLM_agent_simulation_result"
    if result_col_name not in df.columns:
        df[result_col_name] = None
        print(f"✅ 已添加结果列: {result_col_name}")

    # 准备要处理的数据列表
    end_row = len(df)
    tasks_to_process = []
    for idx in range(start_row, end_row):
        title = str(df.iloc[idx, title_col]).strip()
        abstract = str(df.iloc[idx, abstract_col]).strip()
        tasks_to_process.append((idx, title, abstract))

    processed_count = 0
    results = [None] * len(tasks_to_process) # 预分配结果列表，用于按顺序存放

    # 使用线程池执行并行任务
    with concurrent.futures.ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
        # Restore the original row order by index as requests finish.
        future_to_idx = {executor.submit(process_single_row, task): task[0] for task in tasks_to_process}

        for future in tqdm(concurrent.futures.as_completed(future_to_idx), total=len(tasks_to_process), desc="处理文献"):
            idx, result = future.result()
            results[idx - start_row] = (idx, result)
            processed_count += 1

    # 将结果安全地写回DataFrame（在主线程中执行）
    for idx, result in results:
        if result is not None:
            df.loc[idx, result_col_name] = result

    # 保存结果
    try:
        df.to_excel(output_excel, index=False)
        print(f"\n✅ 结果已保存到 {output_excel}")

        # 统计结果
        print(f"\n📊 处理统计:")
        print(f"   总计处理: {processed_count} 篇")

        # 显示结果列统计
        if result_col_name in df.columns:
            result_counts = df[result_col_name].value_counts(dropna=False)
            print(f"\n📈 结果列统计:")
            for val, count in result_counts.items():
                if pd.isna(val):
                    print(f"   空值: {count} 篇")
                else:
                    print(f"   {int(val)}: {count} 篇")

    except Exception as e:
        print(f"❌ 保存文件失败: {e}")

if __name__ == "__main__":
    main()
