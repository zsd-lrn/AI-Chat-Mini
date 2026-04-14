# AI Chat Mini

一个带记忆的多轮 AI 对话网页应用，支持流式输出、会话管理、多模型切换，采用现代化 UI 设计。

## 功能特性

- **多轮对话** — 完整上下文记忆，历史消息自动携带
- **流式输出** — SSE 打字机效果 + 闪烁光标
- **会话管理** — 新建 / 切换 / 删除对话，按日期分组，自动生成标题
- **多模型支持** — 兼容任意 OpenAI 格式 API（DeepSeek、通义千问、智谱、Ollama 等）
- **模型管理** — 可视化添加 / 编辑 / 删除 / 测试模型，无需编辑配置文件
- **模型切换 + Temperature 调节** — 设置面板一键操作
- **Markdown 渲染 + 代码高亮** — markdown-it + highlight.js
- **停止生成** — 流式输出中可随时打断
- **消息重新生成** — 对 AI 回答不满意可重新生成
- **消息复制 + Token 用量显示**
- **对话导出** — 支持 Markdown / JSON 格式
- **明暗主题切换** — CSS 变量驱动，平滑过渡
- **响应式布局** — 桌面端 + 移动端自适应
- **Docker 一键部署**

## 技术栈

| 层 | 选型 |
|---|---|
| 后端 | Python 3.11+、FastAPI、SQLite (aiosqlite)、openai SDK |
| 前端 | Vue3、TypeScript、Vite、TailwindCSS、Pinia |
| Markdown | markdown-it + highlight.js |
| 流式传输 | SSE（FastAPI StreamingResponse + fetch ReadableStream） |
| 部署 | Docker Compose、Nginx |

## 快速开始

### 环境要求

- **本地开发：** Python 3.11+、Node.js 20+
- **Docker 部署：** Docker + Docker Compose

### 1. 克隆项目

```bash
git clone <repo-url>
cd ai-chat-mini
```

### 2. 配置模型

有三种方式配置 API Key（任选其一）：

**方式一：通过前端界面配置（推荐）**

启动项目后，点击侧栏「模型管理」，在界面上添加模型并测试连接。

**方式二：编辑配置文件**

编辑 `backend/config.yaml`：

```yaml
models:
  - name: "DeepSeek Chat"        # 显示名称
    id: "deepseek-chat"          # 模型 ID
    base_url: "https://api.deepseek.com/v1"  # API 地址
    api_key: "sk-your-key-here"  # 替换为你的 API Key

  # 可添加多个模型
  - name: "通义千问"
    id: "qwen-turbo"
    base_url: "https://dashscope.aliyuncs.com/compatible-mode/v1"
    api_key: "sk-your-key-here"

defaults:
  model: "deepseek-chat"   # 默认使用的模型
  temperature: 0.7         # 默认温度
  max_tokens: 2048         # 最大输出 token 数
```

**方式三：环境变量**

```bash
export DEEPSEEK_CHAT_API_KEY=sk-xxx
```

环境变量命名规则：将模型 `id` 转为大写，`-` 替换为 `_`，加 `_API_KEY` 后缀。

### 3a. 本地开发启动

```bash
# 启动后端（终端 1）
cd backend
pip install -r requirements.txt
python main.py
# 后端运行在 http://localhost:8000
# API 文档在 http://localhost:8000/docs

# 启动前端（终端 2）
cd frontend
npm install
npm run dev
# 前端运行在 http://localhost:5173
```

打开浏览器访问 **http://localhost:5173**

### 3b. Docker 一键部署

```bash
# 构建并启动
docker compose up -d

# 查看日志
docker compose logs -f

# 停止
docker compose down
```

打开浏览器访问 **http://localhost**

> 数据库文件通过 Docker Volume 持久化，`docker compose down` 不会丢失数据。
> 使用 `docker compose down -v` 会同时删除数据。

## 项目结构

