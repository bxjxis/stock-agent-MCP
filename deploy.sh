#!/bin/bash
# 在腾讯云服务器上执行，部署投研 MCP Server
# 用法：bash deploy.sh

set -e

echo "=== 1. 安装 Python 环境 ==="
sudo apt-get update -q
sudo apt-get install -y python3 python3-pip python3-venv

echo "=== 2. 创建虚拟环境（隔离 Node.js/OpenClaw 环境）==="
cd ~
python3 -m venv mcp-env
source mcp-env/bin/activate

echo "=== 3. 拉取代码 ==="
if [ -d "stock-agent-MCP" ]; then
  cd stock-agent-MCP && git pull
else
  git clone https://github.com/bxjxis/stock-agent-MCP.git
  cd stock-agent-MCP
fi

echo "=== 4. 安装依赖 ==="
pip install -r requirements.txt -q

echo "=== 5. 写入环境变量（首次执行需要填写）==="
if [ ! -f ".env" ]; then
  cp .env.example .env
  echo ""
  echo "请编辑 .env 填入你的 API key："
  echo "  nano .env"
  echo ""
  echo "填完后运行：bash deploy.sh"
  exit 0
fi

echo "=== 6. 注册 systemd 服务（开机自启）==="
VENV_PATH="$HOME/mcp-env"
APP_PATH="$HOME/stock-agent-MCP"

sudo tee /etc/systemd/system/mcp-server.service > /dev/null <<EOF
[Unit]
Description=Investment Research MCP Server
After=network.target

[Service]
Type=simple
User=$USER
WorkingDirectory=$APP_PATH
EnvironmentFile=$APP_PATH/.env
ExecStart=$VENV_PATH/bin/python server.py
Restart=on-failure
RestartSec=5

[Install]
WantedBy=multi-user.target
EOF

sudo systemctl daemon-reload
sudo systemctl enable mcp-server
sudo systemctl restart mcp-server

echo ""
echo "=== 部署完成 ==="
echo "MCP Server 运行在：http://127.0.0.1:8000/sse"
echo "状态检查：sudo systemctl status mcp-server"
echo "查看日志：sudo journalctl -u mcp-server -f"
