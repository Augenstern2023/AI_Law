# Kinit → AI 交通事故法律咨询平台 — 详细实施步骤

## 阅读说明

本文档是**逐步骤执行指南**，按依赖关系排序，每一步都可以独立验证。

每步遵循 Kinit 现有的代码规范和目录结构，直接复用现有模式。

---

## 开发顺序总览（12 周，26 个步骤）

```
第1周 ─ 步骤1~3   │  ██ 数据模型 + AI 基础 + 基础API
第2周 ─ 步骤4~6   │  ██ 核心业务API
第3周 ─ 步骤7~10  │  ██ 管理后台
第4周 ─ 步骤11~14 │  ██ 管理后台 + 移动端重构
第5周 ─ 步骤15~17 │  ██ 移动端核心业务
第6周 ─ 步骤18~20 │  ██ 移动端业务 + ChatLaw集成
第7周 ─ 步骤21~23 │  ██ 文件上传 + 图表 + 修复
第8周 ─ 步骤24~26 │  ██ 微信支付 + 定时任务 + 测试
第9-10周          │  ██ 集成测试 + Bug修复
第11-12周         │  ██ 部署上线
```

---

## 步骤 1：数据库模型定义 + 迁移脚本

**目标**：在 MySQL 中创建 9 张新业务表

**涉及文件**：
```
kinit-api/apps/vadmin/service/models/service.py     # 新增
kinit-api/apps/vadmin/service/models/__init__.py    # 新增
kinit-api/apps/vadmin/lawyer/models/lawyer.py       # 新增
kinit-api/apps/vadmin/lawyer/models/__init__.py     # 新增
kinit-api/apps/vadmin/appointment/models/appointment.py  # 新增
kinit-api/apps/vadmin/appointment/models/__init__.py    # 新增
kinit-api/apps/vadmin/case/models/case.py           # 新增
kinit-api/apps/vadmin/case/models/__init__.py       # 新增
kinit-api/apps/vadmin/document/models/template.py   # 新增
kinit-api/apps/vadmin/document/models/document.py   # 新增
kinit-api/apps/vadmin/document/models/__init__.py   # 新增
kinit-api/apps/vadmin/chat/models/session.py        # 新增
kinit-api/apps/vadmin/chat/models/__init__.py       # 新增
kinit-api/apps/vadmin/order/models/order.py         # 新增
kinit-api/apps/vadmin/order/models/__init__.py      # 新增
kinit-api/apps/vadmin/banner/models/banner.py       # 新增
kinit-api/apps/vadmin/banner/models/__init__.py     # 新增
```

**操作流程**：

### 1.1 创建 services 模型

参考 `apps/vadmin/help/models/issue.py` 的写法：

```python
# kinit-api/apps/vadmin/service/models/service.py
from core.database import Base
from db.db_base import BaseModel
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy import String, Text, Boolean, Integer, JSON, DECIMAL


class KinitServiceProduct(BaseModel, Base):
    __tablename__ = "kinit_service_product"

    name: Mapped[str] = mapped_column(String(100), nullable=False, comment="服务名称")
    category: Mapped[str] = mapped_column(String(50), nullable=False, comment="分类")
    icon: Mapped[str | None] = mapped_column(String(255), nullable=True, comment="图标")
    description: Mapped[str | None] = mapped_column(Text, nullable=True, comment="描述")
    cover_image: Mapped[str | None] = mapped_column(String(500), nullable=True, comment="封面图")
    tags: Mapped[str | None] = mapped_column(JSON, nullable=True, comment="标签")
    original_price: Mapped[float] = mapped_column(DECIMAL(10,2), default=0, comment="原价")
    current_price: Mapped[float] = mapped_column(DECIMAL(10,2), default=0, comment="现价")
    price_unit: Mapped[str] = mapped_column(String(20), default="次", comment="计价单位")
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, comment="是否上架")
    sort_order: Mapped[int] = mapped_column(Integer, default=0, comment="排序")
    detail_content: Mapped[str | None] = mapped_column(Text, nullable=True, comment="详情(富文本)")
```

### 1.2 后续模型

按同样模式创建其余 8 个模型（字段定义参考 `DEVELOPMENT_PLAN.md` 第三部分）。

每个 `__init__.py` 导入模型类：
```python
# kinit-api/apps/vadmin/service/models/__init__.py
from .service import KinitServiceProduct
```

### 1.3 注册模型到 database.py

修改 `kinit-api/core/database.py`，在模型导入列表中添加：
```python
from apps.vadmin.service.models import KinitServiceProduct
from apps.vadmin.lawyer.models import KinitLawyer
from apps.vadmin.appointment.models import KinitAppointment
from apps.vadmin.case.models import KinitCaseRecord
from apps.vadmin.document.models import KinitDocTemplate, KinitDocument
from apps.vadmin.chat.models import KinitChatSession
from apps.vadmin.order.models import KinitOrder
from apps.vadmin.banner.models import KinitBannerNotice
```

