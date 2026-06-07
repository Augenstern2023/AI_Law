# -*- coding: utf-8 -*-
# @version        : 1.2
# @Create Time    : 2026/06/05 21:31
# @File           : views.py
# @IDE            : PyCharm
# @desc           : 交通事故纠纷 AI 智能路由与视图文件（已完美适配 core.database.session_factory）

import os
from fastapi import APIRouter, Depends, BackgroundTasks, HTTPException, UploadFile, File, WebSocket, WebSocketDisconnect
from sqlalchemy.ext.asyncio import AsyncSession
from apps.vadmin.auth.utils.validation.auth import Auth
from apps.vadmin.auth.utils.current import AllUserAuth

# 【核心修改】：精准导入 Kinit 专用的 db_getter 和 session_factory
from core.database import db_getter, session_factory

from . import schemas, models, params, crud
from core.dependencies import IdList
from utils.response import SuccessResponse
from application import settings  # 引入全局配置

# 导入我们的 AI 引擎服务类
from apps.vadmin.traffic.ai_service import TrafficAIService
from apps.vadmin.traffic.schemas import ai_schemas

app = APIRouter()


###########################################################
#    专家律师
###########################################################
@app.get("/lawyer", summary="获取专家律师列表", tags=["专家律师"])
async def get_lawyer_list(p: params.LawyerParams = Depends(), auth: Auth = Depends(AllUserAuth())):
    # 只筛选激活可约的律师展示给移动端
    datas, count = await crud.LawyerDal(auth.db).get_datas(**p.dict(), is_active=True, v_return_count=True)
    return SuccessResponse(datas, count=count)


@app.post("/lawyer", summary="创建专家律师", tags=["专家律师"])
async def create_lawyer(data: schemas.Lawyer, auth: Auth = Depends(AllUserAuth())):
    return SuccessResponse(await crud.LawyerDal(auth.db).create_data(data=data))


@app.delete("/lawyer", summary="删除专家律师", description="硬删除", tags=["专家律师"])
async def delete_lawyer_list(ids: IdList = Depends(), auth: Auth = Depends(AllUserAuth())):
    await crud.LawyerDal(auth.db).delete_datas(ids=ids.ids, v_soft=False)
    return SuccessResponse("删除成功")


@app.put("/lawyer/{data_id}", summary="更新专家律师", tags=["专家律师"])
async def put_lawyer(data_id: int, data: schemas.Lawyer, auth: Auth = Depends(AllUserAuth())):
    return SuccessResponse(await crud.LawyerDal(auth.db).put_data(data_id, data))


@app.get("/lawyer/{data_id}", summary="获取专家律师信息", tags=["专家律师"])
async def get_lawyer(data_id: int, db: AsyncSession = Depends(db_getter)):
    schema = schemas.LawyerSimpleOut
    return SuccessResponse(await crud.LawyerDal(db).get_data(data_id, v_schema=schema))


###########################################################
#    事故分析案件
###########################################################
@app.get("/accident/case", summary="获取事故分析案件列表", tags=["事故分析案件"])
async def get_accident_case_list(p: params.AccidentCaseParams = Depends(), auth: Auth = Depends(AllUserAuth())):
    p_dict = p.dict()
    p_dict["user_id"] = auth.user.id
    datas, count = await crud.AccidentCaseDal(auth.db).get_datas(**p_dict, v_return_count=True)
    return SuccessResponse(datas, count=count)


@app.post("/accident/case/submit", summary="提报事故并开启异步AI责任赔偿分析", tags=["事故分析案件"])
async def submit_accident_case_ai(
        data: ai_schemas.CaseCreateParam,
        background_tasks: BackgroundTasks,
        auth: Auth = Depends(AllUserAuth())
):
    """
    【AI 注入核心接口】：
    用户提交开启AI研判任务。
    """
    case_dal = crud.AccidentCaseDal(auth.db)

    # 1. 构件写入实体
    case_obj = models.traffic.VadminAccidentCase(
        user_id=auth.user.id,
        images=data.images,
        accident_time=data.accident_time,
        accident_location=data.accident_location,
        accident_type=data.accident_type,
        user_role=data.user_role,
        has_injury=data.has_injury,
        duty_type=data.duty_type,
        description=data.description,
        insurance_info=data.insurance_info,
        status="analyzing"  # 研判中
    )

    auth.db.add(case_obj)
    await auth.db.commit()
    await auth.db.refresh(case_obj)

    # 2. 挂载后台大模型异步处理任务，传入 Kinit 专用的会话工厂
    background_tasks.add_task(
        TrafficAIService.analyze_accident_async,
        case_obj.id,
        session_factory  # 完美适配：传入 session_factory
    )

    return SuccessResponse({
        "case_id": case_obj.id,
        "status": case_obj.status,
        "create_time": case_obj.create_datetime
    })


