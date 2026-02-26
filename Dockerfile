# 使用 Python 3.12 作为基础镜像（支持 3.10+）
FROM python:3.12-slim

# 设置工作目录
WORKDIR /app

# 安装系统依赖（用于构建 Python 包）
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

# 设置 pip 环境变量以提高网络稳定性
ENV PIP_DEFAULT_TIMEOUT=200
ENV PIP_RETRIES=10
# 使用阿里云 PyPI 镜像源
ENV PIP_INDEX_URL=https://mirrors.aliyun.com/pypi/simple/
ENV PIP_TRUSTED_HOST=mirrors.aliyun.com

# 先升级 pip 和构建工具（使用阿里云镜像源）
RUN pip install --no-cache-dir --index-url https://mirrors.aliyun.com/pypi/simple/ \
    --trusted-host mirrors.aliyun.com --upgrade pip setuptools wheel

# 复制项目文件（需要同时复制源代码和配置文件才能正确安装）
COPY pyproject.toml README.md LICENSE ./
COPY analytics_mcp/ ./analytics_mcp/

# 先单独安装依赖项，然后再安装项目本身（使用阿里云镜像源）
# 这样可以更好地处理网络问题和依赖解析
RUN pip install --no-cache-dir --index-url https://mirrors.aliyun.com/pypi/simple/ \
    --trusted-host mirrors.aliyun.com .

# 设置环境变量（可通过 docker run -e 覆盖）
ENV PYTHONUNBUFFERED=1

# 暴露端口（用于 HTTP 传输模式）
EXPOSE 8000

# 设置入口点
ENTRYPOINT ["analytics-mcp"]

# 默认命令（使用 stdio 传输）
CMD []
