# ChatLaw 法律大模型架构分析

## 一、项目概况

ChatLaw 是由**北京大学深圳信息工程学院袁粒课题组**开发的开源中文法律大模型，旨在为公众提供普惠的法律咨询服务。

| 项目信息 | 详情 |
|----------|------|
| **GitHub** | https://github.com/PKU-YuanGroup/ChatLaw |
| **官网** | https://www.chatlaw.cloud/ |
| **论文** | "Chatlaw: A Multi-Agent Collaborative Legal Assistant with Knowledge Graph Enhanced Mixture-of-Experts Large Language Model" (arXiv: 2306.16092) |
| **许可证** | 学术开源（LLaMA 协议，商用需关注更新） |
| **开发团队** | 北京大学深圳信息工程学院 |

---

## 二、版本演进

### 2.1 版本矩阵

| 版本 | 基座模型 | 参数量 | 发布时间 | 定位 |
|------|----------|--------|----------|------|
| **ChatLaw-13B** | Ziya-LLaMA-13B-v1 | 13B | 2023 | 学术 Demo，中文能力强 |
| **ChatLaw-33B** | Anima-33B | 33B | 2023 | 逻辑推理提升，偶发英文回复 |
| **ChatLaw2-MoE** | InternLM + MoE | 4×7B | 2024 | **最新版**，多智能体协作 |
| **ChatLaw-Text2Vec** | BERT | - | 2023 | 93万判决案例训练的相似度匹配 |
| **ChatLaw (OpenI版)** | Qwen3 | - | 2024+ | C/S 架构，MindSpore + PyTorch 双框架 |

### 2.2 v1 → v2 架构演进

```
v1:  单一大模型 + 辅助检索模块
     KeywordLLM + LawLLM(BERT) + ChatLawLLM(Ziya-LLaMA)

v2:  MoE混合专家 + 知识图谱 + 多Agent协作 + SOP工作流
     4×7B Expert + KG + Multi-Agent + 律师事务所SOP
```

---

## 三、v1 技术架构（2023 版）

### 3.1 三模型协作架构

```
用户提问
     │
     ▼
┌──────────────┐    ┌──────────────┐
│  KeywordLLM  │    │   LawLLM     │
│  (关键词提取) │    │ (BERT相似度)  │
│              │    │              │
│ 口语化诉求    │    │ 93,000条判决  │
│ → 法律关键词  │    │ 案例训练      │
└──────┬───────┘    └──────┬───────┘
       │                   │
       └─────────┬─────────┘
                 ▼
    ┌─────────────────────────┐
    │  向量数据库 + 关键词检索  │
    │  Faiss + 余弦相似度      │
    │  → Top-K 最相关法条      │
    └────────────┬────────────┘
                 ▼
    ┌─────────────────────────┐
    │      ChatLawLLM         │
    │  (Ziya-LLaMA-13B 或     │
    │   Anima-33B)            │
    │                         │
    │  法条总结 + 推理分析      │
    │  → 最终法律建议          │
    └─────────────────────────┘
```

### 3.2 四大推理模块

| 模块 | 功能 | 说明 |
|------|------|------|
| **Consult**（咨询） | 理解用户咨询意图，解析案件要素 | 入口层 |
| **Reference**（参考） | 向量数据库检索 + 关键词匹配，注入领域知识 | **核心创新：减少幻觉** |
| **Self-Suggest**（自建议） | 自注意力纠正参考数据中的错误，过滤无关法条 | 质量控制 |
| **Response**（回复） | 融合分析结果，生成最终法律建议 | 输出层 |

### 3.3 v1 训练细节

| 维度 | 详情 |
|------|------|
| **微调方法** | LoRA（Low-Rank Adaptation） |
| **硬件** | 多张 A100 80GB GPU |
| **加速框架** | DeepSpeed ZeRO-3 |
| **训练数据** | ~400 万条法律数据样本 |

---

## 四、v2 技术架构（2024 版，最新）

### 4.1 四大核心创新

