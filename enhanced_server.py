#!/usr/bin/env python3
"""
增强的Mac屏幕共享服务器
支持完整的远程桌面功能：
1. 高质量屏幕共享和显示适配
2. 鼠标和键盘控制
3. 剪贴板同步
4. 优化的Mac Air适配
"""

from flask import Flask, render_template, request, jsonify
from flask_socketio import SocketIO, emit, disconnect
import json
import uuid
import threading
import time
import sys
import os

# 导入我们的模块
from screen_capture import ScreenCapture
from enhanced_display_adapter import EnhancedDisplayAdapter
from input_controller import InputController
from clipboard_sync import ClipboardSync, MacClipboardSync

app = Flask(__name__)
app.config['SECRET_KEY'] = 'enhanced_mac_screen_share_secret_key'
socketio = SocketIO(app, cors_allowed_origins="*", async_mode='threading')

# 全局对象
screen_capture = ScreenCapture()
display_adapter = EnhancedDisplayAdapter()
input_controller = InputController()

# 根据平台选择剪贴板同步实现
if sys.platform == 'darwin':
    clipboard_sync = MacClipboardSync(socketio)
else:
    clipboard_sync = ClipboardSync(socketio)

connected_clients = {}  # 存储连接的客户端信息

class EnhancedScreenShareServer:
    def __init__(self):
        self.is_sharing = False
        self.stats = {
            'total_clients': 0,
            'active_clients': 0,
            'frames_sent': 0,
            'input_events_processed': 0,
            'clipboard_syncs': 0,
            'start_time': None
        }
        self.performance_mode = 'balanced'  # balanced, performance, quality
    
    def start_sharing(self):
        """开始屏幕共享"""
        if not self.is_sharing:
            self.is_sharing = True
            self.stats['start_time'] = time.time()
            
            # 启动屏幕捕获
            screen_capture.add_callback(self._on_frame_captured)
            screen_capture.start_capture()
            
            # 启动输入控制
            input_controller.start_processing()
            
            # 启动剪贴板同步
            clipboard_sync.start_monitoring()
            
            print("增强屏幕共享已启动")
    
    def stop_sharing(self):
        """停止屏幕共享"""
        if self.is_sharing:
            self.is_sharing = False
            
            # 停止各个组件
            screen_capture.stop_capture()
            screen_capture.remove_callback(self._on_frame_captured)
            input_controller.stop_processing()
            clipboard_sync.stop_monitoring()
            
            print("增强屏幕共享已停止")
    
    def _on_frame_captured(self, image):
        """处理捕获的帧"""
        if not self.is_sharing or not connected_clients:
            return
        
        # 为每个客户端适配图像并发送
        for client_id, client_info in connected_clients.items():
            try:
                # 使用增强的显示适配
                adapted_image = display_adapter.adapt_image_enhanced(image, client_id)
                
                # 转换为base64
                base64_data = screen_capture.screenshot_to_base64(adapted_image)
                
                if base64_data:
                    # 发送到特定客户端
                    socketio.emit('screen_frame', {
                        'image': base64_data,
                        'timestamp': time.time(),
                        'size': adapted_image.size if adapted_image else image.size,
                        'performance_mode': self.performance_mode
                    }, room=client_info['session_id'])
                    
                    self.stats['frames_sent'] += 1
                    
            except Exception as e:
                print(f"发送帧到客户端 {client_id} 时出错: {e}")
    
    def set_performance_mode(self, mode):
        """设置性能模式"""
        if mode in ['performance', 'balanced', 'quality']:
            self.performance_mode = mode
            
            # 根据模式调整参数
            if mode == 'performance':
                screen_capture.set_frame_rate(30)
                screen_capture.set_quality(60)
            elif mode == 'balanced':
                screen_capture.set_frame_rate(15)
                screen_capture.set_quality(80)
            else:  # quality
                screen_capture.set_frame_rate(10)
                screen_capture.set_quality(95)
            
            print(f"性能模式已设置为: {mode}")
    
    def get_stats(self):
        """获取统计信息"""
        stats = self.stats.copy()
        stats['active_clients'] = len(connected_clients)
        if stats['start_time']:
            stats['uptime'] = time.time() - stats['start_time']
        return stats

server = EnhancedScreenShareServer()

@app.route('/')
def index():
    """主页"""
    return render_template('enhanced_index.html')

@app.route('/api/screen_info')
def get_screen_info():
    """获取屏幕信息"""
    info = screen_capture.get_screen_info()
    if info:
        info['input_controller_available'] = input_controller.check_accessibility_permissions()
    return jsonify(info)

