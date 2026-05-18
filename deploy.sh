#!/bin/bash
# 全国特色菜菜谱小程序 - 一键部署脚本
# 适用于 Ubuntu 20.04+ / CentOS 7+

set -e

echo "=== 全国特色菜菜谱 - 部署脚本 ==="

# ---------- 配置区域 (按需修改) ----------
DB_PASSWORD="your_mysql_password"
DOMAIN="your-domain.com"  # 没有域名则填服务器IP
# ----------------------------------------

# 1. 安装系统依赖
echo "[1/6] 安装系统依赖..."
if command -v apt &>/dev/null; then
    sudo apt update
    sudo apt install -y python3 python3-pip python3-venv nginx mysql-server
elif command -v yum &>/dev/null; then
    sudo yum install -y python3 python3-pip nginx mysql-server
    sudo systemctl start mysqld
fi

# 2. 创建 MySQL 数据库
echo "[2/6] 配置数据库..."
sudo mysql -e "CREATE DATABASE IF NOT EXISTS recipe_app CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;"
sudo mysql -e "CREATE USER IF NOT EXISTS 'recipe_user'@'localhost' IDENTIFIED BY '${DB_PASSWORD}';"
sudo mysql -e "GRANT ALL PRIVILEGES ON recipe_app.* TO 'recipe_user'@'localhost'; FLUSH PRIVILEGES;"

# 3. 创建项目目录和虚拟环境
echo "[3/6] 部署应用代码..."
PROJECT_DIR=/opt/recipe-app
sudo mkdir -p $PROJECT_DIR
sudo cp -r ./* $PROJECT_DIR/
sudo chown -R $USER:$USER $PROJECT_DIR

cd $PROJECT_DIR
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
pip install gunicorn

# 4. 写入生产配置
echo "[4/6] 配置环境变量..."
cat > .env << EOF
SECRET_KEY=$(python3 -c "import secrets; print(secrets.token_hex(32))")
DATABASE_URL=mysql+pymysql://recipe_user:${DB_PASSWORD}@localhost:3306/recipe_app?charset=utf8mb4
WECHAT_APPID=your_appid
WECHAT_SECRET=your_secret
JWT_SECRET=$(python3 -c "import secrets; print(secrets.token_hex(32))")
EOF

# 5. 初始化数据
echo "[5/6] 初始化数据库..."
export $(cat .env | xargs)
python data/seed_data.py

# 6. 配置 systemd 服务
echo "[6/6] 配置后台服务..."
sudo tee /etc/systemd/system/recipe-app.service > /dev/null << SERVICE
[Unit]
Description=Recipe App
After=network.target mysql.service

[Service]
User=$USER
WorkingDirectory=$PROJECT_DIR
EnvironmentFile=$PROJECT_DIR/.env
ExecStart=$PROJECT_DIR/venv/bin/gunicorn -w 4 -b 127.0.0.1:8000 wsgi:app
Restart=always

[Install]
WantedBy=multi-user.target
SERVICE

# 7. 配置 Nginx
sudo tee /etc/nginx/sites-available/recipe-app > /dev/null << NGINX
server {
    listen 80;
    server_name ${DOMAIN};

    client_max_body_size 16M;

    location /static/ {
        alias $PROJECT_DIR/static/;
    }

    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host \$host;
        proxy_set_header X-Real-IP \$remote_addr;
        proxy_set_header X-Forwarded-For \$proxy_add_x_forwarded_for;
    }
}
NGINX

sudo ln -sf /etc/nginx/sites-available/recipe-app /etc/nginx/sites-enabled/
sudo rm -f /etc/nginx/sites-enabled/default
sudo nginx -t && sudo systemctl reload nginx

sudo systemctl daemon-reload
sudo systemctl enable recipe-app
sudo systemctl start recipe-app

echo ""
echo "====================================="
echo "  部署完成!"
echo "  API: http://${DOMAIN}/api/v1/"
echo "  后台: http://${DOMAIN}/admin/login"
echo "  账号: admin / admin123"
echo "====================================="
