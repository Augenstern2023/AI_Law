# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## 项目概述

Kinit 是一套开箱即用的中后台快速开发平台，采用前后端分离架构，由 **4 个子项目** 组成，通过 Docker Compose 容器化部署。

```
┌──────────────┐ ┌──────────────┐
│  kinit-admin │ │  kinit-uni   │   前端
│  Vue 3 + TS  │ │  uni-app V2  │
└──────┬───────┘ └──────┬───────┘
       └──────┬─────────┘
              ▼
       ┌──────────────┐
       │  kinit-api   │   FastAPI 后端 :9000
       └──┬────┬────┬─┘
          │    │    │
          ▼    ▼    ▼
       MySQL  Mongo  Redis ──pub/sub──▶ kinit-task (APScheduler)
```

详细架构文档见 [ARCHITECTURE.md](ARCHITECTURE.md)。

## 子项目与常用命令

### kinit-api（Python 后端）

依赖：Python 3.10。配置见 `kinit-api/application/config/development.py`（dev）或 `production.py`（pro）；环境开关在 `kinit-api/application/settings.py` 的 `DEBUG`。

```bash
cd kinit-api
pip3 install -r requirements.txt -i https://mirrors.aliyun.com/pypi/simple/

# 运行（默认 0.0.0.0:9000）
python3 main.py run

# 初始化数据（迁移表 + 写入种子数据）
# ⚠️ 执行前必须确认 application/settings.py 中 DEBUG 与 --env 参数一致，
#    否则会在错误的数据库里建表！
python3 main.py init --env dev   # 开发环境（DEBUG=True）
python3 main.py init              # 生产环境（DEBUG=False）

# 仅生成/应用 alembic 迁移
python3 main.py migrate --env dev

# 生成新 app 脚手架
python3 main.py init-app vadmin/test

# CRUD 代码生成器（基于已定义的 ORM 模型生成 schemas/params/dal/views）
# 编辑 scripts/crud_generate/main.py 末尾，调用 CrudGenerate(model, "中文名", "en_name").main()
python3 scripts/crud_generate/main.py
```

### kinit-admin（PC 管理后台）

依赖：Node 18.x，pnpm 8.1+。`package.json` 中定义了 `engines`。

```bash
cd kinit-admin
pnpm install
pnpm run dev          # 开发模式
pnpm run build:pro    # 生产打包（输出到 dist/，被 docker-compose 挂载到 nginx）
pnpm run ts:check     # vue-tsc 类型检查
pnpm run lint:eslint  # eslint --fix
pnpm run lint:format  # prettier
pnpm run lint:style   # stylelint
pnpm run p            # plop 生成器（按模板创建页面/组件）
```

API 请求基地址在 `vite.config.ts` 的 proxy 配置（默认 `http://127.0.0.1:9000`）。

### kinit-uni（移动端 / 微信小程序）

依赖安装说明见 [kinit-uni/README.md](kinit-uni/README.md)。使用 HBuilderX 或 CLI 构建（小程序/H5/App）。后端地址在 `kinit-uni/config.js`。

### kinit-task（定时任务服务）

```bash
cd kinit-task
pip3 install -r requirements.txt -i https://mirrors.aliyun.com/pypi/simple/
python3 main.py
```

订阅 Redis 频道 `kinit_queue`（频道名定义在 `kinit-task/application/settings.py` 的 `SUBSCRIBE`），由 `kinit-api` 的定时任务管理接口驱动；执行记录写入 MongoDB。

### Docker Compose 全栈

```bash
docker-compose up -d                # 启动所有容器
docker-compose exec kinit-api python3 main.py init   # 初始化数据
docker-compose restart
docker-compose down
docker-compose ps -a
```

容器子网 `177.8.0.0/16`：api=2, admin=3, task=4, redis=5, mongo=6, mysql=7。

## 后端关键架构

### 入口与 CLI（[kinit-api/main.py](kinit-api/main.py)）

`create_app()` 工厂函数构建 FastAPI 实例；`shell_app` 是 Typer CLI，提供 `run` / `init` / `migrate` / `init-app` 四个子命令。中间件通过 `import_modules(settings.MIDDLEWARES, "中间件", app=app)` 自动装载。

### 路由注册（[kinit-api/application/urls.py](kinit-api/application/urls.py)）

`urlpatterns` 是字典列表，每项包含 `ApiRouter`（APIRouter 实例）、`prefix`、`tags`。新增业务模块时在 `apps/<module>/views.py` 定义 `app = APIRouter()`，再追加一项 dict 即可。

### 统一 CRUD 基类（[kinit-api/core/crud.py](kinit-api/core/crud.py)）

所有数据访问层继承 `DalBase`（泛型 `DalBase[ModelType, SchemaType]`），核心方法：
- `get_data` / `get_datas` — 单条/列表查询，支持 `v_where`（SQLAlchemy 表达式）、`v_options`（joinedload）、`v_join`（字符串联表）、`v_return_objs`、`v_return_count`
- `create_data` / `create_datas` / `put_data` / `delete_datas`

查询过滤使用 Python 字典约定语法（在 `__dict_filter` 中实现）：

| 语法 | 含义 |
|------|------|
| `field=("like", "x")` | 模糊 |
| `field=("in", [1,2])` | IN |
| `field=("between", [a,b])` | 区间 |
| `field=("date", "2024-01-01")` | 按日 |
| `field=("month", "2024-01")` | 按月 |
| `field=("!=", v)` / `(">", v)` / `("<=", v)` | 比较 |
| `field=("None",)` / `("not None",)` | 空判断 |