### 1.4 生成迁移脚本

```bash
cd kinit-api
alembic -n dev revision --autogenerate -m "add legal service business models"
alembic -n dev upgrade head
```

### 1.5 验证

```bash
# 连接 MySQL 确认表已创建
mysql -u root -p kinit -e "SHOW TABLES LIKE 'kinit_%';"
# 预期输出 9 张新表
```

---

## 步骤 2：AI 客户端基础层

**目标**：创建可切换的 AI 调用抽象层，开发期用 Mock 模式

**涉及文件**：
```
kinit-api/utils/ai/__init__.py           # 新增
kinit-api/utils/ai/chatlaw_client.py      # 新增
kinit-api/utils/ai/prompts/__init__.py    # 新增
kinit-api/utils/ai/prompts/analysis.py    # 新增
kinit-api/utils/ai/prompts/compensation.py # 新增
kinit-api/utils/ai/prompts/chat.py        # 新增
kinit-api/utils/ai/prompts/document.py    # 新增
kinit-api/utils/ai/stream.py              # 新增
kinit-api/application/settings.py         # 修改
```

### 2.1 添加 AI 配置

在 `kinit-api/application/settings.py` 末尾添加：

```python
# ===== AI 大模型配置 =====
AI_CONFIG = {
    "provider": "mock",           # mock / chatlaw / claude
    "mock": {
        "enabled": True
    },
    "chatlaw": {
        "api_url": "http://127.0.0.1:5000",  # 本地部署地址
        "api_key": "",
        "model": "chatlaw-moe",
        "temperature": 0.1,
        "max_tokens": 2048,
        "timeout": 60
    },
    "claude": {
        "api_url": "https://api.anthropic.com/v1/messages",
        "api_key": "",             # 从环境变量读取
        "model": "claude-sonnet-4-6",
        "temperature": 0.1,
        "max_tokens": 2048
    }
}
```

### 2.2 创建 ChatLaw 客户端

```python
# kinit-api/utils/ai/chatlaw_client.py
import json
import random
import httpx
from typing import AsyncGenerator
from application.settings import AI_CONFIG


class AIClient:
    """AI 调用抽象层，通过 provider 配置切换后端"""

    def __init__(self):
        self.config = AI_CONFIG
        self.provider = self.config["provider"]
        self.provider_config = self.config.get(self.provider, {})

    async def chat(self, messages: list[dict], **kwargs) -> dict:
        """标准对话请求"""
        if self.provider == "mock":
            return self._mock_response(messages)

        async with httpx.AsyncClient(
            timeout=self.provider_config.get("timeout", 60)
        ) as client:
            resp = await client.post(
                f"{self.provider_config['api_url']}/api/chat",
                json={
                    "messages": messages,
                    "temperature": kwargs.get("temperature", self.provider_config.get("temperature", 0.1)),
                    "max_tokens": kwargs.get("max_tokens", self.provider_config.get("max_tokens", 2048))
                },
                headers={"Authorization": f"Bearer {self.provider_config.get('api_key', '')}"}
                if self.provider_config.get("api_key") else {}
            )
            return resp.json()

    async def chat_stream(self, messages: list[dict], **kwargs) -> AsyncGenerator[str, None]:
        """流式对话，返回 token 片段"""
        if self.provider == "mock":
            # 模拟流式输出
            mock_text = self._mock_response(messages).get("answer", "")
            for i in range(0, len(mock_text), 5):
                yield mock_text[i:i+5]
            return

        async with httpx.AsyncClient(
            timeout=self.provider_config.get("timeout", 120)
        ) as client:
            async with client.stream(
                "POST",
                f"{self.provider_config['api_url']}/api/chat/stream",
                json={"messages": messages, "stream": True}
            ) as resp:
                async for line in resp.aiter_lines():
                    if line.startswith("data: "):
                        yield line[6:]

    def _mock_response(self, messages: list[dict]) -> dict:
        """开发期 Mock 响应"""
        user_msg = messages[-1]["content"] if messages else ""
        return {
            "answer": f'[Mock AI] 针对您的问题"{user_msg[:50]}..."的模拟回复。'
                      f"正式环境将调用真实法律大模型进行分析。",
            "model": "mock"
        }


# 全局单例
ai_client = AIClient()
```

### 2.3 创建 Prompt 模板

