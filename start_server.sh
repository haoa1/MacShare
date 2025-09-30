#!/bin/bash

# Mac远程桌面服务器启动脚本

echo "🖥️  Mac远程桌面服务器启动脚本"
echo "=================================="

# 检查Python版本
if ! command -v python3 &> /dev/null; then
    echo "❌ 错误: 未找到Python3，请先安装Python3"
    exit 1
fi

echo "✅ Python3已安装: $(python3 --version)"

# 检查依赖
echo "📦 检查依赖包..."
if ! python3 -c "import flask, flask_socketio, PIL, mss" 2>/dev/null; then
    echo "⚠️  缺少依赖包，正在安装..."
    pip3 install -r requirements.txt
    if [ $? -ne 0 ]; then
        echo "❌ 依赖安装失败，请手动运行: pip3 install -r requirements.txt"
        exit 1
    fi
fi

echo "✅ 依赖包检查完成"

# 检查权限
echo "🔐 检查系统权限..."
python3 -c "
import sys
try:
    from input_controller import InputController
    controller = InputController()
    if hasattr(controller, 'check_accessibility_permissions'):
        if not controller.check_accessibility_permissions():
            print('⚠️  警告: 需要辅助功能权限才能使用输入控制')
            print('   请前往: 系统偏好设置 > 安全性与隐私 > 隐私 > 辅助功能')
            print('   添加并勾选Terminal或Python应用')
        else:
            print('✅ 辅助功能权限已授予')
    else:
        print('ℹ️  跳过权限检查（非macOS系统）')
except Exception as e:
    print(f'⚠️  权限检查失败: {e}')
"

# 获取本机IP地址
echo "🌐 获取网络信息..."
if command -v ifconfig &> /dev/null; then
    LOCAL_IP=$(ifconfig | grep -E "inet.*broadcast" | awk '{print $2}' | head -1)
elif command -v ip &> /dev/null; then
    LOCAL_IP=$(ip route get 1 | awk '{print $7}' | head -1)
else
    LOCAL_IP="localhost"
fi

echo "📍 本机IP地址: $LOCAL_IP"

# 检查端口是否被占用
echo "🔍 检查端口12000..."
if lsof -i :12000 >/dev/null 2>&1; then
    echo "⚠️  端口12000已被占用，正在尝试终止..."
    lsof -ti :12000 | xargs kill -9 2>/dev/null
    sleep 2
fi

echo "✅ 端口12000可用"

# 显示连接信息
echo ""
echo "🚀 启动服务器..."
echo "=================================="
echo "📱 Mac Air连接地址:"
echo "   http://$LOCAL_IP:12000"
echo "   http://localhost:12000 (本机)"
echo ""
echo "💡 使用提示:"
echo "   - 确保两台Mac在同一网络中"
echo "   - 在Mac Air的浏览器中访问上述地址"
echo "   - 首次使用需要授予系统权限"
echo "   - 按Ctrl+C停止服务器"
echo ""
echo "🔧 功能特性:"
echo "   ✅ 高质量屏幕共享"
echo "   ✅ 鼠标键盘控制"
echo "   ✅ 剪贴板同步"
echo "   ✅ Mac Air显示优化"
echo ""
echo "=================================="

# 启动服务器
python3 enhanced_server.py