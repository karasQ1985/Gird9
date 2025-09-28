#!/usr/bin/env python
# -*- coding: utf-8 -*-

import sys
from PySide6.QtCore import Qt, QObject, Signal
from PySide6.QtGui import QPainterPath, QPen, QColor


class PressureSupport:
    """Wacom压感支持类"""
    
    def __init__(self):
        # 压感配置
        self.min_pressure = 0.0
        self.max_pressure = 1.0
        self.min_line_width = 1.0
        self.max_line_width = 20.0
        self.pressure_sensitivity = 1.5  # 灵敏度因子
        self.curve_type = "cubic"  # 曲线类型：linear, quadratic, cubic, sqrt, custom
        
        # 支持的设备类型
        self.supported_devices = self._detect_supported_devices()
        
        # 是否启用压感
        self.enabled = len(self.supported_devices) > 0
    
    def _detect_supported_devices(self):
        """检测支持的压感设备"""
        # 简单实现：尝试检测常见的压感设备类型
        # 在实际应用中，可能需要使用更复杂的检测方法
        supported = []
        
        # 检查系统类型
        if sys.platform == 'win32':
            supported.append('wacom_windows')
        elif sys.platform == 'darwin':
            supported.append('wacom_macos')
        elif sys.platform == 'linux':
            supported.append('wacom_linux')
        
        # 注意：这个方法只是简单的平台检测，不是真正的设备检测
        # 在实际应用中，可能需要使用系统API来检测是否存在压感设备
        
        return supported
    
    def set_enabled(self, enabled):
        """启用或禁用压感支持"""
        self.enabled = enabled and len(self.supported_devices) > 0
    
    def get_line_width_for_pressure(self, base_width, pressure):
        """根据压力值计算线条宽度"""
        if not self.enabled:
            return base_width
        
        # 确保压力值在有效范围内
        pressure = max(self.min_pressure, min(self.max_pressure, pressure))
        
        # 计算压力比例
        pressure_ratio = (pressure - self.min_pressure) / (self.max_pressure - self.min_pressure)
        
        # 根据曲线类型应用不同的响应函数
        adjusted_pressure = self._apply_pressure_curve(pressure_ratio)
        
        # 计算线条宽度范围
        width_range = self.max_line_width - self.min_line_width
        
        # 计算最终线条宽度
        # 这里结合了基础宽度和压力调整的宽度，确保即使在最小压力下也有一定宽度
        final_width = base_width * 0.5 + (base_width * 0.5 + width_range * adjusted_pressure)
        
        # 确保最终宽度在有效范围内
        final_width = max(self.min_line_width, min(self.max_line_width, final_width))
        
        return final_width
    
    def _apply_pressure_curve(self, pressure_ratio):
        """根据选择的曲线类型应用压力响应曲线"""
        if self.curve_type == "linear":
            # 线性响应
            return pressure_ratio
        elif self.curve_type == "quadratic":
            # 二次方响应
            return pressure_ratio ** self.pressure_sensitivity
        elif self.curve_type == "cubic":
            # 三次方响应
            return pressure_ratio ** self.pressure_sensitivity
        elif self.curve_type == "sqrt":
            # 平方根响应
            return pressure_ratio ** (1.0 / self.pressure_sensitivity)
        else:
            # 自定义或默认使用三次方响应
            return pressure_ratio ** self.pressure_sensitivity
    
    def set_pressure_sensitivity(self, sensitivity):
        """设置压感灵敏度"""
        # 灵敏度范围：0.1 - 3.0
        self.pressure_sensitivity = max(0.1, min(3.0, sensitivity))
    
    def set_min_line_width(self, width):
        """设置最小线条宽度"""
        self.min_line_width = max(0.1, width)
        if self.max_line_width < self.min_line_width:
            self.max_line_width = self.min_line_width
    
    def set_max_line_width(self, width):
        """设置最大线条宽度"""
        self.max_line_width = max(0.1, width)
        if self.min_line_width > self.max_line_width:
            self.min_line_width = self.max_line_width
    
    def set_curve_type(self, curve_type):
        """设置压感曲线类型"""
        valid_types = ["linear", "quadratic", "cubic", "sqrt", "custom"]
        if curve_type in valid_types:
            self.curve_type = curve_type
        else:
            self.curve_type = "cubic"  # 默认使用三次方
    
    def get_pressure_from_event(self, event):
        """从事件中获取压力值"""
        # 尝试从不同类型的事件中获取压力信息
        # 在实际应用中，需要根据PySide的API和设备的实际行为进行调整
        
        # 默认返回适中的压力值，而不是最大值
        default_pressure = 0.5
        
        try:
            # 检查是否有压力属性 (支持Wacom设备)
            if hasattr(event, 'pressure'):
                if callable(event.pressure):
                    pressure = event.pressure()
                else:
                    pressure = event.pressure
                
                # 确保返回的值在有效范围内
                if isinstance(pressure, (int, float)) and 0 <= pressure <= 1:
                    return pressure
            
            # 检查是否有tabletEvent相关属性
            if hasattr(event, 'tabletEvent'):
                tablet_event = event.tabletEvent
                if hasattr(tablet_event, 'pressure'):
                    if callable(tablet_event.pressure):
                        pressure = tablet_event.pressure()
                    else:
                        pressure = tablet_event.pressure
                    
                    if isinstance(pressure, (int, float)) and 0 <= pressure <= 1:
                        return pressure
            
            # 尝试从触摸事件中获取压力
            if hasattr(event, 'touchPoints'):
                for point in event.touchPoints():
                    if hasattr(point, 'pressure'):
                        if callable(point.pressure):
                            pressure = point.pressure()
                        else:
                            pressure = point.pressure
                        
                        if isinstance(pressure, (int, float)) and 0 <= pressure <= 1:
                            return pressure
            
            # 对于鼠标事件，尝试使用其他属性来模拟压力（如速度）
            # 这是一种降级方案，当没有真正的压感设备时使用
            if hasattr(event, 'source') and event.source() == Qt.MouseEventNotSynthesized:
                # 鼠标事件，返回适中的压力值
                return default_pressure
        except Exception as e:
            # 如果无法获取压力值，记录错误并返回默认值
            print(f"Error getting pressure from event: {e}")
            pass
        
        # 无法获取有效压力值时返回默认值
        return default_pressure
    
    def create_pen_with_pressure(self, color, base_width, pressure):
        """创建带有压感的画笔"""
        # 计算压力调整后的线条宽度
        adjusted_width = self.get_line_width_for_pressure(base_width, pressure)
        
        # 创建画笔
        pen = QPen(color, adjusted_width, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin)
        
        return pen