```python
# kinit-api/utils/ai/prompts/analysis.py

SYSTEM_PROMPT = """你是一个专业的交通事故法律分析助手。

请严格按以下 JSON 格式返回分析结果，不要输出其他内容：
{
  "responsibility": {
    "party_a_percent": 70,
    "party_b_percent": 30,
    "analysis": "责任分析文本",
    "legal_basis": ["法条1", "法条2"],
    "tags": ["标签1", "标签2"]
  },
  "compensation": {
    "items": [{"name": "赔偿项目名", "amount": 金额数字, "basis": "计算依据"}],
    "total": 总金额数字,
    "disclaimer": "免责声明"
  },
  "advices": [{"title": "建议标题", "content": "建议内容"}]
}

注意事项：
- 金额默认使用人民币元
- 引用现行有效的中国法律法规
- 所有分析结论注明不确定性，标注"仅供参考"
"""

def build_analysis_prompt(
    accident_type: str,
    accident_time: str,
    accident_location: str,
    user_role: str,
    injury_level: str,
    responsibility: str,
    description: str,
    insurance_info: str = ""
) -> list[dict]:
    return [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": f"""请分析以下交通事故：

事故类型：{accident_type}
事故时间：{accident_time}
事故地点：{accident_location}
当事人角色：{user_role}
受伤情况：{injury_level}
责任认定：{responsibility}
事故经过：{description}
保险信息：{insurance_info}

请进行全面的责任分析和赔付测算。"""}
    ]
```

`compensation.py`、`chat.py`、`document.py` 按同样模式编写。

### 2.4 验证

```python
# 在 Python 交互环境中测试
from utils.ai.chatlaw_client import ai_client
import asyncio

result = asyncio.run(ai_client.chat([
    {"role": "user", "content": "追尾事故责任怎么划分？"}
]))
print(result)  # 预期输出 [Mock AI] ...
```

---

## 步骤 3：服务管理 API 模块

**目标**：创建第一个完整业务 API 模块，建立后续模块的模板

**涉及文件**：
```
kinit-api/apps/vadmin/service/__init__.py    # 新增
kinit-api/apps/vadmin/service/views.py       # 新增
kinit-api/apps/vadmin/service/crud.py        # 新增
kinit-api/apps/vadmin/service/schemas.py     # 新增
kinit-api/apps/vadmin/service/params.py      # 新增
kinit-api/application/urls.py                # 修改
```

### 3.1 创建 CRUD 层

遵循 `apps/vadmin/help/crud.py` 的模式：

```python
# kinit-api/apps/vadmin/service/crud.py
from core.crud import DalBase
from .models.service import KinitServiceProduct
from . import schemas


class ServiceProductDal(DalBase):
    def __init__(self):
        super().__init__()
        self.model = KinitServiceProduct
        self.schema = schemas.ServiceProductSchema

    async def get_active_services(self, category: str = None):
        """小程序端：获取上架服务列表"""
        filters = [("is_active", True)]
        if category:
            filters.append(("category", category))
        return await self.get_datas(
            limit=20,
            v_order="DESC",
            v_order_field="sort_order",
            filters=tuple(filters)
        )
```

### 3.2 创建 Schema

```python
# kinit-api/apps/vadmin/service/schemas.py
from pydantic import BaseModel, Field
from typing import Optional
from decimal import Decimal


class ServiceProductSchema(BaseModel):
    id: int
    name: str
    category: str
    icon: Optional[str] = None
    description: Optional[str] = None
    cover_image: Optional[str] = None
    tags: Optional[list] = None
    original_price: float
    current_price: float
    price_unit: str
    is_active: bool
    sort_order: int

    class Config:
        from_attributes = True


class ServiceProductCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    category: str = Field(..., min_length=1, max_length=50)
    icon: Optional[str] = None
    description: Optional[str] = None
    cover_image: Optional[str] = None
    tags: Optional[list] = None
    original_price: float = Field(0, ge=0)
    current_price: float = Field(0, ge=0)
    price_unit: str = Field("次")
    is_active: bool = True
    sort_order: int = 0
```

### 3.3 创建 Views（API 端点）

```python
# kinit-api/apps/vadmin/service/views.py
from fastapi import APIRouter, Depends
from core.dependencies import Paging, IdList
from utils.response import SuccessResponse, ErrorResponse
from apps.vadmin.auth.utils.current import FullAdminAuth
from .crud import ServiceProductDal
from . import schemas, params

app = APIRouter()
product_dal = ServiceProductDal()


@app.get("/products", summary="获取服务列表（管理端）")
async def get_product_list(paging: Paging = Depends()):
    datas = await product_dal.get_datas(**paging.dict())
    count = await product_dal.get_count()
    return SuccessResponse(data=datas, count=count)


@app.get("/products/active", summary="获取上架服务（小程序端，无需登录）")
async def get_active_products(category: str = None):
    datas = await product_dal.get_active_services(category)
    return SuccessResponse(data=datas)


@app.post("/products", summary="创建服务")
async def create_product(data: schemas.ServiceProductCreate,
                         auth: FullAdminAuth = Depends(FullAdminAuth(["service.product.create"]))):
    obj = await product_dal.create_data(data)
    return SuccessResponse(data=schemas.ServiceProductSchema.from_orm(obj))


@app.put("/products/{data_id}", summary="更新服务")
async def update_product(data_id: int, data: schemas.ServiceProductCreate,
                         auth: FullAdminAuth = Depends(FullAdminAuth(["service.product.update"]))):
    obj = await product_dal.put_data(data_id, data)
    return SuccessResponse(data=schemas.ServiceProductSchema.from_orm(obj))


@app.delete("/products", summary="删除服务")
async def delete_products(ids: IdList = Depends(),
                          auth: FullAdminAuth = Depends(FullAdminAuth(["service.product.delete"]))):
    await product_dal.delete_datas(ids.ids, soft=True)
    return SuccessResponse()
```