### JWT 双 Token 认证（[kinit-api/core/dependencies.py](kinit-api/core/dependencies.py)）

- `access_token`（1 天）+ `refresh_token`（2 天），HS256
- 三个权限依赖：`OpenAuth`（可选）、`AllUserAuth`（需登录）、`FullAdminAuth`（需后台员工+接口权限）
- `JWTRefreshMiddleware` 在 access_token 剩余 < 30 分钟时，响应头注入 `if-refresh` 标志，前端拦截后无感刷新

### 中间件（[kinit-api/core/middleware.py](kinit-api/core/middleware.py)）

| 中间件 | 作用 |
|--------|------|
| RequestLogMiddleware | 记录所有请求方法和耗时 |
| OperationRecordMiddleware | POST/PUT/DELETE 操作写入 MongoDB |
| DemoMiddleware | DEMO 模式下阻止写操作 |
| JWTRefreshMiddleware | Token 即将过期时响应头标记 |

### 业务模块结构（[kinit-api/apps/](kinit-api/apps/vadmin/)）

每个 app 内部统一结构：`models/`、`schemas/`（Pydantic 序列化）、`params/`（查询参数依赖项）、`crud.py`（Dal 子类）、`views.py`（APIRouter）、`utils/`。

- `vadmin/auth/` — 用户、角色、菜单、部门
- `vadmin/system/` — 字典、设置、文件、任务配置
- `vadmin/record/` — 登录/操作记录
- `vadmin/help/` — 帮助中心
- `vadmin/resource/` — 图片资源
- `vadmin/analysis/` / `vadmin/workplace/` — 仪表盘

### 统一响应（[kinit-api/utils/response.py](kinit-api/utils/response.py)）

```json
{ "code": 200, "message": "success", "data": {} }
```

异常通过 `core/exception.py` 的 `register_exception(app)` 统一拦截。

### 数据库与迁移

- ORM 基类：[kinit-api/db/db_base.py](kinit-api/db/db_base.py) 提供 `id`、时间戳、软删除字段
- Alembic 多环境配置：`alembic.ini` 中 `[dev]` / `[pro]` 段；迁移文件分别在 `alembic/versions_dev/` 和 `alembic/versions_pro/`
- 新增模型后需要在 `alembic/env.py` 中 `import *`

## 前端关键架构（kinit-admin）

### 启动流程（[kinit-admin/src/main.ts](kinit-admin/src/main.ts)）

7 步初始化：import 全局 CSS → UnoCSS → i18n → Pinia（含持久化）→ router → 路由守卫（`permission.ts`）→ mount。

### 服务端动态路由（[kinit-admin/src/utils/routerHelper.ts](kinit-admin/src/utils/routerHelper.ts) + [kinit-admin/src/permission.ts](kinit-admin/src/permission.ts)）

后端 `/auth/getMenuList` 返回带 `component` 字符串路径的菜单树；前端通过 `generateRoutesByServer()` 动态 `import()` 组件并 `router.addRoute()`。新增页面**不需要**手动改前端路由——在后端菜单管理配置即可。

### CRUD Schema 模式（[kinit-admin/src/hooks/web/useCrudSchemas.ts](kinit-admin/src/hooks/web/useCrudSchemas.ts)）

单一 schema 对象同时驱动搜索栏、表格列、新增/编辑表单、详情描述，大幅减少样板代码。

### 布局（[kinit-admin/src/layout/](kinit-admin/src/layout/)）

`Layout.vue` + `useRenderLayout.tsx` 支持 4 种运行时布局：`classic` / `topLeft` / `top` / `cutMenu`，运行时无缝切换。

### Axios 拦截（[kinit-admin/src/config/axios/service.ts](kinit-admin/src/config/axios/service.ts)）

请求拦截器自动附加 `Authorization`；响应拦截器处理 401（静默刷新 token + 请求队列等待）、业务码非 200 弹窗。

## 移动端（kinit-uni）

基于 RuoYi-App 改造的 uni-app（Vue 2）项目，使用 uView UI 2.0。Vuex 状态通过 `uni.setStorageSync()` 持久化到本地；权限组件 `$auth` 提供 `hasPermi` / `hasRole` 按钮级控制。

## 定时任务（kinit-task）

消息驱动架构：
1. `kinit-api` 管理后台通过 Redis Pub/Sub 向 `kinit_queue` 频道发布 JSON 消息
2. `kinit-task` 订阅消息，根据 `operation` 字段（`add_job` / `remove_job` / `pause_job` / `resume_job`）调用 APScheduler
3. 任务类通过 `importlib` 动态加载（`job_class: "tasks.test.main.Test"`）
4. 执行结果由 `core/listener.py` 写入 MongoDB 的 `scheduler_task_record` 集合

支持 4 种触发策略：`cron` / `interval` / `date` / `once`。

## 环境要求

- Python 3.10.x（其他版本未测试）
- Node.js ≥18 <19，pnpm ≥8.1.0
- MySQL ≥8.0
- MongoDB ≥7.0.12 <8
- Redis 推荐最新稳定版

## 默认账号与端口

- 演示地址：http://localhost（docker 部署） / http://localhost:5000（前端本地）
- API 文档：http://localhost:9000/docs
- 管理员：`15020221010` / `kinit2022`（首次登录需修改密码）
- 测试账号：`15020240125` / `test`
- 初始密码默认为手机号后六位
