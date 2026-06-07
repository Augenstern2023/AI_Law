# -*- coding: utf-8 -*-
# @time: 2026-05-10
# @desc: 交通事故AI法律咨询系统——核心数据库映射模型

from sqlalchemy import String, Integer, Text, Numeric, Boolean, JSON, ForeignKey, DateTime
from sqlalchemy.orm import Mapped, mapped_column, relationship
from db.db_base import BaseModel  # 导入 Kinit 的核心基础 Model 类
from datetime import datetime


class VadminLawyer(BaseModel):
    """
    律师专家团队表
    """
    __tablename__ = "vadmin_traffic_lawyer"

    name: Mapped[str] = mapped_column(String(50), nullable=False, index=True, comment="律师姓名")
    avatar: Mapped[str] = mapped_column(String(255), nullable=False, comment="头像URL")
    title: Mapped[str] = mapped_column(String(50), nullable=False, comment="职称（如：合伙人、资深执业律师）")
    experience_years: Mapped[int] = mapped_column(Integer, default=0, comment="执业年限")
    areas: Mapped[str] = mapped_column(String(255), nullable=False, comment="专业领域（以逗号分隔，如：交通事故,人身损害）")
    tags: Mapped[list] = mapped_column(JSON, nullable=True, comment="擅长徽章（JSON格式数组，如['资深诉讼', '快速理赔']）")
    score: Mapped[float] = mapped_column(Numeric(2, 1), default=5.0, comment="星级评分")
    case_count: Mapped[int] = mapped_column(Integer, default=0, comment="累计代理案件量")
    success_rate: Mapped[int] = mapped_column(Integer, default=100, comment="历史胜率百分比")
    bio: Mapped[str] = mapped_column(Text, nullable=False, comment="个人简历与执业背景介绍")
    consult_fee: Mapped[float] = mapped_column(Numeric(10, 2), default=0.00, comment="半小时线上咨询费用")
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, comment="是否启用（展示）")


class VadminAccidentCase(BaseModel):
    """
    交通事故案件与AI分析报告表
    """
    __tablename__ = "vadmin_traffic_case"

    user_id: Mapped[int] = mapped_column(Integer, ForeignKey("vadmin_auth_user.id"), index=True,
                                         comment="关联的客户端用户ID")

    # 移动端表单提交要素数据
    images: Mapped[list] = mapped_column(JSON, default=[], comment="事故现场、认定书、伤情照片URL列表")
    accident_time: Mapped[datetime] = mapped_column(DateTime, default=datetime.now, comment="事故发生时间")
    accident_location: Mapped[str] = mapped_column(String(255), nullable=False, comment="事故发生的具体地点路段")
    accident_type: Mapped[str] = mapped_column(String(50), nullable=False,
                                               comment="事故类型（如：追尾、侧撞、机动车与行人）")
    user_role: Mapped[str] = mapped_column(String(50), nullable=False, comment="当事人在事故中的角色地位")
    has_injury: Mapped[str] = mapped_column(String(50), nullable=False, comment="是否有人员伤亡情况描述")
    duty_type: Mapped[str] = mapped_column(String(50), nullable=False, comment="交警部门责任认定现状")
    description: Mapped[str] = mapped_column(Text, nullable=False, comment="事故经过自述详情")
    insurance_info: Mapped[str] = mapped_column(String(255), nullable=True, comment="双方保险承保信息说明")

    # AI 异步分析状态控制与结果承载
    status: Mapped[str] = mapped_column(
        String(20),
        default="analyzing",
        index=True,
        comment="AI研判状态: analyzing进行中 / completed分析成功 / failed分析失败"
    )
    ai_report: Mapped[dict] = mapped_column(JSON, nullable=True, comment="AI核心引擎输出的标准化JSON研判报告")
    error_msg: Mapped[str] = mapped_column(String(255), nullable=True, comment="若大模型生成或解析异常，则保留错误提示")

    # 显式关系关联，使用 lazy="raise" 避免在异步上下文下隐式懒加载报错
    user = relationship("VadminUser", lazy="raise")


class VadminLawyerAppointment(BaseModel):
    """
    律师预约挂号排班表
    """
    __tablename__ = "vadmin_traffic_appointment"

    user_id: Mapped[int] = mapped_column(Integer, ForeignKey("vadmin_auth_user.id"), comment="预约用户ID")
    lawyer_id: Mapped[int] = mapped_column(Integer, ForeignKey("vadmin_traffic_lawyer.id"), comment="被预约律师ID")

    client_name: Mapped[str] = mapped_column(String(50), nullable=False, comment="预约人联系姓名")
    client_phone: Mapped[str] = mapped_column(String(20), nullable=False, comment="预约联系电话")
    consult_type: Mapped[str] = mapped_column(String(50), nullable=False,
                                              comment="咨询方式（如：电话咨询/视频会议/线下见面）")
    expect_time: Mapped[str] = mapped_column(String(100), nullable=False, comment="客户期望的咨询时间范围说明")
    remarks: Mapped[str] = mapped_column(Text, nullable=True, comment="客户补充的问题陈述与说明")

    status: Mapped[str] = mapped_column(
        String(20),
        default="pending",
        index=True,
        comment="状态: pending待确认 / confirmed已安排 / completed已完成 / canceled已退约"
    )

    user = relationship("VadminUser", lazy="raise")
    lawyer = relationship("VadminLawyer", lazy="joined")  # 采用 joined 加载，避免单次查询性能损耗


class VadminLegalDocument(BaseModel):
    """
    自动法律文书生成与购买支付表
    """
    __tablename__ = "vadmin_traffic_document"

    user_id: Mapped[int] = mapped_column(Integer, ForeignKey("vadmin_auth_user.id"), index=True, comment="购买用户ID")
    case_id: Mapped[int] = mapped_column(Integer, ForeignKey("vadmin_traffic_case.id"), nullable=True,
                                         comment="关联的事故记录ID")

    doc_type: Mapped[str] = mapped_column(String(50), nullable=False, comment="文书模板标签（如 settlement / claim）")
    title: Mapped[str] = mapped_column(String(100), nullable=False, comment="文书实例标题")

    input_variables: Mapped[dict] = mapped_column(JSON, comment="生成该文书时用户输入的变量KV对象")
    generated_content: Mapped[str] = mapped_column(Text, comment="AI引擎或模板填充组装生成的最终文书 Markdown 纯文本")

    price: Mapped[float] = mapped_column(Numeric(10, 2), default=0.00, comment="文书单价")
    payment_status: Mapped[str] = mapped_column(
        String(20),
        default="unpaid",
        index=True,
        comment="支付状态: unpaid未付 / paid已付"
    )

    user = relationship("VadminUser", lazy="raise")
    case = relationship("VadminAccidentCase", lazy="joined")