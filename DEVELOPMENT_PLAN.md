# Kinit AI 交通事故法律咨询平台 — 开发计划

## 一、项目目标

基于现有 Kinit 中后台快速开发平台，将其改造为「AI 交通事故法律咨询」完整业务系统，实现 `index.html` 原型中的所有功能，并接入 ChatLaw 大模型提供智能法律分析能力。

最终交付物包括：
- **PC 管理后台**：法律服务管理、律师管理、订单管理、AI 配置等
- **移动端/小程序**：用户端的完整业务流程（AI 咨询、文书生成、律师预约）
- **后端 API**：全部业务接口 + ChatLaw 大模型集成
- **定时任务**：预约提醒、订单超时等自动化任务

---

## 二、环境及资源需求

### 2.1 开发环境

| 类别 | 要求 | 说明 |
|------|------|------|
| **操作系统** | Windows / macOS / Linux | 开发者本地环境 |
| **Python** | 3.10+ | kinit-api 和 kinit-task 运行环境 |
| **Node.js** | >=18 <19 | kinit-admin 构建环境 |
| **HBuilderX** | 最新版 | kinit-uni 小程序开发工具 |
| **Docker** | 最新版 | 本地 MySQL / Redis / MongoDB 环境 |
| **Git** | 最新版 | 版本控制 |
| **IDE** | VS Code / PyCharm | 代码编辑 |
| **微信开发者工具** | 最新版 | 小程序调试预览 |

### 2.2 服务器资源（生产环境）

#### 2.2.1 方案 A：ChatLaw 云端 API（推荐 MVP 阶段）

| 资源 | 规格 | 数量 | 用途 |
|------|------|------|------|
| 云服务器 | 4核8G, 100G SSD | 1台 | 部署 kinit-api + kinit-task |
| 云服务器 | 2核4G, 50G SSD | 1台 | 部署 kinit-admin（Nginx 静态托管） |
| MySQL | 2核4G, 200G | 1实例 | 业务数据存储 |
| Redis | 2核4G | 1实例 | 缓存 + 消息队列 |
| MongoDB | 2核4G, 100G | 1实例 | 操作审计日志 |
| OSS 对象存储 | 标准存储 | 按量 | 图片/文件存储（复用现有阿里云 OSS） |
| SSL 证书 | 免费/商用 | 1个 | HTTPS |
| 域名 | - | 1个 | 备案域名 |

> 方案 A 说明：AI 调用走 ChatLaw 云端 API（`api.chatlaw.ai`），无需 GPU 服务器。适用于 MVP 快速上线。

#### 2.2.2 方案 B：ChatLaw 本地 GPU 部署（推荐规模化阶段）

在方案 A 基础上**额外增加**：

| 资源 | 规格 | 数量 | 用途 |
|------|------|------|------|
| **GPU 云服务器** | **NVIDIA A10 24GB / T4 16GB / A100 40GB** | **1台** | ChatLaw 模型推理服务 |
| 或自建 GPU 工作站 | RTX 4090 24GB 起步 | 1台 | ChatLaw 模型推理服务 |

**GPU 服务器规格详解：**

| 配置项 | ChatLaw-13B (int8) | ChatLaw2-MoE (int8) | ChatLaw2-MoE (fp16) |
|--------|--------------------|--------------------|--------------------|
| GPU 显存 | 8GB | 16GB | 32GB+ |
| 推荐 GPU | T4 / RTX 3070 | A10 / RTX 4090 | A100 / 2×RTX 4090 |
| 内存 | 16GB | 32GB | 64GB |
| 存储 | 50GB SSD | 100GB SSD | 100GB SSD |
| 推理延迟 | ~2s/次 | ~3s/次 | ~2s/次 |
| 并发能力 | 低（1-2并发） | 中（3-5并发） | 较高（5-10并发） |
| 月费参考 | ~800-1,500 元 | ~1,500-3,000 元 | ~3,000-8,000 元 |

> 注：GPU 月费参考阿里云竞价实例价格。int8 量化可在降低精度代价下大幅减少显存占用，是生产环境的折中方案。

### 2.3 第三方服务资源 |

### 2.3 第三方服务资源

| 服务 | 说明 | 用途 |
|------|------|------|
| **ChatLaw 大模型** | 法律垂直领域大模型 API | AI 分析报告、AI 对话、文书生成 |
| 阿里云短信 | 已有集成 | 验证码、预约通知 |
| 微信支付 | 需新增接入 | 服务购买、文书购买 |
| 微信小程序 | 需注册 + 认证 | 移动端载体 |
| 微信开放平台 | 已有集成 | 微信登录 |

> **关于 ChatLaw 大模型**：ChatLaw 是面向法律领域的大语言模型，擅长法律条文引用、责任分析、赔偿计算、法律文书撰写。对接方式通常为 REST API 调用，需确认具体 API 接口规范（base URL、认证方式、请求/响应格式）。如果 ChatLaw 不可用，备选方案为通用的 Claude API 或 GPT API + 法律知识库 RAG 方案。

---

## 三、数据库新增模型设计

基于现有 `BaseModel`（id, create_datetime, update_datetime, delete_datetime, is_delete 软删除），新增以下 8 个模型：

### 3.1 法律服务 (`kinit_service_product`)

| 字段 | 类型 | 说明 |
|------|------|------|
| name | String(100) | 服务名称 |
| category | String(50) | 分类：ai_analysis / compensation / document / lawyer / package |
| icon | String(255) | 图标 |
| description | Text | 服务描述 |
| cover_image | String(500) | 封面图 |
| tags | JSON | 标签列表 |
| original_price | Decimal(10,2) | 原价 |
| current_price | Decimal(10,2) | 现价 |
| price_unit | String(20) | 计价单位：次/份/半小时/套 |
| is_active | Boolean | 是否上架 |
| sort_order | Integer | 排序 |
| detail_content | Text | 服务详情（富文本） |