### 3.4 注册路由

在 `kinit-api/application/urls.py` 的 `urlpatterns` 列表中添加：
```python
("/vadmin/service", "apps.vadmin.service.views", "服务管理"),
```

### 3.5 验证

```bash
# 启动 kinit-api
cd kinit-api && python main.py run

# 测试 API
curl http://127.0.0.1:9000/vadmin/service/products/active
# 预期返回 {"code": 200, "data": []}

curl -X POST http://127.0.0.1:9000/vadmin/service/products \
  -H "Authorization: Bearer <admin_token>" \
  -H "Content-Type: application/json" \
  -d '{"name":"AI责任分析","category":"ai_analysis","current_price":19,"price_unit":"次"}'
# 预期返回创建的服务对象
```

---

## 步骤 4：律师管理 API 模块

**目标**：律师 CRUD + 小程序端查询接口

**涉及文件**（全部新增）：
```
kinit-api/apps/vadmin/lawyer/__init__.py
kinit-api/apps/vadmin/lawyer/views.py
kinit-api/apps/vadmin/lawyer/crud.py
kinit-api/apps/vadmin/lawyer/schemas.py
kinit-api/apps/vadmin/lawyer/params.py
```

**操作**：按步骤 3 的模板创建完整 4 层结构。关键差异：

- 小程序端接口需支持筛选：`GET /lawyers/active?specialty=交通事故`
- 律师列表按 `sort_order` 排序
- 管理端支持头像上传（复用现有 OSS 上传逻辑）

**models 已完成**（步骤 1），直接 import 使用。

---

## 步骤 5：预约管理 API 模块

**目标**：预约创建 + 状态管理

**关键接口**：

| 方法 | 路径 | 说明 |
|------|------|------|
| POST | `/vadmin/appointment/appointments` | 用户创建预约 |
| GET | `/vadmin/appointment/appointments/my` | 用户查看自己的预约 |
| GET | `/vadmin/appointment/appointments` | 管理端查看全部预约 |
| PUT | `/vadmin/appointment/appointments/{id}/confirm` | 管理端确认 |
| PUT | `/vadmin/appointment/appointments/{id}/complete` | 管理端完成 |
| PUT | `/vadmin/appointment/appointments/{id}/cancel` | 取消预约 |

**验证**：
```bash
# 创建预约
curl -X POST http://127.0.0.1:9000/vadmin/appointment/appointments \
  -H "Authorization: Bearer <user_token>" \
  -d '{"lawyer_id":1,"appointment_type":"微信视频","appointment_time":"2026-06-01T10:00:00","case_level":"normal","user_name":"张三","user_phone":"13800000000","description":"追尾事故咨询"}'
```

---

## 步骤 6：案件管理 + AI 分析 API

**目标**：案件 CRUD + 提交时触发 AI 分析

**关键实现**（views.py 核心代码）：

```python
from utils.ai.chatlaw_client import ai_client
from utils.ai.prompts.analysis import build_analysis_prompt
import json

@app.post("/cases", summary="创建案件并触发AI分析")
async def create_case(data: schemas.CaseCreate,
                      auth: AllUserAuth = Depends(AllUserAuth())):
    # 1. 创建案件记录
    obj = await case_dal.create_data(data, user_id=auth.user.id)

    # 2. 构建 prompt 并调用 AI
    messages = build_analysis_prompt(
        accident_type=data.accident_type,
        accident_time=str(data.accident_time),
        accident_location=data.accident_location,
        user_role=data.user_role,
        injury_level=data.injury_level,
        responsibility=data.responsibility,
        description=data.description,
        insurance_info=data.insurance_info or ""
    )
    ai_result = await ai_client.chat(messages)

    # 3. 解析 AI 返回的 JSON 并保存
    try:
        analysis_data = json.loads(ai_result.get("answer", "{}"))
    except json.JSONDecodeError:
        analysis_data = {"error": "AI 解析失败", "raw": ai_result.get("answer", "")}

    await case_dal.update_analysis(obj.id, analysis_data)

    return SuccessResponse(data={
        "case_id": obj.id,
        "analysis": analysis_data
    })


@app.get("/cases/{case_id}", summary="获取案件详情(含AI分析)")
async def get_case_detail(case_id: int,
                          auth: AllUserAuth = Depends(AllUserAuth())):
    obj = await case_dal.get_data(case_id)
    # 权限校验：只能看自己的
    if obj.user_id != auth.user.id:
        return ErrorResponse(code=403, message="无权访问")
    return SuccessResponse(data=obj)
```

