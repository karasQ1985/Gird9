# -*- coding: utf-8 -*-

from PySide6.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, 
                            QLabel, QSlider, QPushButton, QWidget,
                            QDoubleSpinBox, QComboBox, QFormLayout)
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QPainter, QPainterPath, QPen, QColor


class PressureSettingsDialog(QDialog):
    """压感设置对话框，用于自定义压感曲线和相关参数"""
    
    # 信号：压感设置已更改
    pressure_settings_changed = Signal(float, float, float, str)
    
    def __init__(self, parent=None, current_sensitivity=1.5, 
                min_width=1.0, max_width=20.0, curve_type="cubic"):
        super().__init__(parent)
        
        # 设置窗口属性
        self.setWindowTitle("压感设置")
        self.resize(500, 400)
        
        # 保存当前设置
        self.current_sensitivity = current_sensitivity
        self.min_width = min_width
        self.max_width = max_width
        self.curve_type = curve_type
        
        # 创建UI
        self._init_ui()
        
    def _init_ui(self):
        """初始化用户界面"""
        # 主布局
        main_layout = QVBoxLayout(self)
        
        # 表单布局用于设置项
        form_layout = QFormLayout()
        
        # 压感灵敏度设置
        self.sensitivity_label = QLabel("压感灵敏度:")
        self.sensitivity_slider = QSlider(Qt.Horizontal)
        self.sensitivity_slider.setMinimum(1)
        self.sensitivity_slider.setMaximum(30)
        self.sensitivity_slider.setValue(int(self.current_sensitivity * 10))
        self.sensitivity_slider.setTickPosition(QSlider.TicksBelow)
        self.sensitivity_slider.setTickInterval(5)
        
        self.sensitivity_spinbox = QDoubleSpinBox()
        self.sensitivity_spinbox.setMinimum(0.1)
        self.sensitivity_spinbox.setMaximum(3.0)
        self.sensitivity_spinbox.setSingleStep(0.1)
        self.sensitivity_spinbox.setValue(self.current_sensitivity)
        
        # 连接灵敏度滑块和自旋框
        self.sensitivity_slider.valueChanged.connect(
            lambda value: self.sensitivity_spinbox.setValue(value / 10.0))
        self.sensitivity_spinbox.valueChanged.connect(
            lambda value: self.sensitivity_slider.setValue(int(value * 10)))
        
        sensitivity_layout = QHBoxLayout()
        sensitivity_layout.addWidget(self.sensitivity_slider, 1)
        sensitivity_layout.addWidget(self.sensitivity_spinbox, 0)
        
        form_layout.addRow(self.sensitivity_label, sensitivity_layout)
        
        # 最小线宽设置
        self.min_width_label = QLabel("最小线宽 (px):")
        self.min_width_spinbox = QDoubleSpinBox()
        self.min_width_spinbox.setMinimum(0.1)
        self.min_width_spinbox.setMaximum(50.0)
        self.min_width_spinbox.setSingleStep(0.5)
        self.min_width_spinbox.setValue(self.min_width)
        
        form_layout.addRow(self.min_width_label, self.min_width_spinbox)
        
        # 最大线宽设置
        self.max_width_label = QLabel("最大线宽 (px):")
        self.max_width_spinbox = QDoubleSpinBox()
        self.max_width_spinbox.setMinimum(0.1)
        self.max_width_spinbox.setMaximum(50.0)
        self.max_width_spinbox.setSingleStep(0.5)
        self.max_width_spinbox.setValue(self.max_width)
        
        form_layout.addRow(self.max_width_label, self.max_width_spinbox)
        
        # 确保最大线宽不小于最小线宽
        self.min_width_spinbox.valueChanged.connect(self._update_max_width_minimum)
        self.max_width_spinbox.valueChanged.connect(self._update_min_width_maximum)
        
        # 压感曲线类型
        self.curve_type_label = QLabel("压感曲线类型:")
        self.curve_type_combo = QComboBox()
        self.curve_type_combo.addItems(["线性", "二次方", "三次方", "平方根", "自定义"])
        
        # 设置当前曲线类型
        curve_type_map = {
            "linear": 0,  # 线性
            "quadratic": 1,  # 二次方
            "cubic": 2,  # 三次方
            "sqrt": 3,  # 平方根
            "custom": 4  # 自定义
        }
        
        if self.curve_type in curve_type_map:
            self.curve_type_combo.setCurrentIndex(curve_type_map[self.curve_type])
        
        form_layout.addRow(self.curve_type_label, self.curve_type_combo)
        
        # 添加表单布局到主布局
        main_layout.addLayout(form_layout)
        
        # 创建预览区域
        self.preview_widget = PressureCurvePreview(self)
        self.preview_widget.setMinimumHeight(150)
        main_layout.addWidget(QLabel("压感曲线预览:"))
        main_layout.addWidget(self.preview_widget)
        
        # 连接预览更新
        self.sensitivity_slider.valueChanged.connect(self._update_preview)
        self.curve_type_combo.currentIndexChanged.connect(self._update_preview)
        
        # 按钮布局
        button_layout = QHBoxLayout()
        
        # 重置按钮
        self.reset_button = QPushButton("重置")
        self.reset_button.clicked.connect(self._reset_settings)
        
        # 应用按钮
        self.apply_button = QPushButton("应用")
        self.apply_button.clicked.connect(self._apply_settings)
        
        # 取消按钮
        self.cancel_button = QPushButton("取消")
        self.cancel_button.clicked.connect(self.reject)
        
        # 添加按钮到布局
        button_layout.addWidget(self.reset_button)
        button_layout.addStretch(1)
        button_layout.addWidget(self.apply_button)
        button_layout.addWidget(self.cancel_button)
        
        # 添加按钮布局到主布局
        main_layout.addLayout(button_layout)
        
        # 初始更新预览
        self._update_preview()
    
    def _update_max_width_minimum(self):
        """更新最大线宽的最小值限制"""
        min_val = self.min_width_spinbox.value()
        if self.max_width_spinbox.value() < min_val:
            self.max_width_spinbox.setValue(min_val)
        self.max_width_spinbox.setMinimum(min_val)
    
    def _update_min_width_maximum(self):
        """更新最小线宽的最大值限制"""
        max_val = self.max_width_spinbox.value()
        if self.min_width_spinbox.value() > max_val:
            self.min_width_spinbox.setValue(max_val)
        self.min_width_spinbox.setMaximum(max_val)
    
    def _update_preview(self):
        """更新预览曲线"""
        sensitivity = self.sensitivity_spinbox.value()
        curve_index = self.curve_type_combo.currentIndex()
        
        # 映射曲线索引到类型
        curve_types = ["linear", "quadratic", "cubic", "sqrt", "custom"]
        curve_type = curve_types[curve_index]
        
        self.preview_widget.update_curve(sensitivity, curve_type)
    
    def _reset_settings(self):
        """重置设置到默认值"""
        # 默认设置
        default_sensitivity = 1.5
        default_min_width = 1.0
        default_max_width = 20.0
        default_curve_index = 2  # 三次方
        
        # 更新控件
        self.sensitivity_slider.setValue(int(default_sensitivity * 10))
        self.sensitivity_spinbox.setValue(default_sensitivity)
        self.min_width_spinbox.setValue(default_min_width)
        self.max_width_spinbox.setValue(default_max_width)
        self.curve_type_combo.setCurrentIndex(default_curve_index)
        
        # 更新预览
        self._update_preview()
    
    def _apply_settings(self):
        """应用设置"""
        sensitivity = self.sensitivity_spinbox.value()
        min_width = self.min_width_spinbox.value()
        max_width = self.max_width_spinbox.value()
        
        # 映射曲线索引到类型
        curve_types = ["linear", "quadratic", "cubic", "sqrt", "custom"]
        curve_type = curve_types[self.curve_type_combo.currentIndex()]
        
        # 发送信号
        self.pressure_settings_changed.emit(sensitivity, min_width, max_width, curve_type)
        
        # 接受对话框
        self.accept()
    
    def get_settings(self):
        """获取当前设置"""
        sensitivity = self.sensitivity_spinbox.value()
        min_width = self.min_width_spinbox.value()
        max_width = self.max_width_spinbox.value()
        
        # 映射曲线索引到类型
        curve_types = ["linear", "quadratic", "cubic", "sqrt", "custom"]
        curve_type = curve_types[self.curve_type_combo.currentIndex()]
        
        return sensitivity, min_width, max_width, curve_type


