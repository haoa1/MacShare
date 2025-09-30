#!/usr/bin/env python3
"""
增强的显示适配模块
支持精确的色彩空间转换和分辨率适配
"""

from PIL import Image, ImageEnhance, ImageOps
import colorsys
import math

class EnhancedDisplayAdapter:
    def __init__(self):
        self.client_displays = {}
        self.color_profiles = {
            'sRGB': {'gamma': 2.2, 'white_point': (0.3127, 0.3290)},
            'P3': {'gamma': 2.2, 'white_point': (0.3127, 0.3290)},
            'Rec2020': {'gamma': 2.4, 'white_point': (0.3127, 0.3290)}
        }
    
    def register_client(self, client_id, display_info):
        """注册客户端显示信息"""
        self.client_displays[client_id] = {
            'width': display_info.get('width', 1920),
            'height': display_info.get('height', 1080),
            'pixel_ratio': display_info.get('pixel_ratio', 1.0),
            'color_space': display_info.get('color_space', 'sRGB'),
            'brightness': display_info.get('brightness', 1.0),
            'contrast': display_info.get('contrast', 1.0),
            'saturation': display_info.get('saturation', 1.0),
            'gamma': display_info.get('gamma', 2.2),
            'fit_mode': display_info.get('fit_mode', 'contain'),
            'scaling_quality': display_info.get('scaling_quality', 'high'),
            'color_temperature': display_info.get('color_temperature', 6500)  # K
        }
        print(f"客户端 {client_id} 增强显示信息已注册: {self.client_displays[client_id]}")
    
    def adapt_image_enhanced(self, image, client_id):
        """增强的图像适配"""
        if not image or client_id not in self.client_displays:
            return image
        
        client_info = self.client_displays[client_id]
        
        try:
            # 1. 尺寸适配
            adapted_image = self._resize_with_quality(image, client_id)
            
            # 2. 色彩空间转换
            adapted_image = self._convert_color_space(adapted_image, client_info)
            
            # 3. 色彩调整
            adapted_image = self._adjust_colors(adapted_image, client_info)
            
            # 4. 伽马校正
            adapted_image = self._apply_gamma_correction(adapted_image, client_info)
            
            # 5. 色温调整
            adapted_image = self._adjust_color_temperature(adapted_image, client_info)
            
            return adapted_image
            
        except Exception as e:
            print(f"增强图像适配错误: {e}")
            return image
    
    def _resize_with_quality(self, image, client_id):
        """高质量图像缩放"""
        client_info = self.client_displays[client_id]
        source_width, source_height = image.size
        
        target_width = int(client_info['width'] * client_info['pixel_ratio'])
        target_height = int(client_info['height'] * client_info['pixel_ratio'])
        
        if source_width == target_width and source_height == target_height:
            return image
        
        # 选择重采样算法
        scaling_quality = client_info.get('scaling_quality', 'high')
        if scaling_quality == 'high':
            resample = Image.Resampling.LANCZOS
        elif scaling_quality == 'medium':
            resample = Image.Resampling.BILINEAR
        else:
            resample = Image.Resampling.NEAREST
        
        # 计算目标尺寸
        fit_mode = client_info['fit_mode']
        new_width, new_height = self._calculate_size(
            source_width, source_height, target_width, target_height, fit_mode
        )
        
        # 如果需要填满屏幕但保持比例，先缩放再裁剪
        if fit_mode == 'cover':
            # 先缩放到能覆盖目标区域的最小尺寸
            scale_x = target_width / source_width
            scale_y = target_height / source_height
            scale = max(scale_x, scale_y)
            
            temp_width = int(source_width * scale)
            temp_height = int(source_height * scale)
            
            resized = image.resize((temp_width, temp_height), resample)
            
            # 然后居中裁剪
            left = (temp_width - target_width) // 2
            top = (temp_height - target_height) // 2
            right = left + target_width
            bottom = top + target_height
            
            return resized.crop((left, top, right, bottom))
        else:
            return image.resize((new_width, new_height), resample)
    
    def _calculate_size(self, source_width, source_height, target_width, target_height, fit_mode):
        """计算适配后的尺寸"""
        source_ratio = source_width / source_height
        target_ratio = target_width / target_height
        
        if fit_mode == 'contain':
            if source_ratio > target_ratio:
                new_width = target_width
                new_height = int(target_width / source_ratio)
            else:
                new_height = target_height
                new_width = int(target_height * source_ratio)
        elif fit_mode == 'fill':
            new_width = target_width
            new_height = target_height
        else:  # cover
            new_width = target_width
            new_height = target_height
        
        return new_width, new_height
    
    def _convert_color_space(self, image, client_info):
        """色彩空间转换"""
        target_color_space = client_info.get('color_space', 'sRGB')
        
        # 简化的色彩空间转换
        if target_color_space == 'P3':
            # P3色域更广，增强饱和度
            enhancer = ImageEnhance.Color(image)
            return enhancer.enhance(1.1)
        elif target_color_space == 'Rec2020':
            # Rec2020色域最广，进一步增强
            enhancer = ImageEnhance.Color(image)
            return enhancer.enhance(1.2)
        
        return image
    
    def _adjust_colors(self, image, client_info):
        """色彩调整"""
        # 亮度调整
        brightness = client_info.get('brightness', 1.0)
        if brightness != 1.0:
            enhancer = ImageEnhance.Brightness(image)
            image = enhancer.enhance(brightness)
        
        # 对比度调整
        contrast = client_info.get('contrast', 1.0)
        if contrast != 1.0:
            enhancer = ImageEnhance.Contrast(image)
            image = enhancer.enhance(contrast)
        
        # 饱和度调整
        saturation = client_info.get('saturation', 1.0)
        if saturation != 1.0:
            enhancer = ImageEnhance.Color(image)
            image = enhancer.enhance(saturation)
        
        return image
    
    def _apply_gamma_correction(self, image, client_info):
        """伽马校正"""
        gamma = client_info.get('gamma', 2.2)
        if gamma == 2.2:  # 标准伽马，无需调整
            return image
        
        # 创建伽马校正查找表
        gamma_correction = 1.0 / gamma
        lut = []
        for i in range(256):
            lut.append(int(255 * (i / 255.0) ** gamma_correction))
        
        # 应用查找表
        return image.point(lut * 3)  # RGB三个通道
    
    def _adjust_color_temperature(self, image, client_info):
        """色温调整"""
        color_temp = client_info.get('color_temperature', 6500)
        if color_temp == 6500:  # 标准色温，无需调整
            return image
        
        # 计算色温调整系数
        if color_temp < 6500:  # 暖色调
            red_factor = 1.0
            blue_factor = color_temp / 6500.0
        else:  # 冷色调
            red_factor = 6500.0 / color_temp
            blue_factor = 1.0
        
        # 分离RGB通道
        if image.mode != 'RGB':
            image = image.convert('RGB')
        
        r, g, b = image.split()
        
        # 调整红色和蓝色通道
        r = r.point(lambda x: min(255, int(x * red_factor)))
        b = b.point(lambda x: min(255, int(x * blue_factor)))
        
        return Image.merge('RGB', (r, g, b))
    
    def get_optimal_settings_for_mac_air(self):
        """获取Mac Air的最优显示设置"""
        return {
            'color_space': 'P3',  # Mac Air支持P3色域
            'brightness': 1.0,
            'contrast': 1.05,     # 略微增强对比度
            'saturation': 1.02,   # 略微增强饱和度
            'gamma': 2.2,
            'color_temperature': 6500,
            'scaling_quality': 'high',
            'fit_mode': 'contain'
        }
    
    def auto_calibrate_for_client(self, client_id, reference_image=None):
        """为客户端自动校准显示设置"""
        if client_id not in self.client_displays:
            return False
        
        # 基于Mac Air的特性设置最优参数
        optimal_settings = self.get_optimal_settings_for_mac_air()
        
        # 更新客户端设置
        self.client_displays[client_id].update(optimal_settings)
        
        print(f"已为客户端 {client_id} 应用Mac Air优化设置")
        return True
    
    def get_display_info_from_browser(self, user_agent, screen_info):
        """从浏览器信息推断显示特性"""
        display_info = {
            'width': screen_info.get('width', 1920),
            'height': screen_info.get('height', 1080),
            'pixel_ratio': screen_info.get('pixel_ratio', 1.0)
        }
        
        # 检测Mac设备
        if 'Mac' in user_agent:
            if 'MacBook Air' in user_agent or screen_info.get('width') == 1440:
                # Mac Air 13寸通常是1440x900
                display_info.update(self.get_optimal_settings_for_mac_air())
            else:
                # 其他Mac设备
                display_info.update({
                    'color_space': 'P3',
                    'brightness': 1.0,
                    'contrast': 1.0,
                    'saturation': 1.0,
                    'gamma': 2.2,
                    'color_temperature': 6500
                })
        
        return display_info

# 测试代码
if __name__ == "__main__":
    adapter = EnhancedDisplayAdapter()
    
    # 模拟Mac Air客户端
    mac_air_info = {
        'width': 1440,
        'height': 900,
        'pixel_ratio': 2.0,
        'color_space': 'P3',
        'user_agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36'
    }
    
    adapter.register_client("mac_air", mac_air_info)
    adapter.auto_calibrate_for_client("mac_air")
    
    print("Mac Air显示适配器已配置完成")