**验证**：
```bash
curl -X POST http://127.0.0.1:9000/vadmin/case/cases \
  -H "Authorization: Bearer <user_token>" \
  -d '{"accident_type":"追尾事故","accident_time":"2026-05-10T14:30:00","accident_location":"北京市朝阳区","user_role":"甲方驾驶员","injury_level":"轻微伤","responsibility":"甲方主责","description":"前方车辆突然急刹车，本人追尾","insurance_info":"中国平安"}'
# 预期返回包含 AI 分析结果
```

---

## 步骤 7-8：文书 + AI 对话 API

按步骤 6 的模式创建，关键差异：

**文书生成** (`/vadmin/document`)：
- 管理端管理模板
- 用户端选择模板 + 填写变量 → AI 填充 → 返回完整文书
- 文书预览接口（不支付也可预览）

**AI 对话** (`/vadmin/chat`)：
- 使用 SSE 流式响应（`sse-starlette`）
- 会话管理（创建/获取/删除）

```python
# kinit-api/apps/vadmin/chat/views.py 核心代码
from sse_starlette.sse import EventSourceResponse

@app.post("/chat/sessions/{session_id}/messages")
async def send_message(session_id: int, data: schemas.ChatMessageCreate,
                       auth: AllUserAuth = Depends(AllUserAuth())):
    # 保存用户消息
    await chat_dal.add_message(session_id, "user", data.content)

    # 构建对话上下文
    messages = [{"role": "system", "content": CHAT_SYSTEM_PROMPT}]
    history = await chat_dal.get_messages(session_id, limit=20)
    messages.extend(history)

    # 流式返回 AI 回复
    async def event_generator():
        full_response = ""
        async for token in ai_client.chat_stream(messages):
            full_response += token
            yield {"data": token}

        # 保存完整 AI 回复
        await chat_dal.add_message(session_id, "assistant", full_response)

    return EventSourceResponse(event_generator())
```

---

## 步骤 9-10：订单 + 轮播 API

**订单** (`/vadmin/order`)：
- 创建订单 + 微信统一下单
- 支付回调处理（异步通知 + 查询）
- 用户订单列表 + 管理端列表

**轮播/通知** (`/vadmin/banner`)：
- 纯 CRUD，按已有模式创建
- 小程序端接口：`GET /banners/active?type=banner`

---

## 步骤 11：管理后台 — 服务管理页面

**目标**：PC 管理后台的第一个业务页面

**涉及文件**：
```
kinit-admin/src/api/vadmin/service/index.ts   # 新增
kinit-admin/src/api/vadmin/service/types.ts   # 新增
kinit-admin/src/views/Vadmin/Service/Service.vue  # 新增
```

### 11.1 创建前端 API 层

```typescript
// kinit-admin/src/api/vadmin/service/index.ts
// 完全参照 src/api/vadmin/help/issue.ts 的写法
import { request } from '@/config/axios'

export const getServiceListApi = (params: any): Promise<IResponse> =>
  request.get({ url: '/vadmin/service/products', params })

export const createServiceApi = (data: any): Promise<IResponse> =>
  request.post({ url: '/vadmin/service/products', data })

export const updateServiceApi = (dataId: number, data: any): Promise<IResponse> =>
  request.put({ url: `/vadmin/service/products/${dataId}`, data })

export const deleteServiceApi = (ids: number[]): Promise<IResponse> =>
  request.delete({ url: '/vadmin/service/products', data: { ids } })
```

### 11.2 创建管理页面

