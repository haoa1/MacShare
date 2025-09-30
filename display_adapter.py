#!/usr/bin/env python3
"""
显示适配模块
根据接收端显示器分辨率自动调整图像尺寸
"""

from PIL import Image
import math

class DisplayAdapter:
    def __init__(self):
        self.client_displays = {}  # 存储客户端显示信息
        
    def register_client(self, client_id, display_info):
        """注册客户端显示信息"""
        self.client_displays[client_id] = {
            'width': display_info.get('width', 1920),
            'height': display_info.get('height', 1080),
            'pixel_ratio': display_info.get('pixel_ratio', 1.0),
            'fit_mode': display_info.get('fit_mode', 'contain')  # contain, cover, fill
        }
        print(f"客户端 {client_id} 显示信息已注册: {self.client_displays[client_id]}")
    
    def unregister_client(self, client_id):
        """注销客户端"""
        if client_id in self.client_displays:
            del self.client_displays[client_id]
            print(f"客户端 {client_id} 已注销")
    
    def get_optimal_size(self, source_width, source_height, client_id):
        """获取最优显示尺寸"""
        if client_id not in self.client_displays:
            # 如果客户端未注册，返回默认尺寸
            return self._calculate_size(source_width, source_height, 1920, 1080, 'contain')
        
        client_info = self.client_displays[client_id]
        target_width = int(client_info['width'] * client_info['pixel_ratio'])
        target_height = int(client_info['height'] * client_info['pixel_ratio'])
        fit_mode = client_info['fit_mode']
        
        return self._calculate_size(source_width, source_height, target_width, target_height, fit_mode)
    
    def _calculate_size(self, source_width, source_height, target_width, target_height, fit_mode):
        """计算适配后的尺寸"""
        source_ratio = source_width / source_height
        target_ratio = target_width / target_height
        
        if fit_mode == 'contain':
            # 保持宽高比，完整显示图像
            if source_ratio > target_ratio:
                # 源图像更宽，以宽度为准
                new_width = target_width
                new_height = int(target_width / source_ratio)
            else:
                # 源图像更高，以高度为准
                new_height = target_height
                new_width = int(target_height * source_ratio)
                
        elif fit_mode == 'cover':
            # 保持宽高比，填满显示区域（可能裁剪）
            if source_ratio > target_ratio:
                # 源图像更宽，以高度为准
                new_height = target_height
                new_width = int(target_height * source_ratio)
            else:
                # 源图像更高，以宽度为准
                new_width = target_width
                new_height = int(target_width / source_ratio)
                
        else:  # fill
            # 拉伸填满，不保持宽高比
            new_width = target_width
            new_height = target_height
        
        return new_width, new_height
    
    def adapt_image(self, image, client_id):
        """适配图像到客户端显示器"""
        if not image:
            return None
            
        try:
            source_width, source_height = image.size
            target_width, target_height = self.get_optimal_size(
                source_width, source_height, client_id
            )
            
            # 如果尺寸相同，直接返回
            if source_width == target_width and source_height == target_height:
                return image
            
            # 调整图像尺寸
            resized_image = image.resize(
                (target_width, target_height), 
                Image.Resampling.LANCZOS
            )
            
            return resized_image
            
        except Exception as e:
            print(f"图像适配错误: {e}")
            return image
    
    def get_client_info(self, client_id):
        """获取客户端信息"""
        return self.client_displays.get(client_id, None)
    
    def get_all_clients(self):
        """获取所有客户端信息"""
        return self.client_displays.copy()
    
    def update_client_fit_mode(self, client_id, fit_mode):
        """更新客户端适配模式"""
        if client_id in self.client_displays:
            if fit_mode in ['contain', 'cover', 'fill']:
                self.client_displays[client_id]['fit_mode'] = fit_mode
                print(f"客户端 {client_id} 适配模式更新为: {fit_mode}")
                return True
        return False
    
    def calculate_bandwidth_usage(self, image_size, quality, fps):
        """估算带宽使用量"""
        # 估算JPEG压缩后的大小（粗略计算）
        pixels = image_size[0] * image_size[1]
        
        # 根据质量估算压缩比
        if quality >= 90:
            compression_ratio = 0.1
        elif quality >= 80:
            compression_ratio = 0.05
        elif quality >= 70:
            compression_ratio = 0.03
        elif quality >= 60:
            compression_ratio = 0.02
        else:
            compression_ratio = 0.015
        
        # 估算每帧大小（字节）
        frame_size = pixels * 3 * compression_ratio  # RGB 3字节/像素
        
        # 计算每秒带宽（bps）
        bandwidth_bps = frame_size * fps * 8
        
        # 转换为更友好的单位
        if bandwidth_bps > 1024 * 1024:
            return f"{bandwidth_bps / (1024 * 1024):.2f} Mbps"
        elif bandwidth_bps > 1024:
            return f"{bandwidth_bps / 1024:.2f} Kbps"
        else:
            return f"{bandwidth_bps:.0f} bps"

# 测试代码
if __name__ == "__main__":
    from PIL import Image
    
    adapter = DisplayAdapter()
    
    # 模拟客户端注册
    adapter.register_client("client1", {
        'width': 1920,
        'height': 1080,
        'pixel_ratio': 1.0,
        'fit_mode': 'contain'
    })
    
    adapter.register_client("client2", {
        'width': 1366,
        'height': 768,
        'pixel_ratio': 1.0,
        'fit_mode': 'cover'
    })
    
    # 测试尺寸计算
    print("客户端1最优尺寸:", adapter.get_optimal_size(2560, 1440, "client1"))
    print("客户端2最优尺寸:", adapter.get_optimal_size(2560, 1440, "client2"))
    
    # 测试带宽计算
    print("带宽使用量:", adapter.calculate_bandwidth_usage((1920, 1080), 80, 10))
    
    # 创建测试图像
    test_image = Image.new('RGB', (2560, 1440), color='red')
    adapted_image = adapter.adapt_image(test_image, "client1")
    print(f"原始图像: {test_image.size}, 适配后: {adapted_image.size}")
    
    print("所有客户端:", adapter.get_all_clients())