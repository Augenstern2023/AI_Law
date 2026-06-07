# Kinit 项目架构文档

## 项目概述

Kinit 是一套开箱即用的中后台快速开发平台解决方案，采用前后端分离架构。整个项目由 **4 个子项目** 组成，通过 Docker Compose 进行容器化部署。

---

## 整体架构图

```
┌─────────────────────────────────────────────────────────────────────┐
│                         用户/客户端                                   │
│     PC浏览器 (管理后台)          微信小程序/H5 (移动端)                │
└──────────────┬──────────────────────┬───────────────────────────────┘
               │                      │
               ▼                      ▼
┌──────────────────────┐  ┌──────────────────────┐
│   kinit-admin (80)   │  │    kinit-uni         │
│   Nginx 静态托管      │  │    uni-app 前端       │
│   Vue 3 + TS +       │  │    Vue 2 + uView     │
│   Element Plus       │  │    (小程序/H5/App)   │
└──────────┬───────────┘  └──────────┬───────────┘
           │                         │
           │       HTTP/REST API     │
           └──────────┬──────────────┘
                      │
                      ▼
           ┌──────────────────────┐
           │   kinit-api (9000)   │
           │   FastAPI + Python   │
           │   异步框架，JWT认证    │
           └──┬────┬────┬─────────┘
              │    │    │
     ┌────────▼    │    └─────────┐
     │             ▼              ▼
     │    ┌─────────────┐  ┌──────────────┐
     │    │  kinit-task │  │   Redis      │
     │    │  APScheduler│  │   Pub/Sub    │
     │    │  定时任务执行 │  │   kinit_queue│
     │    └──────┬──────┘  └──────────────┘
     │           │
     ▼           ▼
┌──────────────────────────────────────────┐
│              数据存储层                     │
│  MySQL (177.8.0.7:3306)  主业务数据         │
│  MongoDB (177.8.0.6:27017) 审计/操作日志     │
│  Redis (177.8.0.5:6379) 缓存/消息队列       │
└──────────────────────────────────────────┘
```

---

## 一、kinit-api（后端 API 服务）

### 基本信息

| 项目 | 详情 |
|------|------|
| **路径** | `kinit-api/` |
| **框架** | FastAPI 0.110.0 (Python) |
| **端口** | 9000 |
| **容器IP** | 177.8.0.2 |
| **入口** | `main.py` → `create_app()` 工厂函数 |

### 技术栈

| 类别 | 技术 |
|------|------|
| Web框架 | FastAPI (异步) + Uvicorn |
| ORM | SQLAlchemy 2.0 (异步) + asyncmy (MySQL驱动) |
| 认证 | JWT (HS256) + OAuth2 Password Bearer + bcrypt |
| 序列化 | Pydantic 2.x + ORJSON |
| 缓存 | aioredis |
| 审计日志 | Motor (异步MongoDB驱动) |
| 日志 | Loguru (按日轮转，保留3天) |
| 数据库迁移 | Alembic |
| 命令行工具 | Typer CLI |
| API文档 | 自定义 Swagger UI / ReDoc |

### 目录结构

```
kinit-api/
├── main.py                    # 应用入口，Typer CLI命令 (run/init/migrate/init-app)
├── requirements.txt           # Python依赖
├── alembic.ini                # 数据库迁移配置
│
├── application/
│   ├── settings.py            # 全局配置 (JWT密钥、CORS、中间件)
│   ├── urls.py                # 路由注册 (8个APIRouter)
│   └── config/
│       ├── development.py     # 开发环境数据库连接
│       └── production.py      # 生产环境数据库连接
│
├── core/
│   ├── database.py            # SQLAlchemy异步引擎、会话、Redis/Mongo连接
│   ├── crud.py                # 通用DalBase类 (所有CRUD的父类)
│   ├── dependencies.py        # FastAPI依赖项 (分页、查询参数)
│   ├── event.py               # 应用生命周期 (启动/关闭事件)
│   ├── exception.py           # 全局异常处理
│   ├── middleware.py           # 4个中间件
│   ├── logger.py              # Loguru日志配置
│   └── validator.py           # 字段验证器
│
├── db/
│   └── db_base.py             # ORM基模型 (id, 时间戳, 软删除)
│
├── apps/vadmin/               # 业务模块
│   ├── auth/                  # 认证授权 (用户/角色/菜单/部门 CRUD)
│   ├── system/                # 系统管理 (字典/设置/文件/任务)
│   ├── record/                # 审计日志 (登录记录/操作记录)
│   ├── help/                  # 帮助中心 (问题反馈)
│   ├── resource/              # 资源管理 (图片)
│   ├── analysis/              # 数据分析
│   └── workplace/             # 工作台
│
├── utils/                     # 工具集
│   ├── response.py            # 统一响应格式 (SuccessResponse/ErrorResponse)
│   ├── sms/                   # 阿里云短信
│   ├── wx/                    # 微信OAuth
│   ├── excel/                 # Excel导入导出
│   ├── file/                  # 阿里云OSS文件存储
│   ├── send_email.py          # 邮件发送
│   └── aes_crypto.py          # AES加解密
│
└── scripts/                   # CLI脚本
    ├── initialize/            # 数据初始化
    ├── create_app/            # 应用脚手架
    └── crud_generate/         # CRUD代码生成器
```

