#!/usr/bin/env python3
"""
屏幕捕获模块
支持macOS屏幕截图和实时捕获
"""

import io
import base64
import time
import threading
import math
from PIL import Image
import platform
import mss

class ScreenCapture:
    def __init__(self):
        self.is_capturing = False
        self.capture_thread = None
        self.frame_rate = 10  # 每秒帧数
        self.quality = 80     # JPEG质量 (1-100)
        self.callbacks = []   # 回调函数列表
        
    def add_callback(self, callback):
        """添加帧回调函数"""
        self.callbacks.append(callback)
        
    def remove_callback(self, callback):
        """移除帧回调函数"""
        if callback in self.callbacks:
            self.callbacks.remove(callback)
    
    def capture_screen(self):
        """捕获屏幕截图"""
        try:
            # 使用mss进行跨平台屏幕捕获
            with mss.mss() as sct:
                # 捕获主显示器
                monitor = sct.monitors[1]  # monitors[0]是所有显示器的组合
                screenshot = sct.grab(monitor)
                
                # 转换为PIL Image
                img = Image.frombytes("RGB", screenshot.size, screenshot.bgra, "raw", "BGRX")
                return img
        except Exception as e:
            # 如果无法捕获屏幕（如无显示器环境），创建一个模拟图像
            print(f"屏幕捕获错误: {e}")
            return self._create_demo_image()
    
    def screenshot_to_base64(self, image, target_size=None):
        """将PIL图像转换为base64编码的JPEG"""
        if image is None:
            return None
            
        try:
            # 如果指定了目标尺寸，则调整图像大小
            if target_size:
                image = image.resize(target_size, Image.Resampling.LANCZOS)
            
            # 转换为JPEG格式
            buffer = io.BytesIO()
            image.save(buffer, format='JPEG', quality=self.quality, optimize=True)
            buffer.seek(0)
            
            # 编码为base64
            img_base64 = base64.b64encode(buffer.getvalue()).decode('utf-8')
            return f"data:image/jpeg;base64,{img_base64}"
            
        except Exception as e:
            print(f"图像编码错误: {e}")
            return None
    
    def get_screen_info(self):
        """获取屏幕信息"""
        try:
            screenshot = self.capture_screen()
            if screenshot:
                return {
                    'width': screenshot.width,
                    'height': screenshot.height,
                    'system': platform.system()
                }
        except Exception as e:
            print(f"获取屏幕信息错误: {e}")
        return None
    
    def _capture_loop(self):
        """捕获循环"""
        frame_interval = 1.0 / self.frame_rate
        
        while self.is_capturing:
            start_time = time.time()
            
            # 捕获屏幕
            screenshot = self.capture_screen()
            if screenshot:
                # 调用所有回调函数
                for callback in self.callbacks:
                    try:
                        callback(screenshot)
                    except Exception as e:
                        print(f"回调函数错误: {e}")
            
            # 控制帧率
            elapsed = time.time() - start_time
            sleep_time = max(0, frame_interval - elapsed)
            time.sleep(sleep_time)
    
    def start_capture(self):
        """开始屏幕捕获"""
        if not self.is_capturing:
            self.is_capturing = True
            self.capture_thread = threading.Thread(target=self._capture_loop, daemon=True)
            self.capture_thread.start()
            print(f"开始屏幕捕获，帧率: {self.frame_rate} FPS")
    
    def stop_capture(self):
        """停止屏幕捕获"""
        if self.is_capturing:
            self.is_capturing = False
            if self.capture_thread:
                self.capture_thread.join(timeout=2)
            print("屏幕捕获已停止")
    
    def set_frame_rate(self, fps):
        """设置帧率"""
        self.frame_rate = max(1, min(30, fps))  # 限制在1-30 FPS之间
        print(f"帧率设置为: {self.frame_rate} FPS")
    
    def set_quality(self, quality):
        """设置JPEG质量"""
        self.quality = max(10, min(100, quality))  # 限制在10-100之间
        print(f"图像质量设置为: {self.quality}")
    
    def _create_demo_image(self):
        """创建演示图像（用于无显示器环境）"""
        import random
        from PIL import ImageDraw, ImageFont
        
        # 创建1920x1080的图像
        width, height = 1920, 1080
        image = Image.new('RGB', (width, height), color=(30, 30, 30))
        draw = ImageDraw.Draw(image)
        
        # 绘制标题
        try:
            # 尝试使用默认字体
            font_large = ImageFont.load_default()
            font_small = ImageFont.load_default()
        except:
            font_large = None
            font_small = None
        
        # 绘制标题文字
        title = "Mac Screen Share - Demo Mode"
        subtitle = f"Time: {time.strftime('%Y-%m-%d %H:%M:%S')}"
        
        # 计算文字位置
        if font_large:
            title_bbox = draw.textbbox((0, 0), title, font=font_large)
            title_width = title_bbox[2] - title_bbox[0]
            title_height = title_bbox[3] - title_bbox[1]
        else:
            title_width, title_height = 400, 30
        
        title_x = (width - title_width) // 2
        title_y = height // 2 - 100
        
        # 绘制文字
        draw.text((title_x, title_y), title, fill=(255, 255, 255), font=font_large)
        draw.text((title_x, title_y + 50), subtitle, fill=(200, 200, 200), font=font_small)
        
        # 绘制一些动态元素
        current_time = time.time()
        for i in range(10):
            x = int((width * 0.1) + (width * 0.8) * ((current_time + i) % 10) / 10)
            y = int(height * 0.7 + 50 * math.sin((current_time + i) * 0.5))
            color = (
                int(128 + 127 * math.sin(current_time + i)),
                int(128 + 127 * math.sin(current_time + i + 2)),
                int(128 + 127 * math.sin(current_time + i + 4))
            )
            draw.ellipse([x-10, y-10, x+10, y+10], fill=color)
        
        # 绘制网格
        grid_size = 50
        for x in range(0, width, grid_size):
            draw.line([(x, 0), (x, height)], fill=(50, 50, 50), width=1)
        for y in range(0, height, grid_size):
            draw.line([(0, y), (width, y)], fill=(50, 50, 50), width=1)
        
        return image

# 测试代码
if __name__ == "__main__":
    def test_callback(image):
        print(f"捕获到图像: {image.width}x{image.height}")
    
    capture = ScreenCapture()
    capture.add_callback(test_callback)
    
    print("屏幕信息:", capture.get_screen_info())
    
    # 测试单次截图
    screenshot = capture.capture_screen()
    if screenshot:
        base64_data = capture.screenshot_to_base64(screenshot, (800, 600))
        print(f"Base64数据长度: {len(base64_data) if base64_data else 0}")
    
    # 测试实时捕获
    print("开始5秒实时捕获测试...")
    capture.start_capture()
    time.sleep(5)
    capture.stop_capture()