```
┌─────────────────────────────────────────────────────────┐
│                     ChatLaw v2                           │
│                                                          │
│  ┌───────────────────────────────────────────────────┐  │
│  │  ① MoE 混合专家（4×7B）                            │  │
│  │                                                     │  │
│  │  ┌────────┐ ┌────────┐ ┌────────┐ ┌────────┐      │  │
│  │  │Expert 1│ │Expert 2│ │Expert 3│ │Expert 4│      │  │
│  │  │  合同  │ │  刑事  │ │  交通  │ │  通用  │      │  │
│  │  │  7B    │ │  7B    │ │  7B    │ │  7B    │      │  │
│  │  └───┬────┘ └───┬────┘ └───┬────┘ └───┬────┘      │  │
│  │      └──────────┴──────────┴──────────┘            │  │
│  │                     │                               │  │
│  │              路由器自动分发                          │  │
│  └──────────────────────┬──────────────────────────────┘  │
│                         │                                 │
│  ┌──────────────────────▼──────────────────────────────┐  │
│  │  ② 知识图谱 (Knowledge Graph)                        │  │
│  │  法律条文 → 关系网络（上位法/下位法/引用/补充）       │  │
│  │  → 沿图谱边推导适用法条，增强推理                      │  │
│  └──────────────────────┬──────────────────────────────┘  │
│                         │                                 │
│  ┌──────────────────────▼──────────────────────────────┐  │
│  │  ③ 多智能体系统 (Multi-Agent)                        │  │
│  │                                                     │  │
│  │  ┌────────┐  ┌────────┐  ┌────────┐  ┌────────┐   │  │
│  │  │ 信息   │─→│ 法律   │─→│ 综合   │─→│ 报告   │   │  │
│  │  │ 收集   │  │ 研究   │  │ 建议   │  │ 生成   │   │  │
│  │  │ Agent  │  │ Agent  │  │ Agent  │  │ Agent  │   │  │
│  │  └────────┘  └────────┘  └────────┘  └────────┘   │  │
│  │                                                     │  │
│  │  模拟律师事务所：助理→研究员→律师→编辑              │  │
│  └──────────────────────┬──────────────────────────────┘  │
│                         │                                 │
│  ┌──────────────────────▼──────────────────────────────┐  │
│  │  ④ SOP 标准化操作流程                                │  │
│  │  借鉴律所真实工作流程 → 标准化信息收集 → 规范分析     │  │
│  │  → 大幅减少错误和幻觉                                 │  │
│  └─────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────┘
```

### 4.2 MoE 路由器示例

```
用户问题：「我开车追尾了前车，对方急刹车，责任怎么划分？」

                    │
                    ▼
          ┌─────────────────┐
          │   MoE 路由器     │
          │   语义分析 → 交通  │
          └────────┬────────┘
                   │
         ┌─────────┼─────────┐
         ▼         ▼         ▼
      Expert3   Expert4    ...
       交通      通用
      权重0.6   权重0.3
         │         │
         └────┬────┘
              ▼
         加权融合输出
```

### 4.3 知识图谱推理示例

```
         ┌─────────────────┐
         │ 道路交通安全法    │  ← 上位法
         │ 第43条           │
         └────────┬────────┘
                  │ 引用
                  ▼
     ┌─────────────────────────┐
     │ 道路交通安全法实施条例    │  ← 下位法
     └────────────┬────────────┘
                  │
     ┌────────────┼────────────┐
     ▼            ▼            ▼
┌─────────┐ ┌─────────┐ ┌─────────┐
│最高法    │ │各地赔偿  │ │保险法   │
│司法解释  │ │标准      │ │相关条款 │
└─────────┘ └─────────┘ └─────────┘
```

### 4.4 多 Agent SOP 流程（以交通事故咨询为例）

```
用户：「我在路边被车撞了，腿骨折，对方全责，能赔多少钱？」

  ┌────────────────────────────────────────────┐
  │  ① 信息收集 Agent                          │
  │     ├─ 事故地点？时间？                      │
  │     ├─ 责任认定书是否已出？                  │
  │     ├─ 医疗费明细？                         │
  │     ├─ 是否有误工？收入水平？                │
  │     └─ 是否构成伤残？                       │
  └──────────────────┬─────────────────────────┘
                     │ 结构化案件信息
                     ▼
  ┌────────────────────────────────────────────┐
  │  ② 法律研究 Agent                          │
  │     ├─ RAG 检索相关法条                     │
  │     ├─ 知识图谱推导关联法条                  │
  │     ├─ 检索相似判例                         │
  │     └─ 提取赔偿标准                         │
  └──────────────────┬─────────────────────────┘
                     │ 法条 + 判例 + 赔偿标准
                     ▼
  ┌────────────────────────────────────────────┐
  │  ③ 综合建议 Agent                          │
  │     ├─ 责任分析                             │
  │     ├─ 赔偿项逐笔计算                        │
  │     ├─ 处理步骤建议                         │
  │     └─ 风险提示                             │
  └──────────────────┬─────────────────────────┘
                     │ 分析结论
                     ▼
  ┌────────────────────────────────────────────┐
  │  ④ 报告生成 Agent                          │
  │     ├─ 总结法律意见                         │
  │     ├─ 格式化报告输出                        │
  │     └─ 可选：生成法律文书初稿                │
  └────────────────────────────────────────────┘
```

