#!/usr/bin/python
# -*- coding: utf-8 -*-
# @version        : 1.0
# @Create Time    : 2026/06/05 10:45
# @File           : views.py
# @IDE            : PyCharm
# @desc           : 路由，视图文件

from sqlalchemy.ext.asyncio import AsyncSession
from fastapi import APIRouter, Depends
from . import models, schemas, crud, params
from core.dependencies import IdList
from apps.vadmin.auth.utils.current import AllUserAuth
from utils.response import SuccessResponse
from apps.vadmin.auth.utils.validation.auth import Auth
from core.database import db_getter


app = APIRouter()


###########################################################
#    服务
###########################################################
@app.get("/kinit/service/product", summary="获取服务列表", tags=["服务"])
async def get_kinit_service_product_list(p: params.KinitServiceProductParams = Depends(), auth: Auth = Depends(AllUserAuth())):
    datas, count = await crud.KinitServiceProductDal(auth.db).get_datas(**p.dict(), v_return_count=True)
    return SuccessResponse(datas, count=count)


@app.post("/kinit/service/product", summary="创建服务", tags=["服务"])
async def create_kinit_service_product(data: schemas.KinitServiceProduct, auth: Auth = Depends(AllUserAuth())):
    return SuccessResponse(await crud.KinitServiceProductDal(auth.db).create_data(data=data))


@app.delete("/kinit/service/product", summary="删除服务", description="硬删除", tags=["服务"])
async def delete_kinit_service_product_list(ids: IdList = Depends(), auth: Auth = Depends(AllUserAuth())):
    await crud.KinitServiceProductDal(auth.db).delete_datas(ids=ids.ids, v_soft=False)
    return SuccessResponse("删除成功")


@app.put("/kinit/service/product/{data_id}", summary="更新服务", tags=["服务"])
async def put_kinit_service_product(data_id: int, data: schemas.KinitServiceProduct, auth: Auth = Depends(AllUserAuth())):
    return SuccessResponse(await crud.KinitServiceProductDal(auth.db).put_data(data_id, data))


@app.get("/kinit/service/product/{data_id}", summary="获取服务信息", tags=["服务"])
async def get_kinit_service_product(data_id: int, db: AsyncSession = Depends(db_getter)):
    schema = schemas.KinitServiceProductSimpleOut
    return SuccessResponse(await crud.KinitServiceProductDal(db).get_data(data_id, v_schema=schema))

