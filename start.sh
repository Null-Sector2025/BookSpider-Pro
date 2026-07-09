#!/bin/bash
# BookSpider-Pro 一键启动脚本 | GitHub Null-Sector2025
echo "====================================="
echo "        BookSpider-Pro 启动器"
echo "GitHub: https://github.com/Null-Sector2025/BookSpider-Pro"
echo "====================================="
# 自动安装依赖
if command -v pip3 &> /dev/null;then
    pip3 install -r requirements.txt
else
    pip install -r requirements.txt
fi
# 安装tmux后台保活
if ! command -v tmux &> /dev/null;then
    echo "正在安装tmux后台工具..."
    if command -v apt &> /dev/null;then
        apt install tmux -y
    elif command -v pkg &> /dev/null;then
        pkg install tmux -y
    fi
fi
# 清理旧会话
tmux kill-session -t bookspider 2>/dev/null
# 创建后台会话运行Web服务
tmux new -d -s bookspider
tmux send-keys -t bookspider "python3 app.py || python app.py" Enter
echo ""
echo "✅ Web服务后台启动成功！"
echo "本地访问地址：http://127.0.0.1:8080"
echo "SSH服务器远程转发命令：ssh -L 8080:127.0.0.1:8080 用户名@服务器IP"
echo "查看实时运行日志：tmux a -t bookspider"
echo ""