@app.route('/api/stats')
def get_stats():
    """获取服务器统计信息"""
    return jsonify(server.get_stats())

@app.route('/api/settings', methods=['GET', 'POST'])
def settings():
    """设置接口"""
    if request.method == 'GET':
        return jsonify({
            'frame_rate': screen_capture.frame_rate,
            'quality': screen_capture.quality,
            'is_sharing': server.is_sharing,
            'performance_mode': server.performance_mode,
            'input_enabled': input_controller.is_processing,
            'clipboard_enabled': clipboard_sync.is_monitoring
        })
    
    elif request.method == 'POST':
        data = request.get_json()
        
        if 'frame_rate' in data:
            screen_capture.set_frame_rate(data['frame_rate'])
        
        if 'quality' in data:
            screen_capture.set_quality(data['quality'])
        
        if 'performance_mode' in data:
            server.set_performance_mode(data['performance_mode'])
        
        if 'sharing' in data:
            if data['sharing']:
                server.start_sharing()
            else:
                server.stop_sharing()
        
        return jsonify({'status': 'success'})

@socketio.on('connect')
def handle_connect():
    """客户端连接"""
    client_id = str(uuid.uuid4())
    session_id = request.sid
    
    connected_clients[client_id] = {
        'session_id': session_id,
        'connect_time': time.time(),
        'ip': request.remote_addr,
        'user_agent': request.headers.get('User-Agent', ''),
        'input_enabled': False
    }
    
    server.stats['total_clients'] += 1
    
    # 添加到剪贴板同步
    clipboard_sync.add_client(session_id)
    
    print(f"客户端连接: {client_id} ({request.remote_addr})")
    
    # 发送连接确认
    emit('connected', {
        'client_id': client_id,
        'server_info': screen_capture.get_screen_info(),
        'features': {
            'input_control': True,
            'clipboard_sync': True,
            'enhanced_display': True
        }
    })

@socketio.on('disconnect')
def handle_disconnect():
    """客户端断开连接"""
    session_id = request.sid
    
    # 查找并移除客户端
    client_id = None
    for cid, info in connected_clients.items():
        if info['session_id'] == session_id:
            client_id = cid
            break
    
    if client_id:
        del connected_clients[client_id]
        display_adapter.unregister_client(client_id)
        clipboard_sync.remove_client(session_id)
        print(f"客户端断开: {client_id}")
    
    # 如果没有客户端了，停止共享
    if not connected_clients and server.is_sharing:
        server.stop_sharing()

@socketio.on('register_display')
def handle_register_display(data):
    """注册客户端显示信息"""
    client_id = data.get('client_id')
    display_info = data.get('display_info', {})
    
    if client_id and client_id in connected_clients:
        # 从User-Agent推断设备信息
        user_agent = connected_clients[client_id]['user_agent']
        enhanced_info = display_adapter.get_display_info_from_browser(user_agent, display_info)
        
        # 注册增强的显示信息
        display_adapter.register_client(client_id, enhanced_info)
        
        # 如果是Mac Air，自动应用优化设置
        if 'Mac' in user_agent:
            display_adapter.auto_calibrate_for_client(client_id)
        
        # 设置输入控制的坐标映射
        screen_size = input_controller.get_screen_size()
        client_size = (display_info.get('width', 1920), display_info.get('height', 1080))
        input_controller.set_coordinate_mapping(client_id, client_size, screen_size)
        
        # 如果还没开始共享，现在开始
        if not server.is_sharing:
            server.start_sharing()
        
        emit('display_registered', {'status': 'success'})
    else:
        emit('display_registered', {'status': 'error', 'message': 'Invalid client ID'})

@socketio.on('mouse_event')
def handle_mouse_event(data):
    """处理鼠标事件"""
    client_id = data.get('client_id')
    if client_id not in connected_clients:
        return
    
    if not connected_clients[client_id].get('input_enabled', False):
        return
    
    event_type = data.get('type')
    x = data.get('x', 0)
    y = data.get('y', 0)
    button = data.get('button')
    delta_x = data.get('deltaX', 0)
    delta_y = data.get('deltaY', 0)
    
    input_controller.add_mouse_event(client_id, event_type, x, y, button, delta_x, delta_y)
    server.stats['input_events_processed'] += 1

@socketio.on('keyboard_event')
def handle_keyboard_event(data):
    """处理键盘事件"""
    client_id = data.get('client_id')
    if client_id not in connected_clients:
        return
    
    if not connected_clients[client_id].get('input_enabled', False):
        return
    
    event_type = data.get('type')
    key = data.get('key')
    modifiers = data.get('modifiers', [])
    
    input_controller.add_keyboard_event(client_id, event_type, key, modifiers)
    server.stats['input_events_processed'] += 1