```vue
<!-- kinit-admin/src/views/Vadmin/Service/Service.vue -->
<!-- 完全参照 Vadmin/Help/Issue/Issue.vue 的结构 -->
<template>
  <ContentWrap title="服务管理">
    <!-- 搜索区域 -->
    <Search :schema="searchSchema" @search="handleSearch" @reset="handleReset" />

    <!-- 表格区域 -->
    <Table :columns="tableColumns" :data="tableData" :loading="loading"
           :pagination="pagination" @page-change="handlePageChange">
      <template #category="{ row }">
        <DictTag :options="dictData.service_category" :value="row.category" />
      </template>
      <template #is_active="{ row }">
        <el-switch :model-value="row.is_active" @change="toggleActive(row)" />
      </template>
      <template #action="{ row }">
        <el-button type="primary" link @click="handleEdit(row)">编辑</el-button>
        <el-button type="danger" link @click="handleDelete(row)">删除</el-button>
      </template>
    </Table>
  </ContentWrap>

  <!-- 新增/编辑对话框 -->
  <Dialog :title="dialogTitle" v-model="dialogVisible">
    <Form :schema="formSchema" v-model="formData" />
    <template #footer>
      <el-button @click="dialogVisible = false">取消</el-button>
      <el-button type="primary" @click="handleSubmit" :loading="submitting">确定</el-button>
    </template>
  </Dialog>
</ContentWrap>
</template>

<script setup lang="ts">
// 使用 useCrudSchemas 模式，参照现有 Help/Issue/Issue.vue
import { useCrudSchemas } from '@/hooks/web/useCrudSchemas'
import { getServiceListApi, createServiceApi, updateServiceApi, deleteServiceApi } from '@/api/vadmin/service'
// ... 完整实现参照现有模式
</script>
```

---

## 步骤 12-16：管理后台 — 其余页面

按步骤 11 的模板，依次创建：

| 步骤 | 页面 | 参照模板 | 特殊组件 |
|------|------|----------|----------|
| 12 | 律师管理 | `Service.vue` | 头像上传（使用 ImageCropping 组件） |
| 13 | 预约管理 | `Record/Login/Login.vue`（纯列表） | 状态变更按钮 |
| 14 | 案件记录 | `Record/Operation/Operation.vue`（纯查看） | 详情弹窗展示 AI 分析 |
| 15 | 文书模板 | `Service.vue` | Editor 富文本组件 |
| 16 | 订单/轮播/AI配置 | 各自对应模式 | AI 配置页用 Settings 组件模式 |

---

## 步骤 17：移动端 — 首页重构

**目标**：将 kinit-uni 的首页改造为 index.html 的服务展示风格

**涉及文件**：
```
kinit-uni/pages/index.vue                    # 修改（重写）
kinit-uni/common/request/api/service.js      # 新增
kinit-uni/common/request/api/banner.js       # 新增
kinit-uni/common/request/api/lawyer.js       # 新增
```

### 17.1 新建 API 文件

```javascript
// kinit-uni/common/request/api/service.js
// 参照 common/request/api/login.js 的写法
import request from '../request'

// 获取上架服务列表
export function getActiveServices(category) {
  return request.get('/vadmin/service/products/active', { params: { category } })
}

// kinit-uni/common/request/api/banner.js
import request from '../request'

export function getActiveBanners() {
  return request.get('/vadmin/banner/banners/active', { params: { type: 'banner' } })
}

export function getActiveNotices() {
  return request.get('/vadmin/banner/banners/active', { params: { type: 'notice' } })
}

// kinit-uni/common/request/api/lawyer.js
import request from '../request'

export function getActiveLawyers(specialty) {
  return request.get('/vadmin/lawyer/lawyers/active', { params: { specialty } })
}
```

### 17.2 重写首页

