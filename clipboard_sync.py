#!/usr/bin/env python3
"""
剪贴板同步模块
在两台Mac之间同步剪贴板内容
"""

import time
import threading
import hashlib
import base64
from io import BytesIO

try:
    import pyperclip
    PYPERCLIP_AVAILABLE = True
except ImportError:
    PYPERCLIP_AVAILABLE = False
    print("pyperclip不可用，剪贴板功能将受限")

try:
    from PIL import Image
    PIL_AVAILABLE = True
except ImportError:
    PIL_AVAILABLE = False

class ClipboardSync:
    def __init__(self, socketio=None):
        self.socketio = socketio
        self.is_monitoring = False
        self.monitor_thread = None
        self.last_content_hash = None
        self.last_sync_time = 0
        self.sync_interval = 0.5  # 检查间隔（秒）
        self.clients = set()
        
        # 支持的剪贴板内容类型
        self.supported_types = ['text', 'image', 'file']
    
    def add_client(self, client_id):
        """添加客户端"""
        self.clients.add(client_id)
        print(f"剪贴板同步客户端已添加: {client_id}")
    
    def remove_client(self, client_id):
        """移除客户端"""
        self.clients.discard(client_id)
        print(f"剪贴板同步客户端已移除: {client_id}")
    
    def start_monitoring(self):
        """开始监控剪贴板变化"""
        if not PYPERCLIP_AVAILABLE:
            print("pyperclip不可用，无法启动剪贴板监控")
            return False
        
        if not self.is_monitoring:
            self.is_monitoring = True
            self.monitor_thread = threading.Thread(target=self._monitor_clipboard, daemon=True)
            self.monitor_thread.start()
            print("剪贴板监控已启动")
            return True
        return False
    
    def stop_monitoring(self):
        """停止监控剪贴板变化"""
        if self.is_monitoring:
            self.is_monitoring = False
            if self.monitor_thread:
                self.monitor_thread.join(timeout=2)
            print("剪贴板监控已停止")
    
    def _monitor_clipboard(self):
        """监控剪贴板变化的主循环"""
        while self.is_monitoring:
            try:
                current_content = self._get_clipboard_content()
                if current_content:
                    content_hash = self._calculate_hash(current_content)
                    
                    # 检查内容是否发生变化
                    if content_hash != self.last_content_hash:
                        self.last_content_hash = content_hash
                        self.last_sync_time = time.time()
                        
                        # 广播到所有客户端
                        self._broadcast_clipboard_content(current_content)
                
                time.sleep(self.sync_interval)
                
            except Exception as e:
                print(f"剪贴板监控错误: {e}")
                time.sleep(1)
    
    def _get_clipboard_content(self):
        """获取剪贴板内容"""
        try:
            # 尝试获取文本内容
            text_content = pyperclip.paste()
            if text_content:
                return {
                    'type': 'text',
                    'content': text_content,
                    'timestamp': time.time()
                }
            
            # TODO: 添加图像和文件支持
            # 这需要更复杂的系统API调用
            
        except Exception as e:
            print(f"获取剪贴板内容错误: {e}")
        
        return None
    
    def _calculate_hash(self, content):
        """计算内容哈希"""
        if content['type'] == 'text':
            return hashlib.md5(content['content'].encode('utf-8')).hexdigest()
        elif content['type'] == 'image':
            return hashlib.md5(content['content']).hexdigest()
        return None
    
    def _broadcast_clipboard_content(self, content):
        """广播剪贴板内容到所有客户端"""
        if not self.socketio or not self.clients:
            return
        
        try:
            # 准备发送的数据
            data = {
                'type': content['type'],
                'timestamp': content['timestamp']
            }
            
            if content['type'] == 'text':
                data['content'] = content['content']
            elif content['type'] == 'image':
                # 将图像编码为base64
                data['content'] = base64.b64encode(content['content']).decode('utf-8')
            
            # 发送到所有客户端
            for client_id in self.clients:
                self.socketio.emit('clipboard_update', data, room=client_id)
            
            print(f"剪贴板内容已同步到 {len(self.clients)} 个客户端")
            
        except Exception as e:
            print(f"广播剪贴板内容错误: {e}")
    
    def set_clipboard_content(self, content_data):
        """设置剪贴板内容（来自远程客户端）"""
        try:
            content_type = content_data.get('type')
            
            if content_type == 'text':
                text_content = content_data.get('content', '')
                if text_content and PYPERCLIP_AVAILABLE:
                    pyperclip.copy(text_content)
                    print(f"已设置剪贴板文本内容: {text_content[:50]}...")
                    
                    # 更新本地哈希，避免重复同步
                    self.last_content_hash = hashlib.md5(text_content.encode('utf-8')).hexdigest()
                    self.last_sync_time = time.time()
                    
            elif content_type == 'image':
                # TODO: 实现图像剪贴板设置
                print("图像剪贴板同步暂未实现")
                
            return True
            
        except Exception as e:
            print(f"设置剪贴板内容错误: {e}")
            return False
    
    def get_clipboard_history(self, limit=10):
        """获取剪贴板历史（简化版本）"""
        # 这里可以实现剪贴板历史记录功能
        # 目前只返回当前内容
        current = self._get_clipboard_content()
        return [current] if current else []
    
    def clear_clipboard(self):
        """清空剪贴板"""
        try:
            if PYPERCLIP_AVAILABLE:
                pyperclip.copy('')
                self.last_content_hash = None
                print("剪贴板已清空")
                return True
        except Exception as e:
            print(f"清空剪贴板错误: {e}")
        return False
    
    def sync_clipboard_with_client(self, client_id):
        """与特定客户端同步剪贴板"""
        if not self.socketio:
            return False
        
        try:
            current_content = self._get_clipboard_content()
            if current_content:
                data = {
                    'type': current_content['type'],
                    'content': current_content['content'],
                    'timestamp': current_content['timestamp']
                }
                
                self.socketio.emit('clipboard_sync', data, room=client_id)
                print(f"已与客户端 {client_id} 同步剪贴板")
                return True
                
        except Exception as e:
            print(f"同步剪贴板错误: {e}")
        
        return False

