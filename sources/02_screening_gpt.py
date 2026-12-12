"""Title and abstract screening with gpt-5-mini.

Both historical scripts were named screening.py. This review copy reads the
API key and the service URL from environment variables. Set both before
running it. A live run sends titles and abstracts to the configured service.

Environment variables: GPT_SCREENING_API_KEY and SCREENING_BASE_URL.
Python packages: pandas, openpyxl, httpx, openai and tqdm.

Run from the 02_Screening directory. Screening_records.xlsx is an author-
compiled review copy. Only the first 52 source columns are read. The
title is D and the abstract is AM. The remaining columns document decisions
and are withheld from the model. The original input was named
meta_analysis_2.xlsx. The GPT loop starts at Excel row 3. Row 2 had
neither a title nor an abstract.

The script writes result_53 in rerun_gpt.xlsx. The archived decisions
are in column I of "Model decisions" in 02_Screening_log.xlsx. Column B
identifies the original Excel row. The English prompt translation appears
in "Model prompt".
"""

import os
import pandas as pd
import httpx
from openai import OpenAI
from tqdm import tqdm
from concurrent.futures import ThreadPoolExecutor, as_completed

OPENAI_API_KEY = os.getenv("GPT_SCREENING_API_KEY", "").strip()
SCREENING_BASE_URL = os.getenv("SCREENING_BASE_URL", "").strip()
TEMPERATURE = 1.0

input_excel = "Screening_records.xlsx"
output_excel = "rerun_gpt.xlsx"
title_col = 3
abstract_col = 38
result_col = 52
start_row = 1
num_threads = 10  # 线程数，可调整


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


def process_one(idx, title, abstract, client):
    """处理单篇文献"""
    if not title or title == "nan" or not abstract or abstract == "nan":
        return idx, None

    prompt = make_prompt(title, abstract)

    try:
        response = client.chat.completions.create(
            model="gpt-5-mini",
            messages=[
                {"role": "system", "content": ""},
                {"role": "user", "content": prompt},
            ],
            temperature=TEMPERATURE,
        )
        answer = response.choices[0].message.content.strip()
        result = 1 if answer == "1" else 0
    except Exception as e:
        print(f"⚠️ 第 {idx+1} 篇出错：{e}")
        result = None

    return idx, result


def main():
    if not OPENAI_API_KEY or not SCREENING_BASE_URL:
        raise SystemExit("Set GPT_SCREENING_API_KEY and SCREENING_BASE_URL before running.")

    df = pd.read_excel(input_excel, usecols=range(52))
    print(f"共读取 {len(df)} 篇文献")

    if df.shape[1] <= result_col:
        col_name = f"result_{result_col + 1}"
        df[col_name] = [None] * len(df)
        print(f"已自动添加结果列：{col_name}")

    client = OpenAI(
        base_url=SCREENING_BASE_URL,
        api_key=OPENAI_API_KEY,
        http_client=httpx.Client(base_url=SCREENING_BASE_URL, follow_redirects=True),
    )

    indices = list(range(start_row,len(df)))
    with ThreadPoolExecutor(max_workers=num_threads) as executor:
        futures = [
            executor.submit(
                process_one,
                idx,
                str(df.iloc[idx, title_col]).strip(),
                str(df.iloc[idx, abstract_col]).strip(),
                client,
            )
            for idx in indices
        ]

        with tqdm(total=len(futures), desc="Processing papers", ncols=100) as pbar:
            for future in as_completed(futures):
                idx, result = future.result()
                if result is not None:
                    df.iloc[idx, result_col] = result
                pbar.update(1)

    valid_results = df.iloc[start_row:, result_col].dropna()
    count_1 = (valid_results == 1).sum()
    count_0 = (valid_results == 0).sum()

    print(f"\n📊 统计结果：")
    print(f"  属于主题（1）：{count_1} 篇")
    print(f"  不属于主题（0）：{count_0} 篇")

    df.to_excel(output_excel, index=False)
    print(f"✅ 结果已保存到 {output_excel}")


if __name__ == "__main__":
    main()
