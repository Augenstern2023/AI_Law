#!/usr/bin/python
# -*- coding: utf-8 -*-
# @version        : 1.0
# @Create Time    : 2026/06/05 21:31
# @File           : lawyer_appointment.py
# @IDE            : PyCharm
# @desc           : pydantic 模型，用于数据库序列化操作

from pydantic import BaseModel, Field, ConfigDict
from core.data_types import DatetimeStr


class LawyerAppointment(BaseModel):
    user_id: int = Field(..., title="预约用户ID")
    lawyer_id: int = Field(..., title="被预约律师ID")
    client_name: str = Field(..., title="预约人联系姓名")
    client_phone: str = Field(..., title="预约联系电话")
    consult_type: str = Field(..., title="咨询方式（如：电话咨询/视频会议/线下见面）")
    expect_time: str = Field(..., title="客户期望的咨询时间范围说明")
    remarks: str | None = Field(None, title="客户补充的问题陈述与说明")
    status: str = Field("pending", title="状态: pending待确认 / confirmed已安排 / completed已完成 / canceled已退约")


class LawyerAppointmentSimpleOut(LawyerAppointment):
    model_config = ConfigDict(from_attributes=True)

    id: int = Field(..., title="编号")
    create_datetime: DatetimeStr = Field(..., title="创建时间")
    update_datetime: DatetimeStr = Field(..., title="更新时间")
