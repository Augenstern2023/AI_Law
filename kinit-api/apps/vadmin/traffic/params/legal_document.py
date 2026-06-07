#!/usr/bin/python
# -*- coding: utf-8 -*-
# @version        : 1.0
# @Create Time    : 2026/06/05 21:31
# @File           : legal_document.py
# @IDE            : PyCharm
# @desc           : 法律文书

from fastapi import Depends
from core.dependencies import Paging, QueryParams


class LegalDocumentParams(QueryParams):
    def __init__(self, params: Paging = Depends()):
        super().__init__(params)
