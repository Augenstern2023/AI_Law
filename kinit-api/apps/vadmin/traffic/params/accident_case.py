#!/usr/bin/python
# -*- coding: utf-8 -*-
# @version        : 1.0
# @Create Time    : 2026/06/05 21:31
# @File           : accident_case.py
# @IDE            : PyCharm
# @desc           : 事故分析案件

from fastapi import Depends
from core.dependencies import Paging, QueryParams


class AccidentCaseParams(QueryParams):
    def __init__(self, params: Paging = Depends()):
        super().__init__(params)
