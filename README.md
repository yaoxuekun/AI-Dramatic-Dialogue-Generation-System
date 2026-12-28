# AI漫剧生成对话系统

基于自然对话的AI漫剧创作平台，通过多轮对话收集用户需求，自动生成完整的漫画剧本、分镜和角色设定。

## 项目概述

这是一个全栈的AI漫剧生成系统，用户可以通过自然对话的形式与AI创作助手交互，逐步完善漫剧设定，最终生成包含角色、剧情、分镜、对白等完整内容的漫画剧本。

**核心特性：**

- **智能对话交互**：多阶段 AI Agent 流水线（指代消解→意图路由→记忆管理→子Agent执行），自动理解用户意图并路由到对应操作
- **渐进式生成**：多轮对话逐步细化角色、剧情、风格设定
- **完整漫剧内容**：自动生成剧情大纲、分卷大纲、小节故事、分镜脚本
- **AI 资产生成**：识别人物和场景，使用可配置的生图模型生成设定图，跨小节复用已有资产
- **异步任务架构**：RabbitMQ 消息队列驱动非对话 AI 任务，支持逐卷/逐节增量回传
- **智能记忆管理**：Redis 短期记忆 + 长期记忆压缩 + 关键事实提取，支持跨会话上下文理解
- **提示词动态管理**：数据库配置提示词，按题材/风格精确匹配特定提示词
- **用户权限系统**：ROOT/ADMIN/USER 三级角色，分级管理功能权限
- **结构化输出防护**：LLM 结构化 JSON 输出自动修复，覆盖截断、转义、格式错误等异常

## 系统架构

### 技术栈

| 层级       | 技术选型                                                           |
| -------- | -------------------------------------------------------------- |
| **前端**   | Vue 3 + TypeScript + Pinia + Vue Router + Axios + Element Plus |
| **后端**   | Python + FastAPI + PyMySQL + Redis + RabbitMQ                  |
| **AI引擎** | Python + LangChain + FastAPI + Pydantic + 可配置文本模型 |
| **图片生成** | OpenAI 兼容 Images API（如 GPT Image 2.6） |
| **数据库**  | MySQL 8.0 + Redis 7                                            |
| **消息队列** | RabbitMQ 3.12+                                                 |

### 架构图

```
┌─────────────┐    HTTP          ┌─────────────────┐    RabbitMQ     ┌─────────────────┐
│   Vue 前端   │ ───────────────► │  FastAPI 后端    │ ──────────────► │  Python AI 引擎  │
│  :8080      │ ◄─────────────── │  :8085          │ ◄────────────── │  :5000          │
└─────────────┘    轮询结果       └────────┬────────┘    结果回传     └────────┬────────┘
                                          │                                  │
                          ┌───────────────┼───────────────┐                  │
                          │               │               │                  │
                  ┌───────▼───────┐ ┌─────▼───────┐ ┌─────▼───────┐   ┌─────▼───────┐
                  │    MySQL     │ │    Redis    │ │   RabbitMQ  │   │   GPT API   │
                  │  :3306      │ │  :6379     │ │  :5672     │   │  图片生成    │
                  └──────────────┘ └────────────┘ └────────────┘   └─────────────┘
```

**调用链路：**

- **对话消息**：前端 → FastAPI 后端 → Python Agent (HTTP) → 指代消解 → 意图路由 → 记忆更新 → 子 Agent → 后端执行
- **故事生成**：前端 → FastAPI 后端 → RabbitMQ → Python Worker → RabbitMQ → 后端监听落库 → 前端轮询
- **消息持久化**：前端 → FastAPI 后端 → Redis 短期记忆 → RabbitMQ → MySQL 持久化

## 快速开始

### 前置要求

- **Node.js 18+ 和 npm 9+** (`node -v`、`npm -v`)
- **Python 3.11 或 3.12** (`python --version`)
- **MySQL 8.0**
- **Redis 7**
- **RabbitMQ 3.12+**