```vue
<!-- kinit-uni/pages/index.vue -->
<!-- 完全对标 index.html 的首页结构和视觉风格 -->
<template>
  <view class="app-container">
    <!-- 导航栏 -->
    <view class="nav-bar">AI法律·交通事故咨询</view>

    <!-- Banner -->
    <view class="home-banner">
      <view class="law-firm-badge">北京CBD·XX律师事务所 官方提供</view>
      <text class="banner-title">交通事故 AI 智能咨询</text>
      <text class="banner-desc">7×24小时在线 · AI秒级分析 · 律所权威背书</text>
      <view class="ai-tag">AI赋能 · 专业高效</view>
    </view>

    <!-- 快捷入口（4个） -->
    <view class="quick-actions">
      <view class="qa-item" @click="$tab.navigateTo('/pages/case/input')">
        <view class="qa-icon blue">📝</view>
        <text class="qa-label">信息录入</text>
      </view>
      <view class="qa-item" @click="$tab.navigateTo('/pages/chat/index')">
        <view class="qa-icon green">🤖</view>
        <text class="qa-label">AI咨询</text>
      </view>
      <view class="qa-item" @click="$tab.navigateTo('/pages/doc/list')">
        <view class="qa-icon orange">📄</view>
        <text class="qa-label">文书生成</text>
      </view>
      <view class="qa-item" @click="$tab.navigateTo('/pages/lawyer/list')">
        <view class="qa-icon purple">👨‍⚖️</view>
        <text class="qa-label">找律师</text>
      </view>
    </view>

    <!-- 通知横幅 -->
    <view class="notice-bar" v-if="notices.length > 0">
      <swiper vertical autoplay circular :interval="3000" style="height:40rpx">
        <swiper-item v-for="n in notices" :key="n.id">
          <text class="notice-text">{{ n.content }}</text>
        </swiper-item>
      </swiper>
    </view>

    <!-- 核心服务卡片（从 API 数据渲染） -->
    <view class="section-title">
      <text class="title">核心服务</text>
      <text class="more" @click="$tab.navigateTo('/pages/service/list')">查看全部 ›</text>
    </view>
    <view class="service-card" v-for="item in services" :key="item.id"
          @click="goToService(item)">
      <view class="sc-header">
        <view class="sc-icon">{{ item.icon }}</view>
        <view>
          <text class="sc-title">{{ item.name }}</text>
          <text class="sc-desc">{{ item.description }}</text>
        </view>
      </view>
      <view class="sc-tags">
        <text class="sc-tag" v-for="tag in item.tags" :key="tag">{{ tag }}</text>
      </view>
      <view class="sc-price">
        <text class="price">¥{{ item.current_price }}/{{ item.price_unit }}</text>
        <text class="original-price">¥{{ item.original_price }}</text>
      </view>
    </view>

    <!-- 律师推荐（横向滚动） -->
    <view class="section-title">
      <text class="title">专业律师团队</text>
      <text class="more" @click="$tab.switchTab('/pages/lawyer/list')">全部律师 ›</text>
    </view>
    <scroll-view scroll-x class="lawyer-scroll">
      <view class="lawyer-card" v-for="lawyer in lawyers" :key="lawyer.id"
            @click="$tab.navigateTo('/pages/lawyer/detail?id=' + lawyer.id)">
        <image :src="lawyer.avatar || '/static/images/avatar.jpg'" class="avatar" />
        <text class="name">{{ lawyer.name }}</text>
        <text class="title">{{ lawyer.title }}</text>
        <text class="rating">⭐ {{ lawyer.rating }} · {{ lawyer.cases_count }}+案</text>
      </view>
    </scroll-view>
  </view>
</template>

<script>
import { getActiveServices } from '@/common/request/api/service'
import { getActiveBanners, getActiveNotices } from '@/common/request/api/banner'
import { getActiveLawyers } from '@/common/request/api/lawyer'

export default {
  data() {
    return {
      services: [],
      notices: [],
      lawyers: [],
      banners: []
    }
  },
  onLoad() {
    this.loadData()
  },
  onPullDownRefresh() {
    this.loadData().finally(() => uni.stopPullDownRefresh())
  },
  methods: {
    async loadData() {
      try {
        const [servicesRes, noticesRes, lawyersRes] = await Promise.all([
          getActiveServices(),
          getActiveNotices(),
          getActiveLawyers()
        ])
        this.services = servicesRes.data || []
        this.notices = noticesRes.data || []
        this.lawyers = lawyersRes.data || []
      } catch (e) {
        console.error('加载首页数据失败', e)
      }
    },
    goToService(item) {
      if (item.category === 'ai_analysis') {
        this.$tab.navigateTo('/pages/case/input')
      } else if (item.category === 'document') {
        this.$tab.navigateTo('/pages/doc/list')
      } else if (item.category === 'lawyer') {
        this.$tab.navigateTo('/pages/lawyer/list')
      } else {
        this.$tab.navigateTo('/pages/chat/index')
      }
    }
  }
}
</script>

<style lang="scss" scoped>
/* 直接复用 index.html 的 CSS，转为 SCSS + rpx 单位 */
/* 核心样式如 .home-banner, .quick-actions, .service-card, .lawyer-scroll 均照搬 */
</style>
```

---

## 步骤 18-23：移动端 — 其余业务页面

按步骤 17 的模式，依次创建：

| 步骤 | 页面 | 路径 | 核心逻辑 |
|------|------|------|----------|
| 18 | **事故信息录入** | `pages/case/input.vue` | 表单（事故类型/地点/角色等）、图片上传（`uni.chooseImage` → `uni.uploadFile`）、语音录入（`uni.getRecorderManager`）、提交→调用案件API→跳转结果页 |
| 19 | **AI分析报告** | `pages/case/result.vue` | 接收 `case_id`→调用案件详情API→展示责任比例图（CSS条形图）、赔付表格、建议列表。底部双按钮"生成文书"/"预约律师" |
| 20 | **AI对话** | `pages/chat/index.vue` | 聊天界面、SSE流式解析、消息气泡、自动滚动。开始即为一条欢迎消息 |
| 21 | **文书模板+预览** | `pages/doc/list.vue` + `pages/doc/preview.vue` | 模板列表→选择→填写变量表单→调用文书生成API→弹窗预览 |
| 22 | **律师列表+详情+预约** | `pages/lawyer/list.vue` + `pages/lawyer/detail.vue` + `pages/appointment/create.vue` | 筛选标签、律师卡片、详情页、预约表单（案件分级选择器+时间选择） |
| 23 | **个人中心扩展** | `pages/mine/index.vue`（修改） | 增加"咨询记录""我的文书""我的预约""我的订单"菜单项，各跳转对应列表页 |

