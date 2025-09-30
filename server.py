#!/usr/bin/env python3
"""
Mac屏幕共享服务器
主要功能：
1. 提供Web界面
2. 处理WebSocket连接
3. 实时传输屏幕数据
4. 管理客户端连接
"""

from flask import Flask, render_template, request, jsonify
from flask_socketio import SocketIO, emit, disconnect
import json
import uuid
import threading
import time
from screen_capture import ScreenCapture
from display_adapter import DisplayAdapter

app = Flask(__name__)
app.config['SECRET_KEY'] = 'mac_screen_share_secret_key'
socketio = SocketIO(app, cors_allowed_origins="*", async_mode='threading')

# 全局对象
screen_capture = ScreenCapture()
display_adapter = DisplayAdapter()
connected_clients = {}  # 存储连接的客户端信息

class ScreenShareServer:
    def __init__(self):
        self.is_sharing = False
        self.stats = {
            'total_clients': 0,
            'active_clients': 0,
            'frames_sent': 0,
            'start_time': None
        }
    
    def start_sharing(self):
        """开始屏幕共享"""
        if not self.is_sharing:
            self.is_sharing = True
            self.stats['start_time'] = time.time()
            screen_capture.add_callback(self._on_frame_captured)
            screen_capture.start_capture()
            print("屏幕共享已启动")
    
    def stop_sharing(self):
        """停止屏幕共享"""
        if self.is_sharing:
            self.is_sharing = False
            screen_capture.stop_capture()
            screen_capture.remove_callback(self._on_frame_captured)
            print("屏幕共享已停止")
    
    def _on_frame_captured(self, image):
        """处理捕获的帧"""
        if not self.is_sharing or not connected_clients:
            return
        
        # 为每个客户端适配图像并发送
        for client_id, client_info in connected_clients.items():
            try:
                # 适配图像到客户端显示器
                adapted_image = display_adapter.adapt_image(image, client_id)
                
                # 转换为base64
                base64_data = screen_capture.screenshot_to_base64(adapted_image)
                
                if base64_data:
                    # 发送到特定客户端
                    socketio.emit('screen_frame', {
                        'image': base64_data,
                        'timestamp': time.time(),
                        'size': adapted_image.size if adapted_image else image.size
                    }, room=client_info['session_id'])
                    
                    self.stats['frames_sent'] += 1
                    
            except Exception as e:
                print(f"发送帧到客户端 {client_id} 时出错: {e}")
    
    def get_stats(self):
        """获取统计信息"""
        stats = self.stats.copy()
        stats['active_clients'] = len(connected_clients)
        if stats['start_time']:
            stats['uptime'] = time.time() - stats['start_time']
        return stats

server = ScreenShareServer()

@app.route('/')
def index():
    """主页"""
    return render_template('index.html')

@app.route('/api/screen_info')
def get_screen_info():
    """获取屏幕信息"""
    info = screen_capture.get_screen_info()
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
            'is_sharing': server.is_sharing
        })
    
    elif request.method == 'POST':
        data = request.get_json()
        
        if 'frame_rate' in data:
            screen_capture.set_frame_rate(data['frame_rate'])
        
        if 'quality' in data:
            screen_capture.set_quality(data['quality'])
        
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
        'ip': request.remote_addr
    }
    
    server.stats['total_clients'] += 1
    
    print(f"客户端连接: {client_id} ({request.remote_addr})")
    
    # 发送连接确认
    emit('connected', {
        'client_id': client_id,
        'server_info': screen_capture.get_screen_info()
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
        display_adapter.register_client(client_id, display_info)
        
        # 如果还没开始共享，现在开始
        if not server.is_sharing:
            server.start_sharing()
        
        emit('display_registered', {'status': 'success'})
    else:
        emit('display_registered', {'status': 'error', 'message': 'Invalid client ID'})

@socketio.on('update_settings')
def handle_update_settings(data):
    """更新客户端设置"""
    client_id = data.get('client_id')
    settings = data.get('settings', {})
    
    if client_id and client_id in connected_clients:
        # 更新适配模式
        if 'fit_mode' in settings:
            display_adapter.update_client_fit_mode(client_id, settings['fit_mode'])
        
        emit('settings_updated', {'status': 'success'})
    else:
        emit('settings_updated', {'status': 'error', 'message': 'Invalid client ID'})

@socketio.on('request_screenshot')
def handle_request_screenshot(data):
    """请求单次截图"""
    client_id = data.get('client_id')
    
    if client_id and client_id in connected_clients:
        screenshot = screen_capture.capture_screen()
        if screenshot:
            adapted_image = display_adapter.adapt_image(screenshot, client_id)
            base64_data = screen_capture.screenshot_to_base64(adapted_image)
            
            if base64_data:
                emit('screenshot', {
                    'image': base64_data,
                    'timestamp': time.time(),
                    'size': adapted_image.size if adapted_image else screenshot.size
                })

def create_templates():
    """创建HTML模板"""
    import os
    
    template_dir = os.path.join(os.path.dirname(__file__), 'templates')
    if not os.path.exists(template_dir):
        os.makedirs(template_dir)
    
    # 创建主页模板
    index_html = '''<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Mac屏幕共享</title>
    <link rel="stylesheet" href="{{ url_for('static', filename='css/style.css') }}">
    <script src="https://cdnjs.cloudflare.com/ajax/libs/socket.io/4.7.2/socket.io.js"></script>
</head>
<body>
    <div class="container">
        <header>
            <h1>Mac屏幕共享</h1>
            <div class="status" id="status">连接中...</div>
        </header>
        
        <main>
            <div class="screen-container">
                <img id="screen" alt="共享屏幕" />
                <div class="loading" id="loading">正在加载...</div>
            </div>
            
            <div class="controls">
                <div class="control-group">
                    <label>适配模式:</label>
                    <select id="fitMode">
                        <option value="contain">完整显示</option>
                        <option value="cover">填满屏幕</option>
                        <option value="fill">拉伸填充</option>
                    </select>
                </div>
                
                <div class="control-group">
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
            </div>
        </main>
    </div>
    
    <script src="{{ url_for('static', filename='js/client.js') }}"></script>
</body>
</html>'''
    
    with open(os.path.join(template_dir, 'index.html'), 'w', encoding='utf-8') as f:
        f.write(index_html)

if __name__ == '__main__':
    # 创建模板文件
    create_templates()
    
    print("Mac屏幕共享服务器启动中...")
    print("访问地址: http://localhost:12000")
    print("按 Ctrl+C 停止服务器")
    
    try:
        socketio.run(app, host='0.0.0.0', port=12000, debug=False)
    except KeyboardInterrupt:
        print("\n正在停止服务器...")
        server.stop_sharing()
        print("服务器已停止")