---

## 五、数据工程

### 5.1 训练数据来源

| 数据类型 | 数量 |
|----------|------|
| 法条、司法解释 | 340 万条 |
| 判决文书 | 超 2 亿判例原始文本 |
| 法律咨询数据 | 爬取 + ChatGPT 增强 |
| 法律新闻/社交媒体/论坛 | 大规模原始语料 |
| 法考题 | 2000 道选择题评测集 |
| 知识图谱标注 | 人机结合筛选 |
| **合计高质量样本** | **400 万+**（10 大类、44 小类） |

### 5.2 评测机制

采用 **ELO 竞技场排名机制**（借鉴游戏匹配系统），通过模型间两两 PK + 人类评分（完整性/逻辑性/正确性/权威性）来衡量法律能力。

---

## 六、性能基准

### 6.1 LawBench 评测

| 模型 | 得分 | 差距 |
|------|------|------|
| **ChatLaw2-MoE** | **60.08** | 基准 |
| GPT-4 | 52.35 | -7.73 |
| GPT-3.5 | 45.12 | -14.96 |

> ChatLaw2-MoE 在法律专业维度上**比 GPT-4 高 7.73%**

### 6.2 法律资格考试

| 模型 | 分数 |
|------|------|
| **ChatLaw2-MoE** | **76** |
| GPT-4 | 65 |
| 人类考生（平均） | 72 |

> **超越 GPT-4 达 11 分**

### 6.3 多维度评估

| 维度 | ChatLaw2-MoE | GPT-4 |
|------|-------------|-------|
| 完整性 | ★★★★★ | ★★★★ |
| 逻辑性 | ★★★★★ | ★★★★☆ |
| 正确性 | ★★★★★ | ★★★★ |
| 权威性 | ★★★★★ | ★★★☆☆ |

---

## 七、部署方式

### 7.1 本地部署（GPU 推理）

#### 硬件要求

| 配置项 | 最低要求 | 推荐配置 |
|--------|----------|----------|
| 操作系统 | Linux | Ubuntu 20.04 LTS |
| Python | 3.8+ | 3.10/3.11 |
| 内存 | 16GB | 32GB+ |
| 存储 | 50GB | 100GB SSD |
| GPU 显存 | 8GB (int8量化) | 16GB+ (RTX 4090 / A100) |

#### 快速部署（新版 C/S 架构）

```bash
# 1. 安装
pip install git+https://gitee.com/lishangjing2024/ChatLaw.git

# 2. 启动服务端（GPU 推理，端口 5000）
conda activate chatlaw
chatlaw server pt    # PyTorch 路线

# 3. 启动客户端（Web 界面，端口 7860）
chatlaw client pt
```

#### 旧版部署（FastAPI + Gradio）

```bash
git clone https://github.com/PKU-YuanGroup/ChatLaw
cd ChatLaw
pip install -r requirements.txt
cd demo
python web.py    # 启动 FastAPI 服务，监听 :5000
```

#### GPU 显存优化策略

```python
# 策略 1：8-bit 量化（适合 8GB 显存）
model = AutoModelForCausalLM.from_pretrained(
    "path/to/model", device_map="auto", load_in_8bit=True
)

# 策略 2：半精度（适合 16GB 显存）
model = AutoModelForCausalLM.from_pretrained(
    "path/to/model", torch_dtype=torch.float16, device_map="auto"
)
```

#### 推理参数建议（法律场景）

```python
temperature = 0.1     # 低温度确保回答确定性
top_p = 0.75
max_new_tokens = 2048
```

