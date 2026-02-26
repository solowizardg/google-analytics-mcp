# Google Analytics MCP Server (Customized)

本项目基于 Google 官方的 [Google Analytics MCP Server](https://github.com/googleanalytics/google-analytics-mcp) 进行了定制和增强。它提供了一个本地运行的 [MCP (Model Context Protocol)](https://modelcontextprotocol.io) 服务器，允许大语言模型 (LLM) 直接与 Google Analytics API（包括 Admin API 和 Data API）进行交互。

## 🚀 核心增强特性 (Custom Features)

相比于官方原版，本项目新增了以下核心能力：

1. **HTTP 传输协议支持**
   默认的 MCP 通常仅支持 `stdio` 标准输入输出交互，本项目集成了 `uvicorn`，额外支持 **SSE (Server-Sent Events)** 和 **Streamable HTTP** 启动模式。这使得它不仅能被本地命令行客户端调用，还可以作为独立的服务供远程或基于 HTTP 的 MCP 客户端网络接入。
2. **内部平台 API Token 动态拉取**
   除了支持本地标准的 `gcloud` ADC (Application Default Credentials) 凭证外，新增了通过自定义业务参数（如 `site_id`、`tenant_id`）从第三方/内部平台 API 动态换取 GA Token 的能力。LLM 在调用工具时即可无缝完成鉴权替换。

## 🛠️ 提供的核心工具 (Tools)

大语言模型可以通过该服务器调用以下 GA 相关的 Tools：

### 账户与媒体资源信息 (Account & Property)
- `get_account_summaries`: 获取用户的 GA 账户与对应媒体资源 (Properties) 的摘要列表。
- `get_property_details`: 获取特定 GA 媒体资源的详细信息。
- `list_google_ads_links`: 列出特定媒体资源的 Google Ads 关联信息。

### 数据报告 (Core Reports)
- `run_report`: 调用 Data API 运行并获取标准的 GA 数据报告。
- `get_custom_dimensions_and_metrics`: 获取特定媒体资源中配置的自定义维度和指标。

### 实时报告 (Realtime Reports)
- `run_realtime_report`: 调用 Data API 获取当前的 GA 实时活动数据。

---

## 🔧 安装与基础配置指南

### 1. 环境依赖
请确保环境中已安装 `Python 3.10+` 以及包管理工具 `pipx`。

### 2. Google Cloud 基础配置
在 Google Cloud Console 中开启相关 API 并配置凭证：
- 启用 [Google Analytics Admin API](https://console.cloud.google.com/apis/library/analyticsadmin.googleapis.com)
- 启用 [Google Analytics Data API](https://console.cloud.google.com/apis/library/analyticsdata.googleapis.com)

通过 gcloud CLI 配置本地应用默认凭据 (ADC)，确保该账户有权限访问目标 GA 媒体资源：

```shell
gcloud auth application-default login \
  --scopes https://www.googleapis.com/auth/analytics.readonly,https://www.googleapis.com/auth/cloud-platform
```

### 3. 【进阶】配置内部平台 Token API (可选)
你不必非得硬编码或完全依赖本地 ADC 文件。可以通过环境变量配置自有的 GA Token 中转服务：

```bash
export PLATFORM_TOKEN_URL="https://platform.com/internal/ga/token"
```

当 LLM 调用数据查询工具并传入 `site_id` 和 `tenant_id` 参数时，MCP 服务器将优先请求该接口拉取 `token` 及 `refresh_token` 等信息。如果未提供这些参数或未配置该环境变量，系统将优雅降级，继续使用本地正常的 ADC 鉴权。

---

## 🚀 启动运行方式

### 模式 A: 标准输入输出 (stdio 模式)
这是官方默认模式，适用于配合 Gemini Code Assist 、 Claude Desktop 等原生支持子进程 MCP 的客户端：
```shell
# 使用 pipx 运行
pipx run analytics-mcp
```
*(在 MCP 客户端配置文件中，将 `command` 指定为 `pipx`，`args` 设为 `["run", "analytics-mcp"]`)*

### 模式 B: HTTP 服务模式 (定制功能)
你可以将本服务以后台服务的形式独立运行，供支持 HTTP / SSE 协议的 MCP 客户端调用：

```shell
# 方式 1: 以 SSE 协议启动
analytics-mcp --transport sse --host 127.0.0.1 --port 8000

# 方式 2: 以 Streamable HTTP 协议启动
analytics-mcp --transport streamable-http --host 127.0.0.1 --port 8000
```
- 可以通过指定 `--mount-path` 增加 API 路由前缀。
- 同等支持使用环境变量（如 `ANALYTICS_MCP_TRANSPORT=sse`）进行启动配置，底层统一由 `uvicorn` 提供高性能并发支撑。

---

## 💬 测试提示词 (Prompts) 参考

接入大语言模型后，你可以向 AI 提出如下自然语言问题让它干活：

- "这台 analytics-mcp 服务器都能做什么？"
- "请列出我名下名字里包含 'xyz' 的那个 GA 媒体资源的详细信息。"
- "帮我查询过去 180 天里，我的网站/APP 中最受欢迎的页面和事件是哪些？"
- "我过去 6 个月的用户中，大多数是登录用户还是新访客？"
- "这个媒体资源中设置了哪些自定义维度和自定义指标？"

## 🤝 致谢
本项目溯源于 [Google Analytics MCP](https://github.com/googleanalytics/google-analytics-mcp)，保留了对原作者与开源社区的致敬。我们在其基础上追加了传输层封装以及灵活的外部动态 Token 鉴权，使其更适合在复杂的真实企业基建中集成。
