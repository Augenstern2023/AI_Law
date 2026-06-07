# -*- coding: utf-8 -*-
# @time: 2026-05-10
# @desc: 交通事故纠纷 AI 智能模块——定制开发专属 Pydantic Schema 校验汇总

from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
from datetime import datetime


# =====================================================================
#                一、 大模型（LLM）强约束输出标准 JSON 结构
# =====================================================================

class CompensationItem(BaseModel):
    """
    单项赔偿估算明细
    """
    name: str = Field(..., description="赔偿项目名称。只能从以下项中选择：'医疗费', '误工费', '护理费', '营养费', '交通费', '精神损害抚慰金', '伤残赔偿金', '财产损失'")
    standard: str = Field(..., description="计算该项目的具体法律依据或计算公式，例如：'误工天数 * 日薪标准'")
    amount: float = Field(..., description="根据案情初步估算的金额，单位为元")


class AdviceItem(BaseModel):
    """
    维权实操步骤指南
    """
    step: int = Field(..., description="步骤执行序号，从1开始递增")
    content: str = Field(..., description="该步骤具体行动建议，字数在50-100字之间，具有强指导意义")


class AIAnalysisReportSchema(BaseModel):
    """
    完整AI研判分析报告结构（用于强约束 DeepSeek 输出）
    """
    liability_ratio_self: int = Field(..., ge=0, le=100, description="我方责任占比百分数（0-100的整数）")
    liability_ratio_other: int = Field(..., ge=0, le=100, description="对方责任占比百分数（0-100的整数），且两者之和必须为100")
    law_bases: List[str] = Field(..., description="本次责任划分的核心法律依据条文，至少列出2条。格式如：《民法典》第一千一百七十九条...")
    compensations: List[CompensationItem] = Field(..., description="基于受伤情况及角色初步估算的各项赔偿项目费用明细列表")
    total_amount: float = Field(..., description="所有赔偿费用明细的加和合计总金额(元)")
    action_advices: List[AdviceItem] = Field(..., description="分步骤的、具有实操性的法律应对与理赔保障建议列表（至少4条）")


# =====================================================================
#                二、 移动端（uni-app）API 进站请求参数校验
# =====================================================================

class CaseCreateParam(BaseModel):
    """
    移动端——提报事故案件请求参数
    """
    images: List[str] = Field(default=[], description="事故现场、认定书、伤情照片URL列表")
    accident_time: datetime = Field(default_factory=datetime.now, description="事故发生时间")
    accident_location: str = Field(..., description="事故发生的具体地点路段")
    accident_type: str = Field(..., description="事故类型（如：追尾、侧撞、机动车与行人）")
    user_role: str = Field(..., description="当事人在事故中的角色地位")
    has_injury: str = Field(..., description="是否有人员伤亡情况描述")
    duty_type: str = Field(..., description="交警部门责任认定现状")
    description: str = Field(..., description="事故经过自述详情")
    insurance_info: Optional[str] = Field(None, description="双方保险承保信息说明")


class AppointmentCreateParam(BaseModel):
    """
    移动端——发起专家律师预约请求参数
    """
    lawyer_id: int = Field(..., description="被预约律师ID")
    client_name: str = Field(..., description="预约人联系姓名")
    client_phone: str = Field(..., description="预约联系电话")
    consult_type: str = Field(..., description="咨询方式（如：电话咨询/视频会议/线下见面）")
    expect_time: str = Field(..., description="客户期望的咨询时间范围说明")
    remarks: Optional[str] = Field(None, description="客户补充的问题陈述与说明")


class DocGenerateParam(BaseModel):
    """
    移动端——申请AI一键自动生成起草法律文书请求参数
    """
    case_id: Optional[int] = Field(None, description="可选：关联的事故记录ID")
    doc_type: str = Field(..., description="文书模板标签（如 settlement / claim）")
    title: str = Field(..., description="文书实例标题")
    variables: Dict[str, Any] = Field(..., description="生成该文书时用户输入的变量KV对象")