### 7.2 API 调用方式

#### 本地 API（自己部署）

```python
import requests

response = requests.post(
    "http://localhost:5000/api/chat",
    json={
        "question": "追尾事故前车急刹车，责任怎么划分？",
        "mode": "专业"     # "普通" / "专业" / "研究"
    }
)
answer = response.json()["answer"]
```

#### 云端 API（ChatLaw 官方）

```
API 端点：https://api.chatlaw.ai/v1
当前状态：需要合作审批
预计开放：2026 Q1-Q2
```

### 7.3 与 Kinit 项目的集成架构

```
┌──────────────────────────────────────────────────────────┐
│  方案 A：本地 GPU 部署                                     │
│                                                           │
│  ┌──────────┐    HTTP      ┌───────────────┐             │
│  │ kinit-api │────────────→│ ChatLaw web.py│             │
│  │ :9000     │  内网调用    │ :5000          │             │
│  └──────────┘              │ + GPU 推理     │             │
│                            └───────────────┘             │
│  优点：数据安全，无外部依赖                                 │
│  缺点：需 GPU 服务器 ~2000元/月                            │
├──────────────────────────────────────────────────────────┤
│  方案 B：云端 API                                          │
│                                                           │
│  ┌──────────┐    HTTPS     ┌───────────────────┐         │
│  │ kinit-api │────────────→│ api.chatlaw.ai    │         │
│  │ :9000     │             │ (ChatLaw 官方)    │         │
│  └──────────┘              └───────────────────┘         │
│  优点：免运维，按量付费                                     │
│  缺点：需等待 API 开放 + 审批                              │
├──────────────────────────────────────────────────────────┤
│  方案 C：备选方案（Claude/GPT + RAG）                      │
│                                                           │
│  ┌──────────┐    HTTPS     ┌───────────────────┐         │
│  │ kinit-api │────────────→│ Claude/GPT API     │         │
│  │ :9000     │             │ + 法律 RAG 知识库  │         │
│  └──────────┘              │ + Prompt 工程      │         │
│                            └───────────────────┘         │
│  优点：立即可用，API 成熟可靠                               │
│  缺点：非法律专用模型，需自建 RAG                           │
└──────────────────────────────────────────────────────────┘
```

---

## 八、与 Kinit 项目的集成路径

### 8.1 代码集成层设计

```
kinit-api/utils/ai/
├── __init__.py
├── chatlaw_client.py      # ChatLaw 调用客户端（抽象层）
├── prompts/
│   ├── analysis.py         # 事故分析 prompt 模板
│   ├── compensation.py     # 赔付测算 prompt 模板
│   ├── chat.py             # 法律对话 system prompt
│   └── document.py         # 文书生成 prompt 模板
└── stream.py               # SSE 流式响应封装
```

### 8.2 各业务场景的 AI 调用映射

| index.html 功能 | Prompt 类型 | 输入 | 输出 | 调用方式 |
|-----------------|-------------|------|------|----------|
| AI 责任分析 | `analysis` | 事故类型/角色/受伤/描述 | 责任比例 + 法条 + 标签 JSON | 标准请求 |
| 赔付金额测算 | `compensation` | 受伤信息/医疗费/误工 | 分项金额 + 总计 JSON | 标准请求 |
| 处理建议 | 同 `analysis` | 分析 + 赔付结果 | 分步建议列表 | 一并返回 |
| 法律文书生成 | `document` | 模板类型 + 变量值 | 完整填充的文书文本 | 标准请求 |
| AI 法律对话 | `chat` | 用户消息 + 历史 | 法律建议回复 | **SSE 流式** |

### 8.3 关键 Prompt 设计（事故分析示例）

```python
SYSTEM_PROMPT = """你是一个专业的交通事故法律分析助手。
请严格按照以下 JSON 格式返回分析结果：
{
  "responsibility": {
    "party_a_percent": 70,
    "party_b_percent": 30,
    "analysis": "责任划分分析文本",
    "legal_basis": ["道交法第43条", "..."],
    "tags": ["追尾事故", "甲方主责"]
  },
  "compensation": {
    "items": [
      {"name": "医疗费", "amount": 3200, "basis": "实际票据"}
    ],
    "total": 12750,
    "disclaimer": "以上为预估参考"
  },
  "advices": [{"title": "...", "content": "..."}]
}

注意：引用法条使用中国现行有效法律法规，金额用人民币元。"""

USER_PROMPT = """请分析以下交通事故：
事故类型：{accident_type}
事故地点：{accident_location}
当事人角色：{user_role}
受伤情况：{injury_level}
责任认定：{responsibility}
事故经过：{description}
保险信息：{insurance_info}"""
```