Windows 可以直接运行 MySQL、Redis、RabbitMQ 和三个应用进程。也可以用 Docker Desktop 运行基础设施。已经运行的服务可以直接复用。

### 环境配置

下列配置命令从项目根目录执行。使用下载的 ZIP 时，解压后进入项目目录即可。

#### 获取代码

```bash
git clone https://github.com/yaoxuekun/AI-Dramatic-Dialogue-Generation-System.git
cd AI-Dramatic-Dialogue-Generation-System
```

#### 启动基础设施

##### 原生 Windows

以下步骤适用于 Windows 10/11 x64。已安装对应服务时，可以直接检查端口并继续初始化数据库。

1. **MySQL 8.0**。用安装器安装 MySQL Server 8.0，将其配置为 Windows 服务，保留 TCP 端口 `3306` 并设置 `root` 密码。在 `services.msc` 中确认 MySQL 服务已启动，默认服务名通常是 `MySQL80`。[MySQL Windows 安装说明](https://dev.mysql.com/doc/refman/8.0/en/windows-installation.html) · [MySQL 安装器下载](https://dev.mysql.com/downloads/installer/)
2. **Redis 7**。下载 Redis 7.4 系列的 Windows x64 Cygwin 社区版 ZIP，解压后在 PowerShell 中进入 `redis-server.exe` 所在目录，执行下面的命令。数据文件保存在该目录，保持窗口运行。[Redis Windows 社区版发布页](https://github.com/redis-windows/redis-windows/releases)

   ```powershell
   .\redis-server.exe --bind 127.0.0.1 --port 6379 --protected-mode yes --appendonly yes
   ```

   在另一个 PowerShell 窗口进入同一目录，执行 `.\redis-cli.exe -h 127.0.0.1 -p 6379 ping`，应返回 `PONG`。

3. **RabbitMQ**。按兼容表选择 RabbitMQ 和 64 位 Erlang/OTP 版本。用管理员权限先装 Erlang，再装 RabbitMQ。安装完成后在 `services.msc` 中确认 `RabbitMQ` 服务正在运行，应用端口为 `5672`。同一台电脑上的本地开发可以使用默认的 `guest` / `guest` 和虚拟主机 `/`。[RabbitMQ Windows 安装说明](https://www.rabbitmq.com/docs/install-windows) · [Erlang 版本兼容表](https://www.rabbitmq.com/docs/which-erlang)

用 PowerShell 检查三个服务端口。

```powershell
3306, 6379, 5672 | ForEach-Object {
    Test-NetConnection -ComputerName 127.0.0.1 -Port $_ -InformationLevel Quiet
}
```

三个端口都应返回 `True`。既有服务使用不同端口时，将测试命令和应用配置改为实际端口。

##### Docker（可选）

以下命令用于首次创建容器。执行前把三个 `REPLACE_...` 替换为各自的密码。端口映射仅绑定到本机，命名卷用于保存数据。

```shell
docker run -d --name aisay-mysql --restart unless-stopped -p 127.0.0.1:3306:3306 -v aisay-mysql-data:/var/lib/mysql -e MYSQL_ROOT_PASSWORD=REPLACE_MYSQL_ROOT_PASSWORD -e MYSQL_DATABASE=springcloud -e MYSQL_USER=aisay -e MYSQL_PASSWORD=REPLACE_MYSQL_APP_PASSWORD mysql:8.0
docker run -d --name aisay-redis --restart unless-stopped -p 127.0.0.1:6379:6379 -v aisay-redis-data:/data redis:7 redis-server --appendonly yes
docker run -d --name aisay-rabbitmq --hostname aisay-rabbitmq --restart unless-stopped -p 127.0.0.1:5672:5672 -p 127.0.0.1:15672:15672 -v aisay-rabbitmq-data:/var/lib/rabbitmq -e RABBITMQ_DEFAULT_USER=aisay -e RABBITMQ_DEFAULT_PASS=REPLACE_RABBITMQ_PASSWORD rabbitmq:4-management
```

容器已创建时，通过 `docker start aisay-mysql aisay-redis aisay-rabbitmq` 启动。首次创建的密码保存在数据卷对应的服务中。

#### 初始化数据库

等待 MySQL 可连接后，从项目根目录执行。使用上面的容器时，可直接使用容器内的 MySQL 客户端：

```shell
docker cp fastapi-backend/db/init.sql aisay-mysql:/tmp/aisay-init.sql
docker exec -it aisay-mysql mysql --default-character-set=utf8mb4 -u root -p -e "source /tmp/aisay-init.sql"
```

使用原生 Windows MySQL 时，从项目根目录执行以下命令。按实际安装目录调整 `$mysql`，两次提示都输入 MySQL 管理员密码。第一条导入建表脚本，第二条进入 MySQL 控制台。

```powershell
$mysql = 'C:\Program Files\MySQL\MySQL Server 8.0\bin\mysql.exe'
& $mysql -h 127.0.0.1 --default-character-set=utf8mb4 -u root -p -e 'source fastapi-backend/db/init.sql'
& $mysql -h 127.0.0.1 -u root -p
```

首次创建本地应用账号时，在 `mysql>` 提示符下执行以下 SQL，先把占位符替换为应用账号的密码。已有应用账号时，可以沿用该账号并确认它拥有同样的数据库权限。

```sql
CREATE USER 'aisay'@'localhost' IDENTIFIED BY 'REPLACE_MYSQL_APP_PASSWORD';
GRANT SELECT, INSERT, UPDATE, DELETE ON springcloud.* TO 'aisay'@'localhost';
EXIT;
```

使用其他系统上已有的 MySQL 服务时，从项目根目录运行下面的命令，并为应用账号授予上述数据库权限。

```shell
mysql -h 127.0.0.1 --default-character-set=utf8mb4 -u root -p -e "source fastapi-backend/db/init.sql"
```

脚本会创建数据表及默认题材、风格和权限配置。已有配置值会保留。旧版本数据库的升级应按原版本补齐对应迁移，初始化脚本主要用于新库和重复初始化。

#### 复制配置模板

首次配置时复制模板。已有配置时，在原文件里补齐对应项。

```powershell
Copy-Item fastapi-backend/.env.example fastapi-backend/.env
Copy-Item config.txt.example config.txt
Copy-Item python-ai/api.yml.example python-ai/api.yml
```

```bash
cp fastapi-backend/.env.example fastapi-backend/.env
cp config.txt.example config.txt
cp python-ai/api.yml.example python-ai/api.yml
```

- `fastapi-backend/.env` 填写 MySQL、Redis、RabbitMQ 连接信息并设置随机的 `jwt_secret`。按原生 Windows 示例部署时，MySQL 用户填 `aisay`，密码填创建应用账号时设置的密码。使用本机默认 RabbitMQ 账号时，用户名和密码均为 `guest`。按 Docker 示例部署时，MySQL 和 RabbitMQ 用户均填 `aisay`，密码分别填写创建容器时设置的密码。
- 根目录的 `config.txt` 供 AI 引擎读取数据库提示词、消费 RabbitMQ 任务和调用后端内部接口。MySQL 和 RabbitMQ 的连接信息（包括 RabbitMQ 的虚拟主机）应与 `.env` 一致。按本机默认端口部署时，保留模板中的 `127.0.0.1`、数据库 `springcloud` 和 RabbitMQ 虚拟主机 `/`。
- `.env` 的 `internal_ai_token` 和 `config.txt` 的 `backend_internal.token` 应使用同一个随机值，与 `jwt_secret` 分开生成。可运行两次 `python -c "import secrets; print(secrets.token_hex(32))"`。
- 对话和剧本文本生成共用 `python-ai/api.yml` 的 `llm`。填写 `api_key` 和所选模型的 `model` ID。直接使用 OpenAI 时，`base_url` 填 `https://api.openai.com/v1`。使用其他 OpenAI 兼容服务时，填写服务商提供的 API 基础地址，省略末尾的 `/chat/completions`。选择支持流式输出、JSON 模式和工具调用的模型。服务商要求额外请求参数时，可在 `llm.extra_body` 中配置。
- 生图服务使用同一文件中的 `image`，单独填写 `api_key`、`base_url` 和 `model`。模板中的 `gpt-image-2.6` 是生图网关的模型示例。修改配置后重启 AI 引擎。
- 后端和 AI 引擎共用 `fastapi-backend/.env` 中的 `storage_root_path`。自定义路径时，两个进程都需要能读写该目录。
- 如果旧版曾将图片保存在 `backend/storage/generated-assets`，可将该目录复制到当前共用存储目录，保留文件的相对路径。

### 启动服务

分别从项目根目录打开三个终端。下面使用各服务的虚拟环境，避免两个 Python 服务的依赖互相影响。

**窗口 1 — FastAPI 后端（PowerShell）**

```powershell
cd fastapi-backend
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m uvicorn main:app --host 127.0.0.1 --port 8085
```

**窗口 2 — Python AI 引擎（PowerShell）**

```powershell
cd python-ai
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m uvicorn main:app --host 127.0.0.1 --port 5000
```

在 Linux 或 macOS 上，创建虚拟环境后，将上述 `.\.venv\Scripts\python.exe` 替换为 `./.venv/bin/python`。

**窗口 3 — Vue 前端（PowerShell）**

```powershell
cd frontend
npm.cmd ci
npm.cmd run dev
```

Linux 和 macOS 使用 `npm ci` 和 `npm run dev`。初次启动成功后，Windows 日常启动先确认 MySQL 和 RabbitMQ 服务正在运行，按上面的命令启动 Redis，再分别执行三个窗口的最后一条启动命令。依赖更新后重新安装对应服务的依赖。

### 访问应用

- 前端界面 <http://127.0.0.1:8080>
- 后端健康检查 <http://127.0.0.1:8085/health>
- 后端 API 文档 <http://127.0.0.1:8085/docs>
- AI 引擎 API 文档 <http://127.0.0.1:5000/docs>
- RabbitMQ 管理界面 <http://127.0.0.1:15672>，需启用管理插件

新注册账号的角色为 `USER`。如果需要管理页面，可使用 MySQL 管理账号将自己已注册的账号设为 `ROOT`，再重新登录。

```sql
UPDATE springcloud.users SET role = 'ROOT' WHERE username = '你的用户名';
```

### 验证部署

1. 打开前端、确认后端 `/health` 返回 `status: ok`，并检查 AI 引擎日志中是否出现 RabbitMQ worker 的消费日志。
2. 注册并登录，创建一个对话，发一条短消息。刷新页面后检查对话历史。
3. 在该会话中生成大纲，依次尝试分卷、小节、图片和分镜。生成是异步任务，可在漫剧详情中查看结果。实际模型调用会消耗服务商额度。
4. 打开生成图片，按需上传角色音频并导出 Word。

### 服务器部署

按上述步骤配置 MySQL、Redis 和 RabbitMQ。用进程管理器保持两个 Uvicorn 进程运行，并给它们各自设置工作目录。对外访问走同一个 HTTPS 域名，后端和 AI 引擎可继续监听本机地址。

```shell
cd frontend
npm ci
npm run build
```

将生成的 `frontend/dist` 部署到静态站点目录。在 Nginx 的 HTTPS `server` 块中加入以下配置，将路径替换为实际部署位置。保留 `/api/` 路径前缀，前端页面和 API 可共用域名。

```nginx
root /srv/aisay/frontend/dist;
client_max_body_size 12m;

location / {
    try_files $uri $uri/ /index.html;
}

location /api/ {
    proxy_pass http://127.0.0.1:8085;
    proxy_set_header Host $host;
    proxy_read_timeout 130s;
}
```

部署更新时备份 MySQL 和共享存储目录，保留两个服务的配置及命名卷。

### 运行测试

在 `python-ai` 目录使用 AI 引擎的虚拟环境执行单元测试，无需启动服务或配置模型密钥。

```powershell
.\.venv\Scripts\python.exe -m pytest test -k "not test_api_"
```

全量测试还会创建账号、会话和故事，并等待异步剧情大纲生成。使用独立的 MySQL 库、Redis DB、RabbitMQ 虚拟主机和存储目录，运行配套的后端和 AI Worker。将 `AISAY_TEST_BASE_URL` 设置为测试后端的地址，再运行：

```powershell
$env:AISAY_TEST_BASE_URL = "http://127.0.0.1:8086"
.\.venv\Scripts\python.exe -m pytest test
```

## 项目结构

```
AI-Dramatic-Dialogue-Generation-System/
├── fastapi-backend/               # Python FastAPI 后端
│   ├── main.py                    # 应用入口
│   ├── config.py                  # 配置管理
│   ├── database.py                # 数据库连接池
│   ├── redis_client.py            # Redis 连接
│   ├── rabbitmq_client.py         # RabbitMQ 连接
│   ├── dependencies.py            # 认证依赖注入
│   ├── constants.py               # 常量定义
│   ├── routers/                   # API 路由
│   │   ├── auth.py                # 认证接口
│   │   ├── user.py                # 用户管理
│   │   ├── chat.py                # 聊天服务
│   │   ├── story.py               # 漫剧服务
│   │   ├── file.py                # 文件服务
│   │   ├── outline_option.py      # 大纲配置
│   │   ├── feature_permission.py  # 功能权限
│   │   └── prompt.py              # Prompt 管理
│   ├── schemas/                   # Pydantic 数据模型
│   ├── repositories/              # 数据访问层
│   ├── services/                  # 业务逻辑层
│   │   ├── task_publisher.py      # RabbitMQ 任务发布
│   │   ├── result_consumer.py     # RabbitMQ 结果消费者
│   │   ├── chat_persist_consumer.py # 聊天持久化消费者
│   │   └── chat_dispatcher.py     # 对话白名单分发
│   ├── db/                        # 数据库初始化脚本
│   │   └── init.sql               # 数据库初始化
│   └── utils/                     # 工具类
│
├── python-ai/                     # Python AI 引擎
│   ├── main.py                    # FastAPI 入口
│   ├── ai_runtime.py              # 通用运行时 (LLM, 重试, JSON修复)
│   ├── story_ai.py                # 故事 API 兼容门面
│   ├── story_ai_pkg/              # 故事 AI 包
│   │   ├── outline.py             # 剧情大纲生成
│   │   ├── volumes.py             # 分卷大纲生成
│   │   ├── sections.py            # 小节故事生成
│   │   ├── assets.py              # 人物/场景资产
│   │   ├── scripts.py             # 分镜脚本生成
│   │   └── prompt_repository.py   # Prompt 动态加载
│   ├── chat_ai.py                 # 对话 Agent 入口
│   ├── chat_agent_pkg/            # 智能对话 Agent 包
│   │   ├── routing.py             # 意图路由
│   │   ├── memory.py              # 记忆管理
│   │   ├── sub_agents.py          # ReAct 子 Agent
│   │   └── tools.py               # LangChain Tool 定义
│   ├── prompt.py                  # 提示词模板 (兜底)
│   ├── rabbitmq_worker.py         # RabbitMQ 消费者
│   └── requirements.txt           # Python 依赖
│
├── frontend/                      # Vue 3 前端
│   └── src/
│       ├── views/                 # 页面组件
│       ├── components/            # 可复用组件
│       ├── stores/                # Pinia 状态管理
│       ├── api/                   # API 接口封装
│       ├── router/                # Vue Router 路由
│       └── types/                 # TypeScript 类型
│
└── config.txt.example             # 基础设施配置模板
```

## 核心功能

### 1. 用户认证与权限

- JWT 无状态认证，token 有效期 24 小时
- 注册、登录、用户资料管理、头像上传
- 三级角色权限：ROOT（超级管理员）、ADMIN（管理员）、USER（普通用户）

### 2. 智能对话系统

- **多阶段 AI Agent 流水线**：
  1. **指代消解**：将"它"、"这个"等指代词替换为具体实体
  2. **意图路由**：判断用户意图，提取关键信息，路由到对应模块
  3. **记忆更新**：Redis 短期记忆 + 长期记忆压缩 + 关键事实提取
  4. **子 Agent 执行**：ReAct 模式选择工具，返回方法名和参数
- 对话白名单分发：AI 返回的方法名经后端白名单校验后执行

### 3. 漫剧生成（5个阶段）

1. **剧情大纲**：用户输入题材和风格，AI 生成完整大纲和角色设定
2. **分卷大纲**：两阶段生成，逐卷增量回传
3. **小节故事**：逐节生成具体故事细节
4. **人物/场景图片**：识别资产并调用 GPT Image 2 生成图片
5. **分镜脚本**：生成镜头级分镜脚本

### 4. 提示词动态管理

- 数据库存储提示词模板，支持在线编辑
- 按题材/风格匹配特定提示词，优先级：特定 > 默认 > 代码兜底

### 5. 异步任务架构

- RabbitMQ 驱动所有非对话 AI 任务
- 支持 partial/completed 消息，实现增量结果回传
- LLM 调用自动重试 + 结构化 JSON 输出自动修复

## 数据库设计

### 核心表

- **users**: 用户账户信息
- **chat_sessions**: 聊天会话
- **messages**: 会话消息
- **stories**: 漫剧主记录
- **characters**: 角色设定
- **story_volume_outlines**: 分卷大纲
- **story_volume_sections**: 小节故事
- **story_section_scripts**: 分镜脚本
- **story_assets**: 人物/场景资产
- **ai_prompts**: AI 提示词模板
- **feature_permissions**: 功能权限配置

### 故事状态流转

```
draft → generating → volume_pending → volume_section_pending
→ section_asset_pending → section_script_pending → draft
```

## API 接口

### 认证

- `POST /api/auth/register` - 注册
- `POST /api/auth/login` - 登录

### 聊天

- `POST /api/chat/start` - 创建对话
- `POST /api/chat/message` - 发送消息
- `GET /api/chat/history/{sessionId}` - 历史消息
- `GET /api/chat/sessions` - 会话列表

### 漫剧

- `POST /api/story/generate` - 生成剧情大纲
- `POST /api/story/{id}/outline/revise` - 修改大纲
- `POST /api/story/{id}/volume-outline/generate` - 生成分卷
- `POST /api/story/{id}/volume-outline/{vid}/sections/generate` - 生成小节
- `POST /api/story/{id}/volume-sections/{sid}/assets/generate` - 生成图片
- `POST /api/story/{id}/volume-sections/{sid}/script/generate` - 生成脚本

### 管理

- `GET/POST/PUT/DELETE /api/prompts` - Prompt 管理
- `GET/POST/PUT/DELETE /api/story-outline-options` - 大纲配置
- `GET/PUT /api/feature-permissions` - 功能权限

## 故障排除

1. **后端启动失败**
   - 检查 `.env` 配置是否正确
   - 确认 MySQL、Redis、RabbitMQ 已启动
2. **AI 引擎报错**
   - 检查 `python-ai/api.yml` 中的 API Key
   - 确认 `config.txt` 位于项目根目录，且连接信息和内部调用令牌与后端一致
   - 确认 RabbitMQ 连接正常
3. **故事状态变为 failed**
   - 查看 Python 控制台日志
   - 确认 API Key 有效
4. **图片无法显示**
   - 确认图片生成 API Key 有效
   - 确认两个 Python 服务使用同一个存储目录，并且该目录可读写

## 许可证

本项目采用 MIT 许可证。