### API 路由模块

| 路由前缀 | 标签 | 说明 |
|----------|------|------|
| `/auth` | 系统认证 | 登录/注册/Token刷新 |
| `/vadmin/auth` | 权限管理 | 用户/角色/菜单/部门 CRUD |
| `/vadmin/system` | 系统管理 | 字典/设置/文件上传/定时任务配置 |
| `/vadmin/record` | 记录管理 | 登录记录/操作记录 |
| `/vadmin/workplace` | 工作台管理 | 工作台数据 |
| `/vadmin/analysis` | 数据分析 | 仪表盘分析数据 |
| `/vadmin/help` | 帮助中心 | 问题反馈/分类 |
| `/vadmin/resource` | 资源管理 | 图片资源管理 |

### 核心架构特性

#### 1. 统一CRUD基类 (`core/crud.py`)
所有数据访问层继承自 `DalBase`，提供通用方法：
- `get_data()` / `get_datas()` — 单条/列表查询（支持分页、过滤、排序、联表、预加载）
- `create_data()` / `create_datas()` — 单条/批量创建
- `put_data()` — 按ID更新
- `delete_datas()` — 硬删除或软删除
- 高级过滤语法：`("like", "value")`、`("in", [1,2,3])`、`("between", [a,b])`、`("date", "2024-01-01")`、`(">=", value)`

#### 2. JWT双Token认证机制
- `access_token`（1天过期） + `refresh_token`（2天过期）
- 三种权限级别：`OpenAuth`（可选认证）、`AllUserAuth`（需登录）、`FullAdminAuth`（需员工+权限）
- 自动Token刷新：剩余时间不足30分钟时，响应头注入 `if-refresh` 标志
- 密码使用bcrypt哈希存储

#### 3. 中间件体系
| 中间件 | 说明 |
|--------|------|
| 请求日志中间件 | 记录所有请求方法和处理时间 |
| 操作记录中间件 | 将POST/PUT/DELETE操作记录到MongoDB |
| 演示环境中间件 | Demo模式下阻止数据修改操作 |
| JWT刷新中间件 | 在响应头设置token刷新标志 |

#### 4. 统一响应格式
```json
{
  "code": 200,
  "message": "success",
  "data": { }
}
```

---

## 二、kinit-admin（PC管理后台）

### 基本信息

| 项目 | 详情 |
|------|------|
| **路径** | `kinit-admin/` |
| **框架** | Vue 3.4 + TypeScript + Vite 5 |
| **UI库** | Element Plus 2.5 |
| **端口** | 80 (Nginx静态托管) |
| **容器IP** | 177.8.0.3 |

### 技术栈

| 类别 | 技术 |
|------|------|
| 框架 | Vue 3.4 (Composition API + `<script setup>`) |
| 构建工具 | Vite 5 |
| 语言 | TypeScript |
| UI组件库 | Element Plus |
| 状态管理 | Pinia + pinia-plugin-persistedstate |
| 路由 | Vue Router 4 (History模式) |
| HTTP客户端 | Axios |
| 国际化 | vue-i18n (中/英) |
| CSS方案 | UnoCSS + Less |
| 图表 | ECharts 5 |
| 图标 | @iconify/vue |
| 富文本 | @wangeditor/editor |

### 目录结构