### 3.2 律师信息 (`kinit_lawyer`)

| 字段 | 类型 | 说明 |
|------|------|------|
| name | String(50) | 姓名 |
| avatar | String(500) | 头像 |
| title | String(100) | 职称（合伙人/资深律师/执业律师） |
| specialties | JSON | 擅长领域标签 [交通事故, 保险理赔] |
| experience_years | Integer | 执业年限 |
| rating | Float | 评分（1-5） |
| cases_count | Integer | 服务案件数 |
| win_rate | Float | 胜率（百分比） |
| intro | Text | 个人简介 |
| consultation_fee | Decimal(10,2) | 咨询费（元/半小时） |
| is_active | Boolean | 是否在岗 |
| sort_order | Integer | 排序 |

### 3.3 律师预约 (`kinit_appointment`)

| 字段 | 类型 | 说明 |
|------|------|------|
| user_id | FK→vadmin_auth_user | 预约用户 |
| lawyer_id | FK→kinit_lawyer | 预约律师 |
| appointment_type | String(20) | 电话咨询 / 微信视频 / 线下面谈 |
| appointment_time | DateTime | 预约时间 |
| case_level | String(10) | 案件分级：simple / normal / complex |
| user_name | String(50) | 用户姓名（冗余） |
| user_phone | String(11) | 用户电话（冗余） |
| description | Text | 补充说明 |
| status | String(20) | pending / confirmed / completed / cancelled |

### 3.4 案件/咨询记录 (`kinit_case_record`)

| 字段 | 类型 | 说明 |
|------|------|------|
| user_id | FK→vadmin_auth_user | 用户 |
| case_type | String(50) | 事故类型（追尾/侧面碰撞/正面/行人/多车） |
| accident_time | DateTime | 事故时间 |
| accident_location | String(255) | 事故地点 |
| user_role | String(20) | 用户角色（甲方/乙方/乘客/行人） |
| injury_level | String(20) | 受伤程度 |
| responsibility | String(20) | 责任认定 |
| description | Text | 事故描述 |
| insurance_info | String(255) | 保险信息 |
| photos | JSON | 上传的照片 URL 列表 |
| ai_analysis | JSON | AI 分析结果（责任划分/赔付测算/建议） |

### 3.5 法律文书 (`kinit_document`)

| 字段 | 类型 | 说明 |
|------|------|------|
| user_id | FK→vadmin_auth_user | 生成用户 |
| case_id | FK→kinit_case_record | 关联案件（可空） |
| doc_type | String(50) | settlement / claim / statement / evidence / disability |
| doc_title | String(100) | 文书标题 |
| doc_content | Text | 文书完整内容（替换变量后的） |
| template_id | FK→kinit_doc_template | 使用的模板 |
| variables | JSON | 填充的变量值 |
| price | Decimal(10,2) | 实际支付金额 |

### 3.6 文书模板 (`kinit_doc_template`)

| 字段 | 类型 | 说明 |
|------|------|------|
| name | String(100) | 模板名称 |
| doc_type | String(50) | 类型 |
| template_content | Text | 模板内容（含变量占位符） |
| variables_schema | JSON | 变量定义 schema |
| price | Decimal(10,2) | 单价 |
| is_active | Boolean | 是否启用 |

### 3.7 AI 聊天会话 (`kinit_chat_session`)

| 字段 | 类型 | 说明 |
|------|------|------|
| user_id | FK→vadmin_auth_user | 用户 |
| title | String(100) | 会话标题 |
| messages | JSON | 聊天记录 [{role, content, time}] |
| is_active | Boolean | 是否活跃 |

### 3.8 订单/支付 (`kinit_order`)

| 字段 | 类型 | 说明 |
|------|------|------|
| user_id | FK→vadmin_auth_user | 用户 |
| order_no | String(50) | 订单编号 |
| product_type | String(50) | 商品类型 |
| product_id | Integer | 商品 ID |
| product_name | String(100) | 商品名称 |
| amount | Decimal(10,2) | 金额 |
| status | String(20) | unpaid / paid / refunded / cancelled |
| pay_time | DateTime | 支付时间 |
| pay_method | String(20) | 微信支付 |

### 3.9 轮播/通知 (`kinit_banner_notice`)

| 字段 | 类型 | 说明 |
|------|------|------|
| type | String(20) | banner / notice |
| title | String(100) | 标题 |
| content | Text | 内容 |
| image_url | String(500) | 图片 URL（轮播用） |
| link_url | String(500) | 跳转链接 |
| is_active | Boolean | 是否启用 |
| sort_order | Integer | 排序 |

---

## 四、后端（kinit-api）修改内容

### 4.1 新增 API 模块

按照现有 `apps/vadmin/<module>/` 的 4 层结构（views / crud / models / schemas + params），新增以下模块：

| 模块 | 路由前缀 | 核心接口 | 说明 |
|------|----------|----------|------|
| **service** | `/vadmin/service` | CRUD 服务/套餐；首页数据聚合 | 服务管理（小程序端调用 + 管理端调用） |
| **lawyer** | `/vadmin/lawyer` | CRUD 律师；律师筛选；律师详情 | 律师管理 |
| **appointment** | `/vadmin/appointment` | 创建预约；用户预约列表；管理端确认/取消 | 预约管理 |
| **case** | `/vadmin/case` | 创建案件 + AI 分析；用户案件列表；详情 | 案件管理 |
| **document** | `/vadmin/document` | 模板管理 CRUD；文书生成；文书列表；详情 | 文书管理 |
| **chat** | `/vadmin/chat` | 创建/获取会话；发送消息（SSE 流式）；历史记录 | AI 对话（需 SSE 支持） |
| **order** | `/vadmin/order` | 创建订单；支付回调；订单列表 | 订单支付管理 |
| **banner** | `/vadmin/banner` | 轮播和通知的 CRUD | 内容运营 |

