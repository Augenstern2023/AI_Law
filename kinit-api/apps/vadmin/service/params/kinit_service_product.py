#!/usr/bin/python
# -*- coding: utf-8 -*-
# @version        : 1.0
# @Create Time    : 2026/06/05 10:45
# @File           : kinit_service_product.py
# @IDE            : PyCharm
# @desc           : 服务

from fastapi import Depends
from core.dependencies import Paging, QueryParams


class KinitServiceProductParams(QueryParams):
    def __init__(self, params: Paging = Depends()):
        super().__init__(params)