@app.get("/accident/case/status/{data_id}", summary="轮询获取事故AI分析报告进度与结果", tags=["事故分析案件"])
async def get_accident_case_ai_status(data_id: int, auth: Auth = Depends(AllUserAuth())):
    case = await auth.db.get(models.traffic.VadminAccidentCase, data_id)
    if not case:
        raise HTTPException(status_code=404, detail="未查询到该事故案卷")

    if case.user_id != auth.user.id:
        raise HTTPException(status_code=403, detail="无权调取他人案例报告")

    return SuccessResponse({
        "id": case.id,
        "status": case.status,  # analyzing / completed / failed
        "ai_report": case.ai_report,
        "error_msg": case.error_msg,
        "create_time": case.create_datetime
    })


@app.delete("/accident/case", summary="删除事故分析案件", description="硬删除", tags=["事故分析案件"])
async def delete_accident_case_list(ids: IdList = Depends(), auth: Auth = Depends(AllUserAuth())):
    await crud.AccidentCaseDal(auth.db).delete_datas(ids=ids.ids, v_soft=False)
    return SuccessResponse("删除成功")


@app.put("/accident/case/{data_id}", summary="更新事故分析案件", tags=["事故分析案件"])
async def put_accident_case(data_id: int, data: schemas.AccidentCase, auth: Auth = Depends(AllUserAuth())):
    return SuccessResponse(await crud.AccidentCaseDal(auth.db).put_data(data_id, data))


###########################################################
#    律师预约
###########################################################
@app.get("/lawyer/appointment", summary="获取律师预约列表", tags=["律师预约"])
async def get_lawyer_appointment_list(p: params.LawyerAppointmentParams = Depends(),
                                      auth: Auth = Depends(AllUserAuth())):
    p_dict = p.dict()
    p_dict["user_id"] = auth.user.id
    datas, count = await crud.LawyerAppointmentDal(auth.db).get_datas(**p_dict, v_return_count=True)
    return SuccessResponse(datas, count=count)


@app.post("/lawyer/appointment/submit", summary="创建律师预约申请", tags=["律师预约"])
async def create_lawyer_appointment_submit(data: ai_schemas.AppointmentCreateParam,
                                           auth: Auth = Depends(AllUserAuth())):
    lawyer = await auth.db.get(models.traffic.VadminLawyer, data.lawyer_id)
    if not lawyer or not lawyer.is_active:
        raise HTTPException(status_code=400, detail="所约律师当前不在线，无法预约")

    new_app = models.traffic.VadminLawyerAppointment(
        user_id=auth.user.id,
        lawyer_id=data.lawyer_id,
        client_name=data.client_name,
        client_phone=data.client_phone,
        consult_type=data.consult_type,
        expect_time=data.expect_time,
        remarks=data.remarks,
        status="pending"
    )
    auth.db.add(new_app)
    await auth.db.commit()
    return SuccessResponse("预约申请提交成功，请等候电话核对排班！")


@app.delete("/lawyer/appointment", summary="删除律师预约", description="硬删除", tags=["律师预约"])
async def delete_lawyer_appointment_list(ids: IdList = Depends(), auth: Auth = Depends(AllUserAuth())):
    await crud.LawyerAppointmentDal(auth.db).delete_datas(ids=ids.ids, v_soft=False)
    return SuccessResponse("删除成功")


@app.put("/lawyer/appointment/{data_id}", summary="更新律师预约", tags=["律师预约"])
async def put_lawyer_appointment(data_id: int, data: schemas.LawyerAppointment, auth: Auth = Depends(AllUserAuth())):
    return SuccessResponse(await crud.LawyerAppointmentDal(auth.db).put_data(data_id, data))


###########################################################
#    法律文书
###########################################################
@app.get("/legal/document", summary="获取法律文书列表", tags=["法律文书"])
async def get_legal_document_list(p: params.LegalDocumentParams = Depends(), auth: Auth = Depends(AllUserAuth())):
    p_dict = p.dict()
    p_dict["user_id"] = auth.user.id
    datas, count = await crud.LegalDocumentDal(auth.db).get_datas(**p_dict, v_return_count=True)
    return SuccessResponse(datas, count=count)