### 4.2 ChatLaw 大模型集成层

在 `utils/` 下新增 `ai/` 包：

```
utils/ai/
├── __init__.py
├── chatlaw_client.py      # ChatLaw API 客户端（HTTP 调用 + 重试 + 超时）
├── prompts/
│   ├── analysis.py         # 事故分析 prompt 模板
│   ├── compensation.py     # 赔付测算 prompt 模板
│   ├── chat.py             # 对话 prompt 模板（含 system prompt）
│   └── document.py         # 文书生成 prompt 模板
└── stream.py               # SSE 流式响应封装
```

**核心 AI 调用场景：**

| 场景 | 输入 | 输出 | 调用方式 |
|------|------|------|----------|
| 事故责任分析 | 事故类型/经过/角色/受伤情况 | 责任划分比例 + 法律依据 + 标签 | 标准请求 |
| 赔付金额测算 | 受伤情况/医疗费/误工信息 | 分项金额 + 法律依据 + 总计 | 标准请求 |
| 处理建议 | 分析结果 + 赔付结果 | 分步处理建议列表 | 在分析中一并返回 |
| 文书生成 | 模板变量 + 事故信息 | 完整填充的文书内容 | 标准请求 |
| AI 对话 | 用户消息 + 历史上下文 | 法律建议回复 | SSE 流式 |

### 4.3 系统设置扩展

在现有 `vadmin_system_settings` 中新增 ChatLaw 配置项：

| 配置键 | 说明 |
|--------|------|
| `chatlaw_api_url` | ChatLaw API 地址 |
| `chatlaw_api_key` | API 密钥 |
| `chatlaw_model` | 模型名称 |
| `chatlaw_max_tokens` | 最大输出 token |
| `chatlaw_temperature` | 温度参数 |

### 4.4 URL 路由注册

在 `application/urls.py` 中新增 7 个路由注册：

```python
# 新增路由
("/vadmin/service", "apps.vadmin.service.views", "服务管理"),
("/vadmin/lawyer", "apps.vadmin.lawyer.views", "律师管理"),
("/vadmin/appointment", "apps.vadmin.appointment.views", "预约管理"),
("/vadmin/case", "apps.vadmin.case.views", "案件管理"),
("/vadmin/document", "apps.vadmin.document.views", "文书管理"),
("/vadmin/chat", "apps.vadmin.chat.views", "AI对话"),
("/vadmin/order", "apps.vadmin.order.views", "订单管理"),
("/vadmin/banner", "apps.vadmin.banner.views", "内容运营"),
```

### 4.5 中间件调整

- 现有 JWT 认证机制**无需修改**，新增接口复用 `FullAdminAuth` 或 `AllUserAuth` 依赖
- AIM 对话接口的流式响应需要在中间件中跳过标准 JSON 响应包装

### 4.6 requirements.txt 新增依赖

```
sse-starlette==1.8.2     # SSE 服务端推送
httpx==0.27.0            # ChatLaw API 异步 HTTP 调用
wechatpayv3==0.3.0       # 微信支付 V3 SDK
```

---

## 五、移动端（kinit-uni）修改内容

### 5.1 方案选择

现有 kinit-uni 基于 Vue 2 + uView UI 2.0，技术栈较旧且 uView 2.0 已停止维护。有两种方案：

| 方案 | 说明 | 工期影响 |
|------|------|----------|
| **方案 A（推荐）**：基于 kinit-uni 重构 | 保留现有登录/个人信息/问题反馈，新增业务页面。使用 uView 2.0 + uni-ui | 基准工期 |
| **方案 B**：新建 uni-app 3.0 项目 | 使用 Vue 3 + TS + uni-ui，技术栈更现代 | +15 天额外工期 |

**推荐方案 A**，理由：复用现有登录认证体系、Token 管理、通用工具函数，减少返工。

### 5.2 新增/修改页面清单

| 页面路径 | 对应 index.html | 说明 | 类型 |
|----------|----------------|------|------|
| `pages/index.vue` | 首页 | **重构**：改为服务展示 + 快捷入口 + 轮播 + 律师推荐 | 修改 |
| `pages/work/index.vue` | - | **废弃**：改为法律服务列表页 | 修改 |
| `pages/mine/index.vue` | 个人中心 | **扩展**：增加咨询记录、我的文书、我的预约入口 | 修改 |
| `pages/service/list.vue` | 全部核心服务 | 服务列表 + 分类 | 新增 |
| `pages/service/detail.vue` | - | 服务详情 | 新增 |
| `pages/case/input.vue` | 事故信息录入 | 图片上传 + 表单 + 语音录入 | 新增 |
| `pages/case/result.vue` | AI分析报告 | 责任分析图表 + 赔付表格 + 建议列表 | 新增 |
| `pages/chat/index.vue` | AI对话咨询 | WebSocket 或 SSE 实时对话 | 新增 |
| `pages/doc/list.vue` | 文书生成 | 文书模板列表 | 新增 |
| `pages/doc/preview.vue` | 文书预览弹窗 | 变量填充后的预览 | 新增 |
| `pages/lawyer/list.vue` | 律师列表 | 筛选 + 列表 + 评分 | 新增 |
| `pages/lawyer/detail.vue` | 律师详情 | 律师信息 + 预约入口 | 新增 |
| `pages/appointment/create.vue` | 律师预约 | 案件分级 + 表单 + 提交 | 新增 |
| `pages/order/list.vue` | 我的订单 | 订单列表 + 状态筛选 | 新增 |
| `pages/record/list.vue` | 咨询记录 | 咨询历史列表 | 新增 |
| `pages/record/detail.vue` | 记录详情 | 案件详情 + AI 结果回看 | 新增 |