### 8.4 ChatLaw 客户端封装

```python
# utils/ai/chatlaw_client.py
import httpx
from typing import AsyncGenerator
from application.settings import CHATLAW_CONFIG

class ChatLawClient:
    """AI 调用抽象层，支持 ChatLaw / Claude / GPT 可替换"""

    def __init__(self):
        self.base_url = CHATLAW_CONFIG.get("api_url")
        self.api_key = CHATLAW_CONFIG.get("api_key")
        self.model = CHATLAW_CONFIG.get("model", "chatlaw-moe")
        self.timeout = CHATLAW_CONFIG.get("timeout", 60)

    async def chat(self, messages: list[dict], **kwargs) -> dict:
        """标准请求"""
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            resp = await client.post(
                f"{self.base_url}/api/chat",
                json={"messages": messages, "temperature": 0.1, ...}
            )
            return resp.json()

    async def chat_stream(self, messages: list[dict]) -> AsyncGenerator[str, None]:
        """SSE 流式请求"""
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            async with client.stream("POST", f"{self.base_url}/api/chat/stream",
                                      json={"messages": messages, "stream": True}) as resp:
                async for line in resp.aiter_lines():
                    if line.startswith("data: "):
                        yield line[6:]
```

---

## 九、三种接入方案对比

| 维度 | 方案 A：本地部署 | 方案 B：云端 API | 方案 C：Claude/GPT + RAG |
|------|:--:|:--:|:--:|
| **可用性** | 立即可用 | 需等待 2026 Q1-Q2 | **立即可用** |
| **法律专业性** | ★★★★★ | ★★★★★ | ★★★★ (需 RAG 补偿) |
| **硬件成本** | GPU ~2000元/月 | 0 | 0 |
| **API 成本** | 0（仅电费） | 按 token 计费 | 按 token 计费 |
| **数据安全** | ★★★★★ | ★★★ | ★★★ |
| **运维复杂度** | 高 | 低 | 低 |
| **延迟** | 低（内网） | 中 | 中 |
| **并发能力** | 受 GPU 限制 | 弹性 | 弹性 |

---

## 十、推荐策略

```
第一阶段（MVP 开发期，第 1-8 周）：
  → 方案 C（Claude/GPT API + RAG 法律知识库）
  → 理由：立即可用，快速验证业务流程，零硬件投入

第二阶段（正式上线前，第 9-12 周）：
  → 评估方案 B（ChatLaw 云端 API）
  → 理由：若 API 已开放则切换，法律专用模型准确率更高

第三阶段（规模化运营后）：
  → 方案 A（ChatLaw 本地 GPU 部署）
  → 理由：数据安全可控、长期成本更低、可定制微调
```

**核心原则**：通过 `utils/ai/chatlaw_client.py` 抽象层保持业务代码与具体 AI 模型解耦，切换模型仅需修改配置，无需改动业务逻辑。

---

## 十一、关键风险

| 风险 | 概率 | 影响 | 应对 |
|------|------|------|------|
| ChatLaw 云端 API 延期开放 | 高 | 高 | 先用 Claude/GPT + RAG 快速上线 |
| 本地部署 GPU 不够 | 中 | 中 | 8-bit 量化或租用云端 GPU |
| 回答速度不满足对话需求 | 低 | 中 | 流式响应 + 更大的 GPU |
| 开源协议限制商用 | 中 | 高 | 持续关注许可更新；备选百川/通义千问法律版 |

---

Sources:
- [ChatLaw GitHub](https://github.com/PKU-YuanGroup/ChatLaw)
- [北大开源ChatLaw：MoE+RAG+图谱+多agent方案](https://blog.csdn.net/Code1994/article/details/144530853)
- [ChatLaw法律AI零基础上手指南](https://blog.gitcode.com/43f6c22eb32e4e18d55ea7246b3b38ca.html)
- [ChatLaw智能法律助手](https://developer.baidu.com/article/detail.html?id=3368783)
