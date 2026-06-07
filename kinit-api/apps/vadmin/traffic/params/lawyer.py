#!/usr/bin/python
# -*- coding: utf-8 -*-
# @version        : 1.0
# @Create Time    : 2026/06/05 21:31
# @File           : lawyer.py
# @IDE            : PyCharm
# @desc           : 专家律师

from fastapi import Depends
from core.dependencies import Paging, QueryParams


class LawyerParams(QueryParams):
    def __init__(self, params: Paging = Depends()):
        super().__init__(params)