### 5.3 新增 API 调用

在 `common/request/api/` 下新增：

```
api/
├── service.js       # 服务/套餐 API
├── lawyer.js        # 律师 API
├── appointment.js   # 预约 API
├── case.js          # 案件 API
├── document.js      # 文书 API
├── chat.js          # AI 对话 API（SSE）
├── order.js         # 订单 API
└── banner.js        # 轮播/通知 API
```

### 5.4 pages.json 修改

- 新增页面路径注册
- TabBar 调整：首页 / 服务 / AI咨询 / 律师 / 我的（替换现有单调的首页/工作台/我的）

### 5.5 功能增强

| 功能 | 实现方式 |
|------|----------|
| 图片上传 | `uni.chooseImage` + `uni.uploadFile` → kinit-api OSS |
| 语音录入 | `uni.getRecorderManager` → 录音 → 语音识别 API 或直接上传音频 |
| AI 流式对话 | SSE EventSource 或 `uni.request` + 流式解析 |
| 文书预览 | 富文本渲染（`rich-text` 组件） |
| 微信支付 | `uni.requestPayment` + 后端统一下单 |
| 拨打电话 | `uni.makePhoneCall` |

---

## 六、管理后台（kinit-admin）修改内容

### 6.1 新增管理页面

在 `src/views/Vadmin/` 下新增：

| 页面 | 路由 | 功能 |
|------|------|------|
| `Service/Service.vue` | `/vadmin/service` | 服务 CRUD + 上架/下架 + 排序 |
| `Service/Package.vue` | `/vadmin/service/package` | 套餐 CRUD |
| `Lawyer/Lawyer.vue` | `/vadmin/lawyer` | 律师 CRUD + 头像上传 |
| `Appointment/Appointment.vue` | `/vadmin/appointment` | 预约列表 + 确认/取消/完成 |
| `Case/Case.vue` | `/vadmin/case` | 案件记录查看 + 详情 |
| `Document/Template.vue` | `/vadmin/document/template` | 文书模板 CRUD + 变量配置 |
| `Document/Document.vue` | `/vadmin/document` | 文书订单查看 |
| `Chat/Session.vue` | `/vadmin/chat` | 会话记录查看（只读） |
| `Order/Order.vue` | `/vadmin/order` | 订单列表 + 退款处理 |
| `Banner/Banner.vue` | `/vadmin/banner` | 轮播图 CRUD + 通知 CRUD |
| `System/Settings/AI.vue` | `/vadmin/system/settings/ai` | ChatLaw 大模型配置 |

### 6.2 新增 API 层（前端）

在 `src/api/vadmin/` 下新增：

```
api/vadmin/
├── service/
│   ├── index.ts      # 服务 API
│   └── types.ts
├── lawyer/
│   ├── index.ts      # 律师 API
│   └── types.ts
├── appointment/
│   ├── index.ts      # 预约 API
│   └── types.ts
├── case/
│   ├── index.ts      # 案件 API
│   └── types.ts
├── document/
│   ├── index.ts      # 文书 API
│   └── types.ts
├── chat/
│   ├── index.ts      # 对话 API
│   └── types.ts
├── order/
│   ├── index.ts      # 订单 API
│   └── types.ts
└── banner/
    ├── index.ts      # 轮播 API
    └── types.ts
```

### 6.3 菜单配置

通过后台菜单管理动态添加，权限标识按现有规范：

```
系统管理
├── 服务管理          service.product
├── 套餐管理          service.package
├── 律师管理          lawyer.lawyer
├── 预约管理          appointment.appointment
├── 案件记录          case.case
├── 文书模板          document.template
├── 文书记录          document.document
├── AI会话记录        chat.session
├── 订单管理          order.order
├── 轮播通知          banner.banner
└── AI配置            system.settings.ai
```

---

## 七、kinit-task 修改内容

### 7.1 新增定时任务

| 任务 | 触发策略 | 说明 |
|------|----------|------|
| 预约即将开始提醒 | cron: `0 */30 * * *` | 每 30 分钟检查即将开始的预约，发送短信提醒 |
| 订单超时自动取消 | cron: `0 */10 * * *` | 每 10 分钟检查未支付订单，超过 30 分钟自动取消 |
| 会话清理 | cron: `0 3 * * *` | 每天凌晨清理 90 天前的非活跃会话 |

### 7.2 新增任务类

在 `tasks/` 下新增：

```
tasks/
├── appointment_remind/
│   └── main.py       # 预约提醒任务
├── order_timeout/
│   └── main.py       # 订单超时取消
└── session_clean/
    └── main.py       # 会话清理
```

---

## 八、工期与进度计划

### 8.1 总体工期：**12 周（约 3 个月）**

### 8.2 分阶段计划

#### 第一阶段：基础设施 + 数据模型（第 1-2 周）

| 任务 | 工时 | 负责人 |
|------|------|--------|
| 数据库表设计评审 | 1 天 | 全栈 + 产品 |
| 编写 Alembic 迁移脚本 | 2 天 | 后端 |
| 后端模型 + CRUD 基类搭建（8 个模块） | 5 天 | 后端 |
| ChatLaw API 调研 + 联调测试 | 2 天 | 后端 |

#### 第二阶段：后端 API 开发（第 3-5 周）

| 任务 | 工时 | 负责人 |
|------|------|--------|
| 服务/套餐模块 API | 2 天 | 后端 |
| 律师模块 API | 2 天 | 后端 |
| 预约模块 API | 2 天 | 后端 |
| 案件模块 API + AI 分析集成 | 3 天 | 后端 |
| 文书模板 + 生成 API | 2 天 | 后端 |
| AI 对话 API（SSE 流式） | 3 天 | 后端 |
| 订单 API + 微信支付集成 | 3 天 | 后端 |
| 轮播/通知 API | 1 天 | 后端 |
| 单元测试 + 接口联调 | 3 天 | 后端 |