```
ai-chat-mini/
├── backend/                     # Python 后端
│   ├── main.py                  # FastAPI 入口 + 生命周期管理
│   ├── config.py                # 配置管理（YAML + 环境变量）
│   ├── config.yaml              # 模型配置
│   ├── requirements.txt         # Python 依赖
│   ├── Dockerfile
│   ├── db/
│   │   ├── database.py          # SQLite 连接管理（单例 + WAL 模式）
│   │   └── init.sql             # 建表 SQL
│   ├── services/
│   │   ├── llm.py               # LLM 调用（流式生成 + 标题生成 + 客户端缓存）
│   │   ├── session.py           # 会话 / 消息 CRUD + 导出
│   │   └── model.py             # 模型 CRUD + 连接测试
│   └── routers/
│       ├── chat.py              # 对话路由（流式 / 重新生成 / 停止）
│       ├── sessions.py          # 会话路由
│       └── models.py            # 模型路由
├── frontend/                    # Vue3 前端
│   ├── src/
│   │   ├── App.vue              # 根组件，视图切换
│   │   ├── components/
│   │   │   ├── Sidebar.vue      # 会话列表 + 新建 + 模型管理入口
│   │   │   ├── ChatWindow.vue   # 对话区 + 欢迎页 + 自动滚动
│   │   │   ├── MessageBubble.vue# 消息气泡 + 操作按钮
│   │   │   ├── InputBar.vue     # 输入框 + 发送/停止按钮
│   │   │   ├── SettingsPanel.vue# 模型选择 + temperature + 导出
│   │   │   ├── ModelManager.vue # 模型管理页
│   │   │   ├── ModelFormModal.vue# 模型表单弹窗
│   │   │   └── ThemeToggle.vue  # 明暗主题切换
│   │   ├── stores/chat.ts       # Pinia 状态管理
│   │   ├── utils/
│   │   │   ├── api.ts           # API 客户端
│   │   │   ├── stream.ts        # SSE 流式读取
│   │   │   └── markdown.ts      # Markdown 渲染
│   │   ├── types/index.ts       # TypeScript 类型
│   │   └── styles/main.css      # TailwindCSS + 主题变量
│   ├── package.json
│   ├── vite.config.ts
│   ├── tsconfig.json
│   ├── Dockerfile               # 多阶段构建（Node → Nginx）
│   └── index.html
├── nginx/
│   └── default.conf             # Nginx 反向代理 + SPA 路由
├── docker-compose.yml           # 一键部署编排
└── docs/                        # 设计文档 + 实现计划
```

## API 概览

| 方法 | 路径 | 说明 |
|------|------|------|
| POST | `/api/chat/stream` | 流式对话（SSE） |
| POST | `/api/chat/regenerate` | 重新生成回复 |
| POST | `/api/chat/stop` | 停止生成 |
| GET | `/api/sessions` | 会话列表 |
| POST | `/api/sessions` | 新建会话 |
| GET | `/api/sessions/:id` | 会话详情 + 消息 |
| PUT | `/api/sessions/:id` | 更新会话 |
| DELETE | `/api/sessions/:id` | 删除会话 |
| GET | `/api/sessions/:id/export` | 导出（`?format=markdown\|json`） |
| GET | `/api/models` | 模型列表 |
| POST | `/api/models` | 新增模型 |
| PUT | `/api/models/:id` | 编辑模型 |
| DELETE | `/api/models/:id` | 删除模型 |
| POST | `/api/models/test` | 测试模型连接 |

启动后端后访问 **http://localhost:8000/docs** 可查看交互式 API 文档（Swagger UI）。

## 支持的模型

任何兼容 OpenAI Chat Completions API 格式的模型均可接入：

| 平台 | 示例模型 | base_url |
|------|---------|----------|
| DeepSeek | deepseek-chat | `https://api.deepseek.com/v1` |
| 通义千问 | qwen-turbo | `https://dashscope.aliyuncs.com/compatible-mode/v1` |
| 智谱 AI | glm-4 | `https://open.bigmodel.cn/api/paas/v4` |
| Ollama（本地） | llama3 | `http://localhost:11434/v1` |

## License

MIT
