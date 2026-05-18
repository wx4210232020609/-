FROM python:3.12-slim

WORKDIR /app

# 安装系统依赖
RUN apt-get update && apt-get install -y --no-install-recommends \
    default-mysql-client \
    && rm -rf /var/lib/apt/lists/*

# 安装 Python 依赖
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt gunicorn

# 复制项目代码
COPY . .

# 创建必要的目录
RUN mkdir -p static/uploads logs

EXPOSE 5000

# 生产环境用 gunicorn 启动
CMD ["gunicorn", "wsgi:app", "-w", "4", "-b", "0.0.0.0:5000", \
     "--access-logfile", "logs/access.log", \
     "--error-logfile", "logs/error.log", \
     "--timeout", "120"]