#### 第三阶段：管理后台开发（第 4-6 周）

| 任务 | 工时 | 负责人 |
|------|------|--------|
| 服务/套餐管理页面 | 3 天 | 前端 |
| 律师管理页面 | 2 天 | 前端 |
| 预约管理页面 | 2 天 | 前端 |
| 案件记录页面 | 1.5 天 | 前端 |
| 文书模板管理页面 | 2 天 | 前端 |
| 文书/订单/会话记录页面 | 2 天 | 前端 |
| 轮播/通知管理页面 | 1.5 天 | 前端 |
| AI 配置页面 | 1 天 | 前端 |
| 菜单权限配置 + 联调 | 1 天 | 全栈 |

#### 第四阶段：移动端开发（第 5-9 周）

| 任务 | 工时 | 负责人 |
|------|------|--------|
| 首页重构（服务展示 + 轮播 + 推荐） | 3 天 | 前端 |
| 事故信息录入页（表单 + 图片上传 + 语音） | 3 天 | 前端 |
| AI 分析报告页（图表 + 赔付表 + 建议） | 3 天 | 前端 |
| AI 对话页（SSE 流式消息） | 4 天 | 前端 |
| 文书模板列表 + 预览页 | 3 天 | 前端 |
| 律师列表 + 详情 + 预约页 | 4 天 | 前端 |
| 个人中心扩展（记录/文书/订单/预约） | 3 天 | 前端 |
| 微信支付集成 | 2 天 | 前端 |
| 微信小程序调试 + 适配 | 3 天 | 前端 |

#### 第五阶段：定时任务 + 集成测试（第 9-10 周）

| 任务 | 工时 | 负责人 |
|------|------|--------|
| 预约提醒任务 | 1.5 天 | 后端 |
| 订单超时取消任务 | 1 天 | 后端 |
| 会话清理任务 | 0.5 天 | 后端 |
| 全链路集成测试 | 3 天 | 全栈 |
| Bug 修复 | 4 天 | 全栈 |

#### 第五阶段附：大模型部署（与第五阶段部分并行，第 10 周）

> 此阶段根据选择的 AI 方案不同而有差异。**方案 A（云端 API）此阶段可跳过**。

| 任务 | 工时 | 负责人 | 方案 |
|------|------|--------|------|
| GPU 服务器选购 + 环境初始化 | 1 天 | 后端 | 方案 B |
| ChatLaw 模型下载 + 部署（web.py） | 1.5 天 | 后端 | 方案 B |
| GPU 推理性能压测 + 参数调优 | 1 天 | 后端 | 方案 B |
| kinit-api ↔ ChatLaw 本地服务联调 | 1 天 | 后端 | 方案 B |
| ChatLaw 本地服务 Docker 化 | 1 天 | 后端 | 方案 B |
| ChatLaw 云端 API 审批 + 接入联调 | 1 天 | 后端 | 方案 A |

**ChatLaw 模型本地部署详细步骤：**

```bash
# 1. GPU 服务器环境准备
nvidia-smi                          # 验证 GPU 可用
conda create -n chatlaw python=3.11
conda activate chatlaw

# 2. 安装 ChatLaw
pip install git+https://gitee.com/lishangjing2024/ChatLaw.git

# 3. 下载模型权重到 /data/models/chatlaw/
# 从 HuggingFace/ModelScope 下载 ChatLaw2-MoE

# 4. 启动推理服务（PyTorch 路线，监听 5000 端口）
chatlaw server pt --host 0.0.0.0 --port 5000 --model /data/models/chatlaw

# 5. 验证服务
curl -X POST http://localhost:5000/api/chat \
  -H "Content-Type: application/json" \
  -d '{"question": "追尾事故责任如何划分？", "mode": "专业"}'

# 6. Docker 化（可选，便于统一管理）
# 编写 Dockerfile，将 ChatLaw 服务打包为容器
# 在 docker-compose.yml 中新增 kinit-chatlaw 服务
```

**GPU 选型决策树：**

```
预算充足（月费 >5000）？ ──是──→ A100 40GB（fp16 精度，最佳效果）
     │
     否
     │
并发需求 >5 并发？ ──是──→ A10 24GB × 2（int8，负载均衡）
     │
     否
     │
显存 16GB+？ ──是──→ RTX 4090 / A10 24GB（int8，推荐）
     │
     否
     │
    └──→ RTX 3070/T4（ChatLaw-13B int8，折中方案）
```

#### 第六阶段：部署上线（第 11-12 周）

| 任务 | 工时 | 负责人 |
|------|------|--------|
| Docker Compose 生产配置（含 ChatLaw 容器） | 2.5 天 | 后端 |
| 服务器环境搭建 + 安全配置 | 2 天 | 后端 |
| **数据迁移（详见下方）** | **2 天** | 后端 |
| 域名 + SSL + 备案 | 2 天 | 运维 |
| 微信小程序审核提交 | 1 天 | 前端 |
| 生产环境部署 + 冒烟测试 | 2 天 | 全栈 |
| 上线监控 + 告警配置 | 1 天 | 全栈 |

---

### 8.3 数据部署迁移策略

#### 8.3.1 环境拓扑

```
┌─────────────────────────────────────────────────────────┐
│  开发环境 (Dev)         测试/预发环境 (Staging)     生产环境 (Prod)
│  本地 Docker             云服务器                     云服务器
│                                                         
│  177.8.0.x 子网         内网 IP                      公网/内网双IP
│  debug=True              debug=False                  debug=False
│  数据为模拟数据           数据已脱敏                   真实生产数据
│  GPU: 无                 GPU: T4(可选)                GPU: A10/A100
└─────────────────────────────────────────────────────────┘
```