class PressureCurvePreview(QWidget):
    """压感曲线预览组件"""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        
        # 设置背景色
        self.setStyleSheet("background-color: white;")
        
        # 曲线参数
        self.sensitivity = 1.5
        self.curve_type = "cubic"
    
    def update_curve(self, sensitivity, curve_type):
        """更新曲线参数"""
        self.sensitivity = sensitivity
        self.curve_type = curve_type
        self.update()  # 触发重绘
    
    def paintEvent(self, event):
        """绘制事件"""
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        
        # 获取绘图区域
        width = self.width()
        height = self.height()
        
        # 绘制坐标轴
        pen = QPen(QColor(180, 180, 180), 1)
        painter.setPen(pen)
        
        # X轴 (压力)
        painter.drawLine(50, height - 50, width - 20, height - 50)
        # Y轴 (线宽)
        painter.drawLine(50, height - 50, 50, 20)
        
        # 绘制刻度标签
        painter.setPen(QColor(0, 0, 0))
        painter.drawText(20, height - 40, "0")
        painter.drawText(width - 30, height - 40, "1")
        painter.drawText(20, 30, "1")
        painter.drawText(20, height - 60, "0")
        
        # 绘制标题
        painter.drawText(width // 2 - 40, 20, "压感响应曲线")
        painter.drawText(width // 2 - 10, height - 10, "压力")
        painter.save()
        painter.rotate(-90)
        painter.drawText(-height // 2, 15, "线宽比例")
        painter.restore()
        
        # 绘制曲线
        if width > 100 and height > 100:
            # 创建路径
            path = QPainterPath()
            
            # 曲线绘制区域
            curve_width = width - 70
            curve_height = height - 70
            
            # 起始点
            start_x = 50
            start_y = height - 50
            path.moveTo(start_x, start_y)
            
            # 生成曲线点
            for i in range(1, 101):
                # 压力值 (0-1)
                pressure = i / 100.0
                
                # 计算响应值
                response = self._calculate_response(pressure)
                
                # 映射到绘图区域
                x = start_x + pressure * curve_width
                y = start_y - response * curve_height
                
                # 添加点到路径
                path.lineTo(x, y)
            
            # 设置曲线样式
            curve_pen = QPen(QColor(0, 120, 215), 2)
            painter.setPen(curve_pen)
            
            # 绘制曲线
            painter.drawPath(path)
            
            # 绘制控制点 (对于二次和三次贝塞尔曲线)
            if self.curve_type in ["quadratic", "cubic"]:
                # 绘制控制点
                control_pen = QPen(QColor(255, 0, 0), 1, Qt.DashLine)
                painter.setPen(control_pen)
                
                # 二次贝塞尔曲线控制点
                if self.curve_type == "quadratic":
                    c1_x = start_x + curve_width * 0.5
                    c1_y = start_y - curve_height * (0.5 ** self.sensitivity)
                    painter.drawEllipse(c1_x - 3, c1_y - 3, 6, 6)
                    painter.drawLine(start_x, start_y, c1_x, c1_y)
                    painter.drawLine(c1_x, c1_y, start_x + curve_width, start_y - curve_height)
                
                # 三次贝塞尔曲线控制点
                elif self.curve_type == "cubic":
                    c1_x = start_x + curve_width * 0.33
                    c1_y = start_y - curve_height * (0.33 ** self.sensitivity)
                    c2_x = start_x + curve_width * 0.66
                    c2_y = start_y - curve_height * (0.66 ** self.sensitivity)
                    painter.drawEllipse(c1_x - 3, c1_y - 3, 6, 6)
                    painter.drawEllipse(c2_x - 3, c2_y - 3, 6, 6)
                    painter.drawLine(start_x, start_y, c1_x, c1_y)
                    painter.drawLine(start_x + curve_width, start_y - curve_height, c2_x, c2_y)
    
    def _calculate_response(self, pressure):
        """根据曲线类型计算响应值"""
        if self.curve_type == "linear":
            # 线性响应
            return pressure
        elif self.curve_type == "quadratic":
            # 二次方响应
            return pressure ** self.sensitivity
        elif self.curve_type == "cubic":
            # 三次方响应
            return pressure ** self.sensitivity
        elif self.curve_type == "sqrt":
            # 平方根响应
            return pressure ** (1.0 / self.sensitivity)
        else:
            # 默认使用三次方响应
            return pressure ** self.sensitivity