---

## 步骤 24：微信支付集成

**后端**：
```python
# kinit-api/utils/wechat_pay.py（新增）
# kinit-api/apps/vadmin/order/views.py 中新增：
# POST /orders/create → 创建订单 + 调用微信统一下单
# POST /orders/{order_no}/pay-callback → 支付回调
```

**移动端**：
```javascript
// 在创建订单后调用
uni.requestPayment({
  timeStamp: payParams.timeStamp,
  nonceStr: payParams.nonceStr,
  package: payParams.package,
  signType: 'MD5',
  paySign: payParams.paySign,
  success: () => { /* 跳转成功页 */ },
  fail: () => { /* 跳转失败页 */ }
})
```

---

## 步骤 25：定时任务

在 `kinit-task/` 下创建 3 个任务类：

```python
# tasks/appointment_remind/main.py
class AppointmentRemind:
    def __init__(self):
        pass
    def main(self):
        # 查询 30 分钟内即将开始的预约
        # 调用阿里云短信 API 发送提醒
        return f"sent {count} reminders"

# tasks/order_timeout/main.py + tasks/session_clean/main.py
# 按同样模式创建
```

通过管理后台「定时任务」页面添加调度规则。

---

## 步骤 26：部署上线

### 26.1 文件准备清单

```
生产环境需要的文件：
├── docker-compose.prod.yml               # 生产 Docker 编排
├── docker_env/kinit-admin/nginx/        # Nginx 配置
├── docker_env/kinit-chatlaw/Dockerfile   # ChatLaw 镜像（方案B）
├── docker_env/mysql/init/               # 初始 SQL
├── kinit-api/.env.production            # 生产环境变量
├── kinit-api/alembic/versions_pro/      # 生产迁移脚本
└── scripts/deploy.sh                    # 一键部署脚本
```

### 26.2 部署顺序

```bash
# 1. 服务器初始化
ssh root@prod-server
apt update && apt install -y docker docker-compose nginx

# 2. 克隆代码
git clone <repo> /opt/kinit && cd /opt/kinit

# 3. 配置环境变量
cp .env.example .env.production
vim .env.production  # 修改数据库密码、AI密钥等

# 4. 启动服务
docker-compose -f docker-compose.prod.yml up -d

# 5. 执行数据库迁移
docker exec kinit-api python main.py migrate

# 6. 初始化种子数据（管理员账号、默认菜单）
docker exec kinit-api python main.py init

# 7. 验证
curl http://localhost:9000/vadmin/service/products/active
curl http://localhost/  # Nginx → kinit-admin
```

### 26.3 数据迁移

参照 `DEVELOPMENT_PLAN.md` 第 8.3 节的详细步骤执行。

### 26.4 灰度上线

```
1. DNS 配置 10% 流量 → 新服务器
2. 监控 15 分钟（错误率、响应时间、AI 调用成功率）
3. 正常 → 逐步提升至 100%
4. 异常 → 切回旧服务器 + 排查
```

---

## 附录 A：每个步骤的验证清单

每完成一个步骤，执行以下验证：

```
□ 后端 API 步骤：
  □ Swagger UI 可以访问新接口（http://127.0.0.1:9000/docs）
  □ curl 测试 CRUD 全部通过
  □ 接口响应时间 < 200ms（AI接口除外）
  □ 权限校验正常（未登录 401 + 无权限 403）

□ 管理后台步骤：
  □ 页面正常渲染
  □ 搜索/分页/新增/编辑/删除功能可用
  □ 权限按钮正确显示/隐藏

□ 移动端步骤：
  □ HBuilderX 编译通过
  □ 微信开发者工具预览正常
  □ 页面交互（点击、输入、跳转）正常
  □ 下拉刷新/上拉加载可用
```

## 附录 B：常见问题速查

| 问题 | 解决方案 |
|------|----------|
| Alembic 迁移冲突 | `alembic -n dev downgrade -1` 然后重新生成 |
| AI 接口超时 | 调整 `AI_CONFIG.timeout` 或检查 ChatLaw 服务状态 |
| uni-app 编译报错 | 检查 `pages.json` 中新页面路径是否匹配 |
| Nginx 502 | 检查 kinit-api 容器是否启动：`docker logs kinit-api` |
| Mock AI 返回格式异常 | 检查 prompt 模板中的 JSON 格式是否正确 |
| uView 组件样式丢失 | 确认 `uni.scss` 中已导入 uView 主题 |