```
kinit-admin/src/
├── main.ts                   # 入口文件 (7步启动流程)
├── App.vue                   # 根组件
├── permission.ts             # 路由导航守卫
│
├── api/                      # API接口层
│   ├── login/                # 登录、菜单、短信验证码API
│   ├── dashboard/            # 仪表盘API
│   └── vadmin/               # 业务API (auth/system/record/help/resource)
│
├── components/               # 全局组件 (~30个)
│   ├── Table/                # 通用表格组件
│   ├── Form/                 # 动态表单构建器
│   ├── Editor/               # 富文本编辑器
│   ├── Menu/                 # 侧边栏菜单
│   ├── Permission/           # 按钮级权限控制组件
│   └── ...                   # 其他通用组件
│
├── config/axios/             # Axios配置
│   ├── service.ts            # Axios实例 + 拦截器 (Token附加、刷新、401处理)
│   └── index.ts              # 导出 get/post/put/delete 方法
│
├── hooks/web/                # 组合式函数
│   ├── useCrudSchemas.ts     # 通用CRUD Schema (搜索/表格/表单/详情)
│   ├── useTable.ts           # 表格逻辑
│   ├── useForm.ts            # 表单逻辑
│   └── ...                   # 其他hooks
│
├── layout/                   # 布局系统
│   ├── Layout.vue            # 主布局 (4种布局模式)
│   └── components/
│       ├── AppView.vue       # router-view + keep-alive
│       └── useRenderLayout.tsx # 4种布局TSX渲染
│
├── router/index.ts           # 路由定义 (静态路由 + 动态路由)
├── store/modules/            # Pinia状态管理
│   ├── app.ts                # 应用配置 (布局/主题/侧边栏)
│   ├── auth.ts               # 认证状态 (Token/用户/角色/权限)
│   ├── permission.ts         # 动态路由权限
│   ├── tagsView.ts           # 多标签页
│   ├── dict.ts               # 数据字典缓存
│   └── locale.ts             # 国际化
│
├── utils/
│   ├── routerHelper.ts       # 服务端动态路由生成
│   └── ...                   # 其他工具函数
│
└── views/                    # 页面
    ├── Login/                # 登录页
    ├── Dashboard/            # 仪表盘 (分析/工作台/地图)
    ├── Error/                # 错误页 (403/404/500)
    ├── Home/                 # 个人主页
    └── Vadmin/               # 核心管理功能
        ├── Auth/             # 用户/角色/菜单/部门管理
        ├── System/           # 字典/设置/任务/审计日志
        ├── Help/             # 问题反馈管理
        └── Resource/         # 图片资源管理
```

### 核心架构特性

#### 1. 服务端驱动动态路由
侧边栏菜单和路由结构完全由后端API（`/auth/getMenuList`）控制。前端通过 `generateRoutesByServer()` 将后端返回的组件路径字符串动态映射为实际Vue组件，使用 `router.addRoute()` 注册。

#### 2. 统一CRUD Schema模式
`useCrudSchemas` 组合式函数通过单一Schema定义同时驱动：
- 搜索表单
- 表格列
- 新增/编辑表单
- 详情描述

大幅减少CRUD页面的样板代码。

#### 3. 4种布局模式
支持运行时无缝切换：
- **classic** — 左侧侧边栏
- **topLeft** — 顶部栏 + 左侧侧边栏
- **top** — 顶部栏 + 内联菜单
- **cutMenu** — 顶部栏 + 标签式菜单

#### 4. 自动Token刷新
Axios拦截器在遇到401响应时透明地刷新Token，刷新期间请求进入等待队列。

---

## 三、kinit-uni（移动端/小程序）

### 基本信息

| 项目 | 详情 |
|------|------|
| **路径** | `kinit-uni/` |
| **框架** | uni-app (Vue 2) |
| **UI库** | uView UI 2.0 + ColorUI + uni-ui |
| **平台** | 微信小程序 / H5 / App |
| **后端地址** | `http://127.0.0.1:9000` |

### 技术栈

| 类别 | 技术 |
|------|------|
| 框架 | uni-app (Vue 2) |
| UI组件库 | uView UI 2.0 (主要) + uni-ui (官方) |
| 路由 | uni-simple-router (基于pages.json) |
| HTTP客户端 | luch-request (axios风格) |
| 状态管理 | Vuex + Storage持久化 |
| CSS预处理 | SCSS |
| 基础模板 | RuoYi-App (若依移动端框架) |

### 目录结构