#### 8.3.2 数据迁移流程

```
第一阶段：数据库结构迁移（Alembic）
─────────────────────────────────────
开发环境 → 生成 Alembic 迁移脚本 → 版本控制
                                     │
                    ┌────────────────┼────────────────┐
                    ▼                ▼                ▼
               测试环境执行      预发环境执行      生产环境执行
               alembic upgrade   alembic upgrade   alembic upgrade
                    │                │                │
                    ▼                ▼                ▼
               自动化测试验证    人工验收验证      灰度验证 + 监控

第二阶段：初始数据迁移
─────────────────────────────────────
现有数据 → mysqldump 导出 → 数据脱敏 → 导入测试/预发环境
                                           │
                                           ▼
                                      验证数据完整性
                                      （表行数校验 + 抽样比对）

第三阶段：存量业务数据迁移（如适用）
─────────────────────────────────────────
旧系统数据 → ETL 脚本清洗 → 格式转换 → 批量导入新表
                                          │
                                          ▼
                                     数据一致性校验
                                     （逐表对比 + 外键完整性检查）

第四阶段：生产环境切换（灰度策略）
─────────────────────────────────────
                                                         
  DNS/负载均衡                                           
       │                                                 
       ├── 90% → 旧服务（或无，全新部署）                 
       └── 10% → 新服务 → 监控（15分钟）                 
            │                                            
            └── 正常 → 逐步提升至 100%                    
            └── 异常 → 回滚                               
```

#### 8.3.3 数据库迁移命令

```bash
# 1. 开发环境生成迁移脚本
cd kinit-api
alembic -n dev revision --autogenerate -m "add legal service models"
alembic -n dev upgrade head

# 2. 测试环境执行迁移（先备份）
mysqldump -h test-db -u root -p kinit > backup_test_$(date +%Y%m%d).sql
alembic -n pro upgrade head

# 3. 生产环境执行迁移（低峰期 + 备份 + 回滚方案）
mysqldump -h prod-db -u root -p kinit > backup_prod_$(date +%Y%m%d).sql
alembic -n pro upgrade head

# 4. 回滚方案（如遇问题）
alembic -n pro downgrade -1      # 回滚最近一次迁移
# 极端情况：mysql -h prod-db -u root -p kinit < backup_prod_XXXXXX.sql
```

#### 8.3.4 数据迁移风险矩阵

| 风险 | 概率 | 影响 | 预防措施 | 应急方案 |
|------|------|------|----------|----------|
| 迁移脚本兼容性问题 | 中 | 高 | 先在测试环境完整执行 | 回滚 + 数据恢复 |
| 迁移导致锁表 | 低 | 高 | 低峰期执行 + 分批迁移 | 终止迁移 + 回滚 |
| 数据丢失 | 低 | 极高 | 迁移前全量备份 | 从备份恢复 |
| 数据格式不一致 | 中 | 中 | 开发/测试环境用同版本 MySQL | ETL 脚本修正 |
| 外键约束冲突 | 低 | 中 | 迁移前检查 + 顺序执行 | 手动修复 + 重新迁移 |

#### 8.3.5 大模型部署迁移（ChatLaw 本地部署专用）

```
开发环境（无GPU）              生产环境（GPU）
                                                         
┌─────────────────┐           ┌─────────────────────┐
│ Mock AI 客户端   │           │ ChatLaw 推理服务     │
│ (Claude/GPT API) │  ─切换→  │ (本地 GPU :5000)    │
│                 │           │                     │
│ 开发联调用       │           │ ChatLaw2-MoE (int8) │
│ 快速验证业务     │           │ 真实法律推理         │
└─────────────────┘           └─────────────────────┘

切换步骤：
1. 停用 Mock AI 客户端配置
2. 修改 kinit-api 配置：
   chatlaw_api_url = "http://kinit-chatlaw:5000"
   chatlaw_api_key = ""（本地无需）
3. 启动 ChatLaw Docker 容器
4. 执行冒烟测试（发送 5 个标准法律问题，验证响应正确性）
5. 灰度切换（10% → 50% → 100% 流量）
```

#### 8.3.6 Docker Compose 生产配置（含 ChatLaw 容器）

```yaml
# docker-compose.prod.yml 新增服务
version: "3"
services:
  # === 新增 ChatLaw 推理服务（方案 B 专用） ===
  kinit-chatlaw:
    container_name: kinit-chatlaw
    restart: always
    build:
      context: ./docker_env/kinit-chatlaw
      dockerfile: Dockerfile
    ports:
      - "5000:5000"
    environment:
      TZ: "Asia/Shanghai"
      CHATLAW_MODEL_PATH: "/data/models/chatlaw-moe"
    volumes:
      - ./models/chatlaw:/data/models/chatlaw
    deploy:
      resources:
        reservations:
          devices:
            - driver: nvidia
              count: 1
              capabilities: [gpu]
    networks:
      kinit_network:
        ipv4_address: "177.8.0.8"

  # === 现有服务保持不变，仅更新依赖 ===
  kinit-api:
    depends_on:
      - kinit-chatlaw  # 新增依赖
    environment:
      - CHATLAW_API_URL=http://kinit-chatlaw:5000  # 新增环境变量
```

#### 8.3.7 ChatLaw Dockerfile（方案 B 专用）

```dockerfile
# docker_env/kinit-chatlaw/Dockerfile
FROM nvidia/cuda:12.1-runtime-ubuntu22.04

RUN apt-get update && apt-get install -y python3.11 python3-pip
RUN pip install git+https://gitee.com/lishangjing2024/ChatLaw.git

WORKDIR /app
COPY ./models /data/models

EXPOSE 5000
CMD ["chatlaw", "server", "pt", "--host", "0.0.0.0", "--port", "5000"]
```