@socketio.on('enable_input_control')
def handle_enable_input_control(data):
    """启用输入控制"""
    client_id = data.get('client_id')
    if client_id in connected_clients:
        # 检查权限
        if input_controller.check_accessibility_permissions():
            connected_clients[client_id]['input_enabled'] = True
            emit('input_control_status', {'enabled': True, 'message': '输入控制已启用'})
        else:
            emit('input_control_status', {'enabled': False, 'message': '需要辅助功能权限'})

@socketio.on('clipboard_set')
def handle_clipboard_set(data):
    """设置剪贴板内容"""
    if clipboard_sync.set_clipboard_content(data):
        server.stats['clipboard_syncs'] += 1
        emit('clipboard_status', {'status': 'success'})
    else:
        emit('clipboard_status', {'status': 'error'})

@socketio.on('clipboard_get')
def handle_clipboard_get(data):
    """获取剪贴板内容"""
    client_id = data.get('client_id')
    if client_id in connected_clients:
        clipboard_sync.sync_clipboard_with_client(connected_clients[client_id]['session_id'])

def create_enhanced_templates():
    """创建增强的HTML模板"""
    template_dir = os.path.join(os.path.dirname(__file__), 'templates')
    if not os.path.exists(template_dir):
        os.makedirs(template_dir)
    
    # 创建增强的主页模板
    enhanced_html = '''<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Mac远程桌面</title>
    <link rel="stylesheet" href="{{ url_for('static', filename='css/enhanced_style.css') }}">
    <script src="https://cdnjs.cloudflare.com/ajax/libs/socket.io/4.7.2/socket.io.js"></script>
</head>
<body>
    <div class="container">
        <header>
            <h1>Mac远程桌面</h1>
            <div class="status-bar">
                <div class="status" id="status">连接中...</div>
                <div class="input-status" id="inputStatus">输入控制: 未启用</div>
            </div>
        </header>
        
        <main>
            <div class="screen-container" id="screenContainer">
                <img id="screen" alt="远程屏幕" />
                <div class="loading" id="loading">正在连接...</div>
                <div class="input-overlay" id="inputOverlay"></div>
            </div>
            
            <div class="controls">
                <div class="control-group">
                    <label>显示模式:</label>
                    <select id="fitMode">
                        <option value="contain">完整显示</option>
                        <option value="cover">填满屏幕</option>
                        <option value="fill">拉伸填充</option>
                    </select>
                </div>
                
                <div class="control-group">
                    <label>性能模式:</label>
                    <select id="performanceMode">
                        <option value="balanced">平衡</option>
                        <option value="performance">性能优先</option>
                        <option value="quality">质量优先</option>
                    </select>
                </div>
                
                <div class="control-group">
                    <button id="inputControlBtn">启用输入控制</button>
                    <button id="clipboardBtn">同步剪贴板</button>
                    <button id="screenshotBtn">截图</button>
                    <button id="fullscreenBtn">全屏</button>
                </div>
            </div>
            
            <div class="info">
                <div class="info-item">
                    <span>分辨率:</span>
                    <span id="resolution">-</span>
                </div>
                <div class="info-item">
                    <span>延迟:</span>
                    <span id="latency">-</span>
                </div>
                <div class="info-item">
                    <span>帧率:</span>
                    <span id="fps">-</span>
                </div>
                <div class="info-item">
                    <span>输入事件:</span>
                    <span id="inputEvents">0</span>
                </div>
            </div>
        </main>
    </div>
    
    <script src="{{ url_for('static', filename='js/enhanced_client.js') }}"></script>
</body>
</html>'''
    
    with open(os.path.join(template_dir, 'enhanced_index.html'), 'w', encoding='utf-8') as f:
        f.write(enhanced_html)

if __name__ == '__main__':
    # 创建模板文件
    create_enhanced_templates()
    
    print("增强Mac远程桌面服务器启动中...")
    print("功能特性:")
    print("- 高质量屏幕共享")
    print("- 鼠标键盘控制")
    print("- 剪贴板同步")
    print("- Mac Air显示优化")
    print("访问地址: http://localhost:12000")
    print("按 Ctrl+C 停止服务器")
    
    # 检查输入控制权限
    if not input_controller.check_accessibility_permissions():
        print("\n⚠️  警告: 需要辅助功能权限才能使用输入控制功能")
        input_controller.request_accessibility_permissions()
    
    try:
        socketio.run(app, host='0.0.0.0', port=12000, debug=False)
    except KeyboardInterrupt:
        print("\n正在停止服务器...")
        server.stop_sharing()
        print("服务器已停止")