```
kinit-uni/
├── App.vue                   # 根组件 (应用初始化)
├── main.js                   # 入口 (注册插件、挂载应用)
├── pages.json                # 路由和TabBar配置
├── manifest.json             # uni-app构建配置
├── config.js                 # 全局配置
├── permission.js             # 路由守卫
│
├── pages/                    # 页面
│   ├── index.vue             # 首页 Tab
│   ├── login/login.vue       # 登录页 (密码+微信)
│   ├── work/index.vue        # 工作台 Tab
│   ├── mine/                 # 我的 Tab
│   │   ├── index.vue         # 个人中心
│   │   ├── avatar/index.vue  # 头像裁剪上传
│   │   ├── info/index.vue    # 个人信息
│   │   ├── info/edit.vue     # 编辑资料
│   │   ├── pwd/index.vue     # 修改密码
│   │   ├── setting/index.vue # 设置
│   │   └── help/             # 常见问题
│   └── common/               # 公共页面
│       ├── webview/index.vue # WebView
│       └── textview/index.vue # 文本查看器
│
├── common/
│   ├── request/              # HTTP请求封装
│   │   ├── request.js        # luch-request实例 + 拦截器
│   │   └── api/              # API接口
│   ├── mixins/               # 混入 (微信登录/分享)
│   └── utils/                # 工具函数
│
├── store/modules/            # Vuex状态管理
│   ├── app.js                # 应用配置
│   ├── auth.js               # 用户认证
│   └── dict.js               # 字典数据
│
├── plugins/                  # Vue插件
│   ├── tab.js                # 导航封装 ($tab)
│   ├── auth.js               # 权限检查 ($auth)
│   └── modal.js              # 弹窗封装 ($modal)
│
├── static/                   # 静态资源
│   ├── images/               # 图片
│   ├── scss/                 # 样式
│   └── font/                 # 图标字体
│
└── uni_modules/              # uni-ui组件库 (30+组件)
```

### 核心架构特性

#### 1. 三端统一
通过uni-app框架，一套代码同时支持微信小程序、H5和App。

#### 2. 双Token认证
与后端保持一致的双Token机制，401时自动静默刷新Token。

#### 3. 按钮级权限控制
通过 `$auth.hasPermi()` / `$auth.hasRole()` 等方法实现按钮级别的权限控制。

#### 4. Storage持久化
Vuex状态通过 `uni.setStorageSync()` 同步到本地存储，所有持久化数据集中在 `storage_data` 键下管理。

---

## 四、kinit-task（定时任务服务）

### 基本信息

| 项目 | 详情 |
|------|------|
| **路径** | `kinit-task/` |
| **框架** | APScheduler 3.10 (Python) |
| **容器IP** | 177.8.0.4 |

### 技术栈

| 类别 | 技术 |
|------|------|
| 调度引擎 | APScheduler (BackgroundScheduler + MongoDBJobStore) |
| 消息队列 | Redis Pub/Sub (频道: `kinit_queue`) |
| 持久化 | MongoDB (任务定义/执行记录) |
| 日志 | Loguru |
| 任务发现 | importlib动态导入 |

### 目录结构

```
kinit-task/
├── main.py                   # 入口 (ScheduledTask类)
├── requirements.txt          # Python依赖
│
├── application/
│   ├── settings.py           # 全局配置
│   └── config/
│       ├── development.py    # 开发环境配置
│       └── production.py     # 生产环境配置
│
├── core/
│   ├── scheduler.py          # APScheduler封装
│   ├── listener.py           # 任务执行监听器 (结果写入MongoDB)
│   ├── logger.py             # 日志配置
│   ├── mongo/                # MongoDB连接管理
│   └── redis/                # Redis连接管理(Pub/Sub)
│
└── tasks/                    # 任务定义目录
    └── test/main.py          # 示例任务
```

### 核心架构特性

#### 1. 消息驱动的任务管理
外部系统（kinit-api的管理后台）通过Redis Pub/Sub向 `kinit_queue` 频道发送JSON消息来控制任务：

```json
{
  "operation": "add_job",
  "task": {
    "exec_strategy": "cron",
    "job_class": "test.main.Test(\"Alice\", 20)",
    "expression": "0 30 9 * * 1-5"
  }
}
```

#### 2. 动态任务加载
通过 `importlib.import_module` 动态解析类路径字符串（如 `test.main.Test`）并实例化，无需重启服务即可添加新任务。

#### 3. 支持4种调度策略
| 策略 | 说明 | 表达式示例 |
|------|------|-----------|
| `cron` | Cron表达式 | `0 30 9 * * 1-5` (工作日9:30) |
| `interval` | 固定间隔 | `10 * * * *` (每10秒) |
| `date` | 指定时间 | `2023-06-30 12:00:00` |
| `once` | 立即执行一次 | 无需表达式 |

#### 4. 任务持久化与审计
- 任务定义持久化到MongoDB的 `scheduler_task_jobs` 集合
- 每次执行后，`listener.py` 将执行记录（job_id、耗时、返回值、异常）写入 `scheduler_task_record` 集合