# macOS特定的剪贴板功能
class MacClipboardSync(ClipboardSync):
    """macOS特定的剪贴板同步实现"""
    
    def __init__(self, socketio=None):
        super().__init__(socketio)
        self.pasteboard_types = ['public.utf8-plain-text', 'public.png', 'public.file-url']
    
    def _get_clipboard_content_macos(self):
        """使用macOS API获取剪贴板内容"""
        try:
            import AppKit
            pasteboard = AppKit.NSPasteboard.generalPasteboard()
            
            # 检查文本内容
            if pasteboard.availableTypeFromArray_(['public.utf8-plain-text']):
                text = pasteboard.stringForType_('public.utf8-plain-text')
                if text:
                    return {
                        'type': 'text',
                        'content': text,
                        'timestamp': time.time()
                    }
            
            # 检查图像内容
            if pasteboard.availableTypeFromArray_(['public.png', 'public.tiff']):
                image_data = pasteboard.dataForType_('public.png')
                if image_data:
                    return {
                        'type': 'image',
                        'content': bytes(image_data),
                        'timestamp': time.time()
                    }
            
            # 检查文件URL
            if pasteboard.availableTypeFromArray_(['public.file-url']):
                file_urls = pasteboard.propertyListForType_('public.file-url')
                if file_urls:
                    return {
                        'type': 'file',
                        'content': file_urls,
                        'timestamp': time.time()
                    }
                    
        except ImportError:
            # 如果AppKit不可用，回退到基础实现
            return super()._get_clipboard_content()
        except Exception as e:
            print(f"macOS剪贴板获取错误: {e}")
        
        return None

# 测试代码
if __name__ == "__main__":
    import sys
    
    # 检查是否在macOS上运行
    if sys.platform == 'darwin':
        clipboard_sync = MacClipboardSync()
    else:
        clipboard_sync = ClipboardSync()
    
    # 测试基本功能
    if clipboard_sync.start_monitoring():
        print("剪贴板监控测试开始...")
        print("请复制一些文本到剪贴板进行测试")
        
        try:
            time.sleep(10)  # 运行10秒
        except KeyboardInterrupt:
            pass
        
        clipboard_sync.stop_monitoring()
        print("剪贴板监控测试结束")