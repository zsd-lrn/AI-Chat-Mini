# AI Chat Mini 设计文档

## 概述

一个带记忆的多轮 AI 对话网页应用，支持多模型切换、流式输出、会话管理，采用现代化 UI 设计。

## 技术选型

| 层 | 选型 |
|---|---|
| 后端 | FastAPI + openai SDK + SQLite (aiosqlite) |
| 前端 | Vue3 + Vite + TypeScript + TailwindCSS + Pinia |
| 流式 | SSE（FastAPI StreamingResponse + fetch ReadableStream） |
| Markdown | markdown-it + highlight.js |
| 部署 | docker-compose（nginx + uvicorn） |

## 功能清单

### 核心功能
- 简洁聊天界面（对话气泡）
- 输入框 + 发送按钮（Shift+Enter 换行，Enter 发送）
- 多轮对话，上下文自动携带
- 流式输出（SSE 打字机效果 + 闪烁光标）
- 停止生成按钮

### 会话管理
- 新建对话
- 会话列表（按日期分组）
- 切换/删除会话
- 自动生成对话标题（首次对话后用 LLM 生成 4 字摘要）

### 模型设置
- 多模型配置（config.yaml 统一管理）
- 一键切换模型
- temperature 滑块调节
- 支持任意 OpenAI 兼容格式 API（DeepSeek、通义千问、智谱等）

### 附加功能
- 对话导出（Markdown / JSON）
- 消息重新生成
- 消息复制按钮
- Token 用量显示
- 明暗主题切换
- 响应式布局（桌面 + 移动端）

## 架构设计

```
┌─────────────────────────────────────────────────┐
│                  Nginx (Docker)                  │
│         静态文件托管 + API 反向代理               │
├────────────────────┬────────────────────────────┤
│   Vue3 前端 (:80)  │   FastAPI 后端 (:8000)     │
│                    │                             │
│  Sidebar           │   /api/chat (SSE)          │
│  ChatWindow  ◄─SSE─┤   /api/sessions            │
│  InputBar          │   /api/models               │
│  SettingsPanel     │          │                  │
│                    │   LLM Service (openai SDK)  │
│  Pinia Store       │          │                  │
│                    │   SQLite                    │
└────────────────────┴────────────────────────────┘
```

## 数据库设计

### sessions 表

| 字段 | 类型 | 说明 |
|------|------|------|
| id | TEXT PK | UUID |
| title | TEXT | 对话标题（自动生成/可编辑） |
| model | TEXT | 使用的模型 ID |
| temperature | REAL | 温度参数，默认 0.7 |
| created_at | DATETIME | 创建时间 |
| updated_at | DATETIME | 更新时间 |

### messages 表

| 字段 | 类型 | 说明 |
|------|------|------|
| id | TEXT PK | UUID |
| session_id | TEXT FK | 关联会话 |
| role | TEXT | user / assistant |
| content | TEXT | 消息内容 |
| token_count | INTEGER | token 用量 |
| created_at | DATETIME | 创建时间 |

## API 设计

### 对话

| 方法 | 路径 | 说明 |
|------|------|------|
| POST | /api/chat/stream | 流式对话（SSE） |
| POST | /api/chat/regenerate | 重新生成最后一条回复 |
| POST | /api/chat/stop | 停止生成 |

**SSE 响应格式：**
```
data: {"type":"chunk","content":"你"}
data: {"type":"chunk","content":"好"}
data: {"type":"done","token_count":128}
```

### 会话管理

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | /api/sessions | 会话列表 |
| POST | /api/sessions | 新建会话 |
| GET | /api/sessions/:id | 会话详情 + 消息 |
| PUT | /api/sessions/:id | 更新会话 |
| DELETE | /api/sessions/:id | 删除会话 |
| GET | /api/sessions/:id/export | 导出（?format=markdown\|json） |

### 模型

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | /api/models | 可用模型列表 |

## 前端组件结构

```
src/
├── App.vue                    # 根组件，布局容器
├── components/
│   ├── Sidebar.vue            # 左侧栏：会话列表 + 新建按钮
│   ├── ChatWindow.vue         # 对话主区域：消息流 + 自动滚动
│   ├── MessageBubble.vue      # 单条消息：头像 + 气泡 + 操作
│   ├── InputBar.vue           # 底部输入栏：输入框 + 发送/停止
│   ├── SettingsPanel.vue      # 模型选择 + temperature 滑块
│   └── ThemeToggle.vue        # 明暗切换
├── stores/
│   └── chat.ts                # Pinia 状态管理
├── utils/
│   ├── stream.ts              # SSE 流式读取
│   ├── markdown.ts            # Markdown 渲染
│   └── export.ts              # 导出功能
├── styles/
│   └── main.css               # Tailwind 入口 + CSS 变量
└── types/
    └── index.ts               # 类型定义
```

## UI 设计

### 风格
- 紫蓝渐变品牌色（#667eea → #764ba2）
- 支持明暗主题切换，颜色通过 CSS 变量控制，切换时平滑过渡
- 参考 ChatGPT 布局、Claude 气泡风格、DeepSeek 深色配色

### 布局
- 桌面端：左侧会话栏（220px）+ 中间对话区
- 移动端（<768px）：侧栏收起为汉堡菜单

### 动画与交互
- 消息出现：fade-in + slide-up
- 流式输出：末尾闪烁光标
- 发送按钮：hover 渐变位移 + 点击缩放
- 侧栏：滑入滑出过渡
- 主题切换：CSS 变量平滑过渡
- 消息操作按钮：hover 浮现
- 自动滚底 + 用户上翻时暂停 + "回到底部"浮动按钮
- 空状态：欢迎语 + 快捷提问建议

## 后端目录结构

```
backend/
├── main.py                # FastAPI 入口
├── config.py              # 配置管理
├── routers/
│   ├── chat.py            # 对话路由
│   ├── sessions.py        # 会话路由
│   └── models.py          # 模型路由
├── services/
│   ├── llm.py             # LLM 调用封装
│   └── session.py         # 会话/消息 CRUD
├── db/
│   ├── database.py        # aiosqlite 连接
│   └── init.sql           # 建表 SQL
├── config.yaml            # 模型配置
└── requirements.txt
```

## 配置管理

### config.yaml

```yaml
models:
  - name: "DeepSeek Chat"
    id: "deepseek-chat"
    base_url: "https://api.deepseek.com/v1"
    api_key: "sk-xxx"
  - name: "通义千问"
    id: "qwen-turbo"
    base_url: "https://dashscope.aliyuncs.com/compatible-mode/v1"
    api_key: "sk-xxx"

defaults:
  model: "deepseek-chat"
  temperature: 0.7
  max_tokens: 2048

server:
  host: "0.0.0.0"
  port: 8000
```

- API Key 支持配置文件写入或环境变量覆盖
- 用户可自由添加任意 OpenAI 兼容模型

## Docker 部署

docker-compose 包含：
- **nginx**：前端静态文件 + 反向代理 /api → backend:8000
- **backend**：uvicorn 运行 FastAPI
- SQLite 数据文件通过 volume 挂载持久化

## 关键实现细节

1. **停止生成**：后端维护 `session_id → asyncio.Event` 映射，流式生成循环中检查 event，前端调 /api/chat/stop 触发
2. **自动标题**：首次对话完成后，后台异步调用 LLM "用4个字概括这段对话"
3. **Token 计算**：从 LLM 响应的 usage 字段获取，流式模式在最后一个 chunk 返回
4. **多模型切换**：统一使用 openai SDK 的 AsyncOpenAI(base_url=..., api_key=...)，切换模型只换参数