#### 5. 数据流
```
kinit-api 管理后台
    │
    │ (发布消息)
    ▼
Redis Pub/Sub (kinit_queue)
    │
    │ (订阅消息)
    ▼
kinit-task
    ├── 从MongoDB读取任务定义 (vadmin_system_task)
    ├── APScheduler调度执行
    ├── 执行 tasks/* 中的任务类
    └── 写入执行记录到MongoDB (scheduler_task_record)
```

---

## 五、基础设施 (Docker Compose)

### 服务编排

| 服务 | 容器名 | IP地址 | 端口 | 镜像 |
|------|--------|--------|------|------|
| kinit-api | kinit-api | 177.8.0.2 | 9000 | 自定义Dockerfile |
| kinit-admin | kinit-admin | 177.8.0.3 | 80 | nginx:latest |
| kinit-task | kinit-task | 177.8.0.4 | - | 自定义Dockerfile |
| kinit-redis | kinit-redis | 177.8.0.5 | 6379 | redis:latest |
| kinit-mongo | kinit-mongo | 177.8.0.6 | 27017 | mongo:latest |
| kinit-mysql | kinit-mysql | 177.8.0.7 | 3306 | mysql:latest |

### 网络
- 驱动: bridge
- 子网: `177.8.0.0/16`
- 网关: `177.8.0.1`

### 数据存储
| 服务 | 持久化方式 |
|------|-----------|
| MySQL | `docker_env/mysql/data` |
| MongoDB | `docker_env/mongo/data` + `docker_env/mongo/log` |
| Redis | `docker_env/redis/conf/redis.conf` |

---

## 六、数据流总结

```
┌─────────────────────────────────────────────────────────────┐
│  1. 用户通过浏览器访问 kinit-admin (Vue 3 PC端)              │
│     或通过微信小程序访问 kinit-uni (uni-app 移动端)          │
└────────────────────────┬────────────────────────────────────┘
                         │
                         ▼
┌─────────────────────────────────────────────────────────────┐
│  2. 前端发送HTTP请求到 kinit-api (FastAPI :9000)             │
│     - Axios/luch-request 拦截器自动附加 Authorization 头     │
│     - API返回统一格式: { code, message, data }               │
└────────────────────────┬────────────────────────────────────┘
                         │
                         ▼
┌─────────────────────────────────────────────────────────────┐
│  3. kinit-api 处理请求                                       │
│     - JWT Token验证 (access_token / refresh_token)          │
│     - 中间件链处理 (日志/审计/演示环境/JWT刷新)               │
│     - DalBase → SQLAlchemy 异步操作                          │
└──────┬──────────────┬──────────────────┬────────────────────┘
       │              │                  │
       ▼              ▼                  ▼
┌───────────┐  ┌────────────┐  ┌────────────────┐
│  MySQL    │  │  MongoDB   │  │    Redis       │
│  主业务数据│  │  审计日志   │  │  缓存/消息队列  │
│  - 用户    │  │  - 登录记录 │  │  - 数据缓存     │
│  - 角色    │  │  - 操作记录 │  │  - kinit_queue │
│  - 菜单    │  │  - 任务记录 │  │  - Pub/Sub    │
│  - 部门    │  │            │  │                │
│  - 字典    │  │            │  │                │
│  - 设置    │  │            │  │                │
└───────────┘  └────────────┘  └────────┬───────┘
                                        │
                                        ▼
                              ┌──────────────────┐
                              │   kinit-task     │
                              │   订阅消息队列    │
                              │   动态执行定时任务 │
                              │   结果写入MongoDB │
                              └──────────────────┘
```

---

## 七、技术选型总览

| 层级 | 技术 | 版本 |
|------|------|------|
| **后端框架** | FastAPI (Python异步) | 0.110.0 |
| **PC前端框架** | Vue 3 + TypeScript + Vite | 3.4 / 5.1 |
| **移动端框架** | uni-app (Vue 2) | - |
| **PC UI库** | Element Plus | 2.5 |
| **移动端UI库** | uView UI 2.0 | 2.0 |
| **ORM** | SQLAlchemy (异步) | 2.0 |
| **认证** | JWT (HS256) + OAuth2 | - |
| **定时任务** | APScheduler + Redis Pub/Sub | 3.10 |
| **关系数据库** | MySQL | latest |
| **文档数据库** | MongoDB | latest |
| **缓存/消息** | Redis | latest |
| **容器化** | Docker Compose | v3 |
| **Web服务器** | Nginx (代理+静态托管) | latest |
