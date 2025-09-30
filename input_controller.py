#!/usr/bin/env python3
"""
输入控制模块
处理鼠标和键盘事件的捕获和模拟
"""

import time
import threading
from queue import Queue
import subprocess
import json

try:
    # macOS特定的输入控制
    import Quartz
    from Quartz import CGEventCreateMouseEvent, CGEventPost, CGEventCreateKeyboardEvent
    from Quartz import kCGEventMouseMoved, kCGEventLeftMouseDown, kCGEventLeftMouseUp
    from Quartz import kCGEventRightMouseDown, kCGEventRightMouseUp, kCGEventScrollWheel
    from Quartz import kCGEventKeyDown, kCGEventKeyUp, kCGHIDEventTap
    MACOS_AVAILABLE = True
except ImportError:
    MACOS_AVAILABLE = False
    print("macOS Quartz框架不可用，将使用跨平台替代方案")

try:
    # 跨平台输入控制
    import pyautogui
    pyautogui.FAILSAFE = False  # 禁用安全模式
    PYAUTOGUI_AVAILABLE = True
except ImportError:
    PYAUTOGUI_AVAILABLE = False

class InputController:
    def __init__(self):
        self.event_queue = Queue()
        self.is_processing = False
        self.processing_thread = None
        self.coordinate_mapping = {}
        self.last_mouse_pos = (0, 0)
        
        # 键盘映射表
        self.key_mapping = {
            'Backspace': 'backspace',
            'Tab': 'tab',
            'Enter': 'enter',
            'Shift': 'shift',
            'Control': 'ctrl',
            'Alt': 'alt',
            'Meta': 'cmd',  # Mac的Command键
            'Escape': 'esc',
            'Space': 'space',
            'ArrowLeft': 'left',
            'ArrowUp': 'up',
            'ArrowRight': 'right',
            'ArrowDown': 'down',
            'Delete': 'delete',
            'Home': 'home',
            'End': 'end',
            'PageUp': 'pageup',
            'PageDown': 'pagedown',
        }
    
    def start_processing(self):
        """开始处理输入事件"""
        if not self.is_processing:
            self.is_processing = True
            self.processing_thread = threading.Thread(target=self._process_events, daemon=True)
            self.processing_thread.start()
            print("输入事件处理已启动")
    
    def stop_processing(self):
        """停止处理输入事件"""
        if self.is_processing:
            self.is_processing = False
            if self.processing_thread:
                self.processing_thread.join(timeout=2)
            print("输入事件处理已停止")
    
    def set_coordinate_mapping(self, client_id, source_size, target_size):
        """设置坐标映射"""
        source_width, source_height = source_size
        target_width, target_height = target_size
        
        self.coordinate_mapping[client_id] = {
            'scale_x': target_width / source_width,
            'scale_y': target_height / source_height,
            'source_size': source_size,
            'target_size': target_size
        }
        print(f"客户端 {client_id} 坐标映射已设置: {source_size} -> {target_size}")
    
    def _map_coordinates(self, client_id, x, y):
        """映射坐标"""
        if client_id not in self.coordinate_mapping:
            return x, y
        
        mapping = self.coordinate_mapping[client_id]
        mapped_x = int(x * mapping['scale_x'])
        mapped_y = int(y * mapping['scale_y'])
        
        return mapped_x, mapped_y
    
    def add_mouse_event(self, client_id, event_type, x, y, button=None, delta_x=0, delta_y=0):
        """添加鼠标事件到队列"""
        event = {
            'type': 'mouse',
            'client_id': client_id,
            'event_type': event_type,
            'x': x,
            'y': y,
            'button': button,
            'delta_x': delta_x,
            'delta_y': delta_y,
            'timestamp': time.time()
        }
        self.event_queue.put(event)
    
    def add_keyboard_event(self, client_id, event_type, key, modifiers=None):
        """添加键盘事件到队列"""
        event = {
            'type': 'keyboard',
            'client_id': client_id,
            'event_type': event_type,
            'key': key,
            'modifiers': modifiers or [],
            'timestamp': time.time()
        }
        self.event_queue.put(event)
    
    def _process_events(self):
        """处理事件队列"""
        while self.is_processing:
            try:
                if not self.event_queue.empty():
                    event = self.event_queue.get(timeout=0.1)
                    self._execute_event(event)
                else:
                    time.sleep(0.001)  # 短暂休眠避免CPU占用过高
            except Exception as e:
                print(f"处理输入事件错误: {e}")
    
    def _execute_event(self, event):
        """执行具体的输入事件"""
        try:
            if event['type'] == 'mouse':
                self._execute_mouse_event(event)
            elif event['type'] == 'keyboard':
                self._execute_keyboard_event(event)
        except Exception as e:
            print(f"执行输入事件错误: {e}")
    
    def _execute_mouse_event(self, event):
        """执行鼠标事件"""
        client_id = event['client_id']
        event_type = event['event_type']
        x, y = self._map_coordinates(client_id, event['x'], event['y'])
        
        if MACOS_AVAILABLE:
            self._execute_mouse_event_macos(event_type, x, y, event)
        elif PYAUTOGUI_AVAILABLE:
            self._execute_mouse_event_pyautogui(event_type, x, y, event)
        else:
            print(f"无法执行鼠标事件: {event_type}")
    
    def _execute_mouse_event_macos(self, event_type, x, y, event):
        """使用macOS Quartz执行鼠标事件"""
        point = Quartz.CGPointMake(x, y)
        
        if event_type == 'mousemove':
            mouse_event = CGEventCreateMouseEvent(None, kCGEventMouseMoved, point, 0)
            CGEventPost(kCGHIDEventTap, mouse_event)
            self.last_mouse_pos = (x, y)
            
        elif event_type == 'mousedown':
            button = event.get('button', 'left')
            if button == 'left':
                mouse_event = CGEventCreateMouseEvent(None, kCGEventLeftMouseDown, point, 0)
            elif button == 'right':
                mouse_event = CGEventCreateMouseEvent(None, kCGEventRightMouseDown, point, 0)
            CGEventPost(kCGHIDEventTap, mouse_event)
            
        elif event_type == 'mouseup':
            button = event.get('button', 'left')
            if button == 'left':
                mouse_event = CGEventCreateMouseEvent(None, kCGEventLeftMouseUp, point, 0)
            elif button == 'right':
                mouse_event = CGEventCreateMouseEvent(None, kCGEventRightMouseUp, point, 0)
            CGEventPost(kCGHIDEventTap, mouse_event)
            
        elif event_type == 'scroll':
            delta_y = event.get('delta_y', 0)
            scroll_event = Quartz.CGEventCreateScrollWheelEvent(None, 0, 1, delta_y)
            CGEventPost(kCGHIDEventTap, scroll_event)
    
    def _execute_mouse_event_pyautogui(self, event_type, x, y, event):
        """使用PyAutoGUI执行鼠标事件"""
        if event_type == 'mousemove':
            pyautogui.moveTo(x, y)
            self.last_mouse_pos = (x, y)
            
        elif event_type == 'mousedown':
            button = event.get('button', 'left')
            pyautogui.mouseDown(x, y, button=button)
            
        elif event_type == 'mouseup':
            button = event.get('button', 'left')
            pyautogui.mouseUp(x, y, button=button)
            
        elif event_type == 'click':
            button = event.get('button', 'left')
            pyautogui.click(x, y, button=button)
            
        elif event_type == 'scroll':
            delta_y = event.get('delta_y', 0)
            pyautogui.scroll(int(delta_y), x=x, y=y)
    
    def _execute_keyboard_event(self, event):
        """执行键盘事件"""
        event_type = event['event_type']
        key = event['key']
        modifiers = event.get('modifiers', [])
        
        if PYAUTOGUI_AVAILABLE:
            self._execute_keyboard_event_pyautogui(event_type, key, modifiers)
        else:
            print(f"无法执行键盘事件: {event_type} {key}")
    
    def _execute_keyboard_event_pyautogui(self, event_type, key, modifiers):
        """使用PyAutoGUI执行键盘事件"""
        # 映射键名
        mapped_key = self.key_mapping.get(key, key.lower())
        
        if event_type == 'keydown':
            if modifiers:
                # 处理组合键
                modifier_keys = [self.key_mapping.get(mod, mod.lower()) for mod in modifiers]
                pyautogui.hotkey(*modifier_keys, mapped_key)
            else:
                pyautogui.keyDown(mapped_key)
                
        elif event_type == 'keyup':
            if not modifiers:  # 只有在没有修饰键时才释放
                pyautogui.keyUp(mapped_key)
                
        elif event_type == 'keypress':
            if modifiers:
                modifier_keys = [self.key_mapping.get(mod, mod.lower()) for mod in modifiers]
                pyautogui.hotkey(*modifier_keys, mapped_key)
            else:
                pyautogui.press(mapped_key)
    
    def simulate_typing(self, text, interval=0.01):
        """模拟打字"""
        if PYAUTOGUI_AVAILABLE:
            pyautogui.typewrite(text, interval=interval)
        else:
            print(f"无法模拟打字: {text}")
    
    def get_screen_size(self):
        """获取屏幕尺寸"""
        if PYAUTOGUI_AVAILABLE:
            return pyautogui.size()
        else:
            return (1920, 1080)  # 默认尺寸
    
    def check_accessibility_permissions(self):
        """检查辅助功能权限（macOS）"""
        try:
            # 尝试创建一个测试事件
            point = Quartz.CGPointMake(0, 0)
            test_event = CGEventCreateMouseEvent(None, kCGEventMouseMoved, point, 0)
            if test_event:
                return True
        except:
            pass
        return False
    
    def request_accessibility_permissions(self):
        """请求辅助功能权限"""
        print("需要辅助功能权限才能控制鼠标和键盘")
        print("请前往 系统偏好设置 > 安全性与隐私 > 隐私 > 辅助功能")
        print("添加并勾选此应用程序")
        
        # 尝试打开系统偏好设置
        try:
            subprocess.run(['open', 'x-apple.systempreferences:com.apple.preference.security?Privacy_Accessibility'])
        except:
            pass

# 测试代码
if __name__ == "__main__":
    controller = InputController()
    
    # 检查权限
    if MACOS_AVAILABLE:
        if not controller.check_accessibility_permissions():
            controller.request_accessibility_permissions()
        else:
            print("辅助功能权限已授予")
    
    # 测试基本功能
    controller.start_processing()
    
    # 设置坐标映射
    controller.set_coordinate_mapping("test", (1920, 1080), (1440, 900))
    
    # 模拟一些事件
    controller.add_mouse_event("test", "mousemove", 100, 100)
    time.sleep(0.1)
    controller.add_mouse_event("test", "click", 100, 100, "left")
    
    time.sleep(1)
    controller.stop_processing()