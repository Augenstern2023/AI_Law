



# -*- coding: utf-8 -*-
import asyncio
import json
import sys
import os

sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from apps.vadmin.traffic.schemas.ai_schemas import AIAnalysisReportSchema
from openai import AsyncOpenAI

# ==================== 已对齐 DeepSeek 官方最新文档 ====================
DEEPSEEK_API_KEY = ""  # 替换成你的真实密钥
DEEPSEEK_BASE_URL = "https://api.deepseek.com"  # 官方标准地址（无 /v1）
DEEPSEEK_MODEL = "deepseek-v4-flash"  # 官方推荐替代 deepseek-chat

async def run_standalone_test():
    print("🚀 正在初始化客户端 (当前运行的是最新无 Beta 极简版)...")
    client = AsyncOpenAI(api_key=DEEPSEEK_API_KEY, base_url=DEEPSEEK_BASE_URL)

    mock_case = "奥迪等红灯被五菱宏光追尾，对方全责，我方颈部轻微挫伤，误工7天。"

    # 动态获取 schema
    try:
        schema_dict = AIAnalysisReportSchema.model_json_schema()
    except AttributeError:
        schema_dict = AIAnalysisReportSchema.schema()
    schema_json_str = json.dumps(schema_dict, ensure_ascii=False)

    system_prompt = (
        "你是一名理赔专家。请基于用户案情，输出一个纯 JSON 对象，不要任何 markdown 格式标记。\n"
        f"输出结构必须严格符合以下 JSON Schema：\n{schema_json_str}"
    )

    print("⏳ 正在请求 DeepSeek...")
    try:
        # ⚠️ 注意：这里绝对没有 .beta 属性
        response = await client.chat.completions.create(
            model=DEEPSEEK_MODEL,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": mock_case}
            ],
            response_format={"type": "json_object"},
            timeout=30.0
        )

        content = response.choices[0].message.content.strip()
        print(f"📥 原始返回内容: {content}")

        # 解析校验
        json_data = json.loads(content)
        parsed_report = AIAnalysisReportSchema(**json_data)
        print("\n✅ 解析并校验成功！")
        print(f"责任比例 -> 我方: {parsed_report.liability_ratio_self}%, 对方: {parsed_report.liability_ratio_other}%")

    except Exception as e:
        print(f"\n❌ [新脚本报错捕获] 发生错误:")
        print(f" 错误类型: {type(e).__name__}")
        print(f" 错误详情: {str(e)}")

if __name__ == "__main__":
    asyncio.run(run_standalone_test())