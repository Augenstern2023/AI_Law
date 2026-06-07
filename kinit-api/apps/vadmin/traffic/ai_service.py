# -*- coding: utf-8 -*-
# @time: 2026-05-10
# @desc: 交通事故AI核心推理服务类（采用经过连通性测试的高兼容性 JSON Schema 注入方案）

import logging
import json
from openai import AsyncOpenAI
from sqlalchemy.ext.asyncio import AsyncSession
from apps.vadmin.traffic.models.traffic import VadminAccidentCase
from apps.vadmin.traffic.schemas.ai_schemas import AIAnalysisReportSchema

# 导入 Kinit 全局配置模块，实现开发/生产环境无缝适配
from application import settings

logger = logging.getLogger("uvicorn.error")

# ==================== LLM 全局配置（动态读取 Kinit 配置文件） ====================
LLM_API_KEY = getattr(settings, "LLM_API_KEY", "")
LLM_BASE_URL = getattr(settings, "LLM_BASE_URL", "https://api.deepseek.com")  # 标准官方域名（不含 /v1）
LLM_MODEL_NAME = getattr(settings, "LLM_MODEL_NAME", "deepseek-v4-flash")  # 默认使用高性价比推荐模型


class TrafficAIService:
    """
    交通事故AI核心推理引擎服务
    """

    @classmethod
    def _get_client(cls) -> AsyncOpenAI:
        """
        获取初始化后的 OpenAI 异步客户端
        """
        if not LLM_API_KEY:
            logger.error("[AI Service] 未检测到有效的 LLM_API_KEY，请确认已在 application/config/ 下配置！")
        return AsyncOpenAI(api_key=LLM_API_KEY, base_url=LLM_BASE_URL)

    @classmethod
    async def analyze_accident_async(cls, case_id: int, db_session_factory) -> None:
        """
        [后台异步运行]：接收案件信息 -> 动态提取 JSON Schema -> 极简 JSON Object 调用 -> 校验后落库
        """
        # 利用传入的 session_factory 在独立线程建立数据库 Session，防止并发阻塞
        async with db_session_factory() as db:
            case = await db.get(VadminAccidentCase, case_id)
            if not case:
                logger.error(f"[AI Service] 案件ID {case_id} 未找到，自动退出。")
                return

            try:
                client = cls._get_client()

                # 1. 动态提取 Pydantic 的 JSON Schema（完美兼容 Pydantic v1 & v2 版本）
                try:
                    schema_dict = AIAnalysisReportSchema.model_json_schema()
                except AttributeError:
                    schema_dict = AIAnalysisReportSchema.schema()
                schema_json_str = json.dumps(schema_dict, ensure_ascii=False)

                # 2. 构建 System Prompt，嵌入 Schema 约束
                system_prompt = (
                    "你是一名理赔专家，专注于交通事故处理、交通民事赔偿与人身损害纠纷调解。\n"
                    "请基于用户自述的事故信息进行深度研判，输出一个纯 JSON 对象，不要包含任何 markdown 格式标记（严禁出现 ```json 等包裹）。\n"
                    f"输出结构必须严格符合以下 JSON Schema：\n{schema_json_str}"
                )

                user_prompt = f"""
                请协助研判以下交通事故案卷，生成专业报告：

                【事故时间】：{case.accident_time}
                【事故地点】：{case.accident_location}
                【事故类型】：{case.accident_type}
                【我方当事人角色】：{case.user_role}
                【人员受伤情况】：{case.has_injury}
                // 交管责任认定：{case.duty_type}
                【详细经过自述】：{case.description}
                【双方保险信息】：{case.insurance_info if case.insurance_info else "未投保或情况不详"}
                """

                # 3. 发起标准 JSON 模式调用（不含任何 Beta 属性，兼容性最强）
                response = await client.chat.completions.create(
                    model=LLM_MODEL_NAME,
                    messages=[
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": user_prompt}
                    ],
                    response_format={"type": "json_object"},  # 强制要求返回 JSON 实体
                    timeout=40.0
                )

                # 4. 手动反序列化，并用 Pydantic 进行模型实例化校验
                content = response.choices[0].message.content.strip()
                json_data = json.loads(content)
                parsed_report = AIAnalysisReportSchema(**json_data)

                # 5. 校验无误，存入物理表，更新状态为已完成
                case.ai_report = parsed_report.model_dump()
                case.status = "completed"
                logger.info(f"[AI Service] 案件ID {case_id} AI 异步研判完成，结果已存入数据库。")

            except Exception as e:
                logger.exception(f"[AI Service] 案件ID {case_id} 异步分析失败。")
                case.status = "failed"
                case.error_msg = f"AI服务器解析出错。原因: {type(e).__name__} - {str(e)[:150]}"

            finally:
                await db.commit()

    @classmethod
    async def generate_legal_document(cls, doc_type: str, variables: dict) -> str:
        """
        调用大模型，渲染并返回标准 Markdown 格式的交通事故法律文书正文
        """
        doc_names = {
            "settlement": "交通事故私下和解协议书",
            "claim": "交通事故保险理赔申请书",
            "statement": "交通事故情况详细说明书",
            "evidence": "交通事故证据材料清单说明书",
            "disability": "人身损害伤残鉴定申请书"
        }
        doc_title = doc_names.get(doc_type, "法律文书")
        client = cls._get_client()

        # 整理用户传入的变量信息为易读格式
        variables_block = "\n".join([f" - 【{key}】: {value}" for key, value in variables.items()])

        system_prompt = (
            f"你是一名在民商事及交通诉讼领域具有深厚执业经验的专业律师。请直接输出《{doc_title}》的专业级 Markdown 内容全文。"
            f"不要包含任何口语化的解释内容。"
        )

        user_prompt = f"""
        请根据我提供的文书参数变量，拟定一份符合我国现行《民法典》、《民事诉讼法》规范的、具有完全法律约束力的《{doc_title}》。

        用户填写的变量要素如下：
        {variables_block}

        文书撰写要求：
        1. 格式规范，必须包含完整的抬头标题、当事人基础信息、正文条款细则、追责索赔机制以及签署盖章确认区。
        2. 条款逻辑必须极其严密，最大程度防范法律风险。
        3. 正文完全采用标准 Markdown 语法排版。
        """

        try:
            response = await client.chat.completions.create(
                model=LLM_MODEL_NAME,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                temperature=0.2,  # 降低发散度，保证法条严谨性
                timeout=30.0
            )
            return response.choices[0].message.content
        except Exception as e:
            logger.error(f"[AI Service] 调用接口生成文书 {doc_title} 失败: {e}")
            raise RuntimeError(f"大模型文书引擎响应超时。请确认配置。")