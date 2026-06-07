#!/usr/bin/python
# -*- coding: utf-8 -*-
# @version        : 1.0
# @Create Time    : 2026/06/05 21:31
# @File           : crud.py
# @IDE            : PyCharm
# @desc           : 数据访问层
from core.crud import DalBase
from sqlalchemy.ext.asyncio import AsyncSession
from . import schemas, models


class LawyerDal(DalBase):

    def __init__(self, db: AsyncSession):
        super(LawyerDal, self).__init__()
        self.db = db
        self.model = models.VadminLawyer  # 修改为 self.model
        self.schema = schemas.LawyerSimpleOut


class AccidentCaseDal(DalBase):

    def __init__(self, db: AsyncSession):
        super(AccidentCaseDal, self).__init__()
        self.db = db
        self.model = models.VadminAccidentCase  # 修改为 self.model
        self.schema = schemas.AccidentCaseSimpleOut


class LawyerAppointmentDal(DalBase):

    def __init__(self, db: AsyncSession):
        super(LawyerAppointmentDal, self).__init__()
        self.db = db
        self.model = models.VadminLawyerAppointment  # 修改为 self.model
        self.schema = schemas.LawyerAppointmentSimpleOut


class LegalDocumentDal(DalBase):

    def __init__(self, db: AsyncSession):
        super(LegalDocumentDal, self).__init__()
        self.db = db
        self.model = models.VadminLegalDocument  # 修改为 self.model
        self.schema = schemas.LegalDocumentSimpleOut