@app.post("/legal/document/generate", summary="调用AI大模型一键生成起草法律文书正文", tags=["法律文书"])
async def create_legal_document_generate(data: ai_schemas.DocGenerateParam, auth: Auth = Depends(AllUserAuth())):
    try:
        # 调用大模型生成文书 Markdown 文本
        markdown_text = await TrafficAIService.generate_legal_document(
            doc_type=data.doc_type,
            variables=data.variables
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"AI文书组装引擎超时: {e}")

    # 定价映射
    price_map = {"settlement": 39.00, "claim": 29.00, "statement": 19.00, "evidence": 19.00, "disability": 29.00}
    doc_price = price_map.get(data.doc_type, 19.00)

    # 写入生成记录
    new_doc = models.traffic.VadminLegalDocument(
        user_id=auth.user.id,
        case_id=data.case_id,
        doc_type=data.doc_type,
        title=data.title,
        input_variables=data.variables,
        generated_content=markdown_text,
        price=doc_price,
        payment_status="unpaid"
    )
    auth.db.add(new_doc)
    await auth.db.commit()
    await auth.db.refresh(new_doc)

    return SuccessResponse({
        "document_id": new_doc.id,
        "title": new_doc.title,
        "price": float(new_doc.price),
        "payment_status": new_doc.payment_status,
        "content": new_doc.generated_content
    })


@app.delete("/legal/document", summary="删除法律文书", description="硬删除", tags=["法律文书"])
async def delete_legal_document_list(ids: IdList = Depends(), auth: Auth = Depends(AllUserAuth())):
    await crud.LegalDocumentDal(auth.db).delete_datas(ids=ids.ids, v_soft=False)
    return SuccessResponse("删除成功")


@app.put("/legal/document/{data_id}", summary="更新法律文书", tags=["法律文书"])
async def put_legal_document(data_id: int, data: schemas.LegalDocument, auth: Auth = Depends(AllUserAuth())):
    return SuccessResponse(await crud.LegalDocumentDal(auth.db).put_data(data_id, data))


###########################################################
#    四、 移动端语音 Whisper 翻译接口 & 实时双向流 WebSocket 会话网关
###########################################################

@app.post("/voice/to-text", summary="语音识别转文字(Whisper-ASR)", tags=["事故分析案件"])
async def transfer_voice_to_text(file: UploadFile = File(...)):
    ext = os.path.splitext(file.filename)[-1].lower()
    if ext not in [".mp3", ".wav", ".m4a"]:
        raise HTTPException(status_code=400, detail="语音格式不匹配")

    temp_path = f"temp_upload_{file.filename}"
    try:
        with open(temp_path, "wb") as buffer:
            buffer.write(await file.read())

        from openai import AsyncOpenAI
        client = AsyncOpenAI(api_key=getattr(settings, "LLM_API_KEY", ""),
                             base_url=getattr(settings, "LLM_BASE_URL", ""))
        with open(temp_path, "rb") as audio_file:
            transcript = await client.audio.transcriptions.create(
                model="whisper-1",
                file=audio_file
            )
        return SuccessResponse(transcript.text)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"语音识别解析失败: {e}")
    finally:
        if os.path.exists(temp_path):
            os.remove(temp_path)


@app.websocket("/chat/ws")
async def websocket_chat_gateway(websocket: WebSocket):
    await websocket.accept()
    from openai import AsyncOpenAI
    client = AsyncOpenAI(api_key=getattr(settings, "LLM_API_KEY", ""), base_url=getattr(settings, "LLM_BASE_URL", ""))

    history = [
        {
            "role": "system",
            "content": (
                "你是一个极其温和、客观且极富交通事故理赔经验的AI法律顾问专家。"
                "请根据用户的零散提问提供精炼、针对性的法律常识性解答。你的单次回答字数请保持在 150 字以内。"
                "在回答最后，如果有必要，可以友好提示‘如需更专业详实、具有民事起诉效力的研判分析，您可以点击下方预约律师按钮联系我们的专家团队’。"
            )
        }
    ]

    try:
        while True:
            user_input = await websocket.receive_text()
            history.append({"role": "user", "content": user_input})

            response = await client.chat.completions.create(
                model=getattr(settings, "LLM_MODEL_NAME", "deepseek-v4-flash"),
                messages=history,
                stream=True
            )

            full_reply = ""
            async for chunk in response:
                chunk_text = chunk.choices[0].delta.content or ""
                if chunk_text:
                    full_reply += chunk_text
                    await websocket.send_json({"type": "chunk", "content": chunk_text})

            await websocket.send_json({"type": "done"})
            history.append({"role": "assistant", "content": full_reply})

    except WebSocketDisconnect:
        pass
    except Exception as e:
        await websocket.send_json({"type": "error", "content": f"会话连接出现异常: {str(e)}"})