---

## 九、人力资源需求

### 9.1 最小可行团队（3 人）

| 角色 | 人数 | 职责 | 技能要求 |
|------|------|------|----------|
| **全栈开发（后端为主）** | 1 人 | kinit-api 开发、ChatLaw 集成、kinit-task 开发、数据库设计、部署 | Python / FastAPI / SQLAlchemy / Docker |
| **前端开发（管理后台 + 移动端）** | 1 人 | kinit-admin 后台页面、kinit-uni 移动端开发 | Vue 3 + TS + Element Plus / uni-app + Vue 2 |
| **产品/测试** | 1 人 | 需求整理、UI 验收、功能测试、小程序审核 | 产品原型设计、测试用例编写 |

### 9.2 推荐团队配置（4-5 人）

| 角色 | 人数 | 职责 |
|------|------|------|
| 后端开发 | 1 人 | API + AI 集成 + 任务调度 |
| 管理后台前端 | 1 人 | kinit-admin 全部新增页面 |
| 移动端前端 | 1 人 | kinit-uni 全部新增页面 + 小程序适配 |
| UI 设计师 | 0.5 人 | 移动端视觉设计（兼职 2-3 周） |
| 产品/测试 | 1 人 | 需求 + 验收 |

---

## 十、经费预算

### 10.1 人力成本

| 角色 | 工期 | 月薪参考（元） | 小计 |
|------|------|---------------|------|
| 全栈/后端开发 | 3 个月 | 15,000 - 25,000 | 45,000 - 75,000 |
| 前端开发 | 3 个月 | 12,000 - 22,000 | 36,000 - 66,000 |
| 产品/测试 | 2 个月（兼职） | 10,000 - 18,000 | 20,000 - 36,000 |
| UI 设计师（可选） | 0.5 个月 | 12,000 - 20,000 | 6,000 - 10,000 |
| **人力合计** | | | **107,000 - 187,000 元** |

> 以上为参考区间。如果是内部团队自有人员，人力成本可视为已覆盖。外包团队价格通常上浮 1.5-2 倍。

### 10.2 基础设施成本（年付估算）

#### 方案 A：ChatLaw 云端 API（无需 GPU）

| 项目 | 规格 | 月费（元） | 年费（元） |
|------|------|-----------|-----------|
| API 服务器 | 4核8G | ~400 | ~4,800 |
| 前端服务器 | 2核4G | ~200 | ~2,400 |
| MySQL 云数据库 | 2核4G | ~500 | ~6,000 |
| Redis | 2核4G | ~300 | ~3,600 |
| MongoDB | 2核4G | ~400 | ~4,800 |
| OSS 对象存储 | 50G | ~50 | ~600 |
| 域名 | - | - | ~100 |
| SSL 证书 | 免费 | 0 | 0 |
| **合计** | | **~1,850/月** | **~22,300/年** |

#### 方案 B：ChatLaw 本地 GPU 部署

在方案 A 基础上增加 GPU 服务器：

| 新增项目 | 规格 | 月费（元） | 年费（元） |
|----------|------|-----------|-----------|
| GPU 服务器（int8 量化） | A10 24GB / 16核32G | ~1,500-3,000 | ~18,000-36,000 |
| GPU 服务器（fp16 精度） | A100 40GB / 16核64G | ~3,000-8,000 | ~36,000-96,000 |
| **方案 A + GPU(int8) 合计** | | **~3,350-4,850/月** | **~40,300-58,300/年** |
| **方案 A + GPU(fp16) 合计** | | **~4,850-9,850/月** | **~58,300-118,300/年** |

> 以上按阿里云标准价格估算。如果使用 Docker Compose 自建在一台高配服务器上（如 8核16G），月费约 800-1200 元，可节省数据库独立实例费用。GPU 方面，自建 RTX 4090 工作站一次性投入约 2-3 万元，长期使用更经济。

### 10.3 第三方服务成本

| 服务 | 计费方式 | 月预估（元） | 年费（元） |
|------|----------|-------------|-----------|
| ChatLaw API | 按 token 计费 | 1,000 - 5,000 | 12,000 - 60,000 |
| 阿里云短信 | 0.045 元/条 | 100 - 500 | 1,200 - 6,000 |
| 微信小程序认证 | 300 元/年 | - | 300 |
| 微信支付手续费 | 0.6% 交易额 | 按实际 | 按实际 |
| **第三方合计** | | **1,400 - 6,000/月** | **13,500 - 66,300/年** |

### 10.4 总预算汇总

| 类别 | 最低预算（方案 A 云端API） | 中等预算（方案 B int8 GPU本地） | 高端预算（方案 B fp16 GPU本地） |
|------|--------------------------|-------------------------------|-------------------------------|
| 人力成本 | 107,000 元 | 107,000 元 | 187,000 元 |
| 基础设施（首年） | 22,300 元 | 40,300 元 | 58,300 元 |
| 第三方服务（首年） | 13,500 元 | 13,500 元 | 66,300 元 |
| **总计（首年）** | **~142,800 元** | **~160,800 元** | **~311,600 元** |

> **推荐路径**：MVP 阶段用方案 A（~14.3 万）快速上线验证业务 → 规模化后切换到方案 B int8（额外增加 GPU 服务器月费约 1,500-3,000 元/月），逐步过渡。

> 注：如果 ChatLaw 有免费额度或可谈合作价，第三方成本可大幅降低。如果使用 OpenAI/Claude API 替代，成本类似。

---

## 十一、风险与应对

| 风险 | 概率 | 影响 | 应对措施 |
|------|------|------|----------|
| ChatLaw API 不稳定或不可用 | 中 | 高 | 准备备选方案（Claude API + RAG 法律知识库）；架构上 AI 调用层已解耦可快速切换 |
| ChatLaw 本地部署 GPU 资源紧张 | 中 | 中 | 使用 int8 量化降低显存需求；或租用云端 GPU 实例临时扩容 |
| GPU 服务器采购/交付延迟 | 低 | 中 | 提前 3-4 周启动采购流程；备选阿里云 GPU 竞价实例 |
| 微信小程序审核不通过 | 中 | 中 | 提前了解类目要求（法律咨询类需资质），准备备选 H5 方案 |
| 工期延误 | 中 | 中 | 优先交付核心流程（AI 分析 + 文书），律师预约和支付可二期迭代 |
| uView 2.0 兼容性问题 | 低 | 低 | 如遇严重问题，可降级为 uni-ui 或手写组件 |
| 法律合规风险 | 中 | 高 | AI 输出需显著标注「仅供参考」，最终意见以律师为准 |
| 数据迁移丢失/损坏 | 低 | 极高 | 迁移前全量备份；先在测试环境验证；低峰期执行；每步可回滚 |
| 生产环境与开发环境差异 | 中 | 中 | 使用 Docker 统一环境；Alembic 管理数据库版本；预发环境预演 |
| 大模型推理延迟影响用户体验 | 中 | 中 | 使用 SSE 流式响应降低感知延迟；int8 量化加速；GPU 选型留余量 |

---

## 十二、附录

### A. 文件变更清单

```
# === 后端 (kinit-api) ===
kinit-api/apps/vadmin/service/          # 新增
kinit-api/apps/vadmin/lawyer/           # 新增
kinit-api/apps/vadmin/appointment/      # 新增
kinit-api/apps/vadmin/case/             # 新增
kinit-api/apps/vadmin/document/         # 新增
kinit-api/apps/vadmin/chat/             # 新增
kinit-api/apps/vadmin/order/            # 新增
kinit-api/apps/vadmin/banner/           # 新增
kinit-api/utils/ai/                     # 新增
kinit-api/alembic/versions_dev/         # 新增迁移文件
kinit-api/application/urls.py           # 修改：新增路由
kinit-api/application/settings.py       # 修改：新增配置项
kinit-api/requirements.txt              # 修改：新增依赖

# === 管理后台 (kinit-admin) ===
kinit-admin/src/views/Vadmin/Service/   # 新增
kinit-admin/src/views/Vadmin/Lawyer/    # 新增
kinit-admin/src/views/Vadmin/Appointment/ # 新增
kinit-admin/src/views/Vadmin/Case/      # 新增
kinit-admin/src/views/Vadmin/Document/  # 新增
kinit-admin/src/views/Vadmin/Chat/      # 新增
kinit-admin/src/views/Vadmin/Order/     # 新增
kinit-admin/src/views/Vadmin/Banner/    # 新增
kinit-admin/src/api/vadmin/service/     # 新增
kinit-admin/src/api/vadmin/lawyer/      # 新增
kinit-admin/src/api/vadmin/appointment/ # 新增
kinit-admin/src/api/vadmin/case/        # 新增
kinit-admin/src/api/vadmin/document/    # 新增
kinit-admin/src/api/vadmin/chat/        # 新增
kinit-admin/src/api/vadmin/order/       # 新增
kinit-admin/src/api/vadmin/banner/      # 新增

# === 移动端 (kinit-uni) ===
kinit-uni/pages/index.vue               # 修改：重构首页
kinit-uni/pages/work/index.vue          # 修改：改为服务列表
kinit-uni/pages/mine/index.vue          # 修改：扩展个人中心
kinit-uni/pages/service/                # 新增
kinit-uni/pages/case/                   # 新增
kinit-uni/pages/chat/                   # 新增
kinit-uni/pages/doc/                    # 新增
kinit-uni/pages/lawyer/                 # 新增
kinit-uni/pages/appointment/            # 新增
kinit-uni/pages/order/                  # 新增
kinit-uni/pages/record/                 # 新增
kinit-uni/common/request/api/service.js # 新增
kinit-uni/common/request/api/lawyer.js  # 新增
kinit-uni/common/request/api/appointment.js # 新增
kinit-uni/common/request/api/case.js    # 新增
kinit-uni/common/request/api/document.js # 新增
kinit-uni/common/request/api/chat.js    # 新增
kinit-uni/common/request/api/order.js   # 新增
kinit-uni/common/request/api/banner.js  # 新增
kinit-uni/store/modules/                # 修改：扩展 auth 状态
kinit-uni/pages.json                    # 修改：新增页面路由 + 调整 TabBar

# === 定时任务 (kinit-task) ===
kinit-task/tasks/appointment_remind/     # 新增
kinit-task/tasks/order_timeout/          # 新增
kinit-task/tasks/session_clean/          # 新增

# === Docker部署 ===
docker-compose.yml                       # 修改：按需调整配置
docker-compose.prod.yml                  # 新增：生产环境配置
docker_env/kinit-chatlaw/Dockerfile      # 新增：ChatLaw 推理服务镜像（方案B）
docker_env/kinit-chatlaw/start.sh        # 新增：ChatLaw 启动脚本（方案B）

# === 数据迁移 ===
kinit-api/alembic/versions_dev/         # 新增迁移文件（10+ 个迁移脚本）
kinit-api/alembic/versions_pro/         # 新增迁移文件（生产对应版本）
scripts/data_migration/                  # 新增：数据迁移辅助脚本
scripts/data_migration/export_data.py   # 数据导出脚本
scripts/data_migration/import_data.py   # 数据导入脚本
scripts/data_migration/validate.py      # 迁移后数据校验脚本
scripts/data_migration/rollback.py      # 回滚脚本
```
