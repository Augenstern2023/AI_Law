#!/usr/bin/python
# -*- coding: utf-8 -*-
# @version        : 1.0
# @Create Time    : 2026/06/05 10:45
# @File           : crud.py
# @IDE            : PyCharm
# @desc           : 数据访问层

from sqlalchemy.ext.asyncio import AsyncSession
from core.crud import DalBase
from . import models, schemas


class KinitServiceProductDal(DalBase):

    def __init__(self, db: AsyncSession):
        super(KinitServiceProductDal, self).__init__()
        self.db = db
        self.model = models.KinitServiceProduct
        self.schema = schemas.KinitServiceProductSimpleOut
