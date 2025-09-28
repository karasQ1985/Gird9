#!/usr/bin/env python
# -*- coding: utf-8 -*-

from PySide6.QtWidgets import (
    QDockWidget, QWidget, QVBoxLayout, QPushButton, 
    QLabel, QSlider, QColorDialog, QGroupBox, QHBoxLayout
)
from PySide6.QtGui import QIcon, QColor, QPixmap
from PySide6.QtCore import Qt, Signal, Slot


class ToolsPanel(QDockWidget):
    """左侧工具栏面板"""
    
    # 定义信号
    tool_selected = Signal(str)  # 工具选择信号
    line_width_changed = Signal(int)  # 线宽变化信号
    color_changed = Signal(QColor)  # 颜色变化信号
    
    def __init__(self, parent=None):
        super().__init__("工具面板", parent)
        
        # 设置面板属性
        self.setAllowedAreas(Qt.LeftDockWidgetArea | Qt.RightDockWidgetArea)
        self.setFeatures(QDockWidget.DockWidgetMovable | QDockWidget.DockWidgetFloatable)
        
        # 创建内部部件
        self.widget = QWidget()
        self.layout = QVBoxLayout(self.widget)
        self.setWidget(self.widget)
        
        # 初始化UI组件
        self._init_tool_buttons()
        self._init_line_width_control()
        self._init_color_picker()
        
        # 设置当前选中的工具
        self.current_tool = "brush"
        self._update_tool_buttons_state()
        
        # 添加拉伸空间
        self.layout.addStretch()
    
    def _init_tool_buttons(self):
        """初始化工具按钮"""
        tools_group = QGroupBox("绘图工具")
        tools_layout = QVBoxLayout()
        tools_group.setLayout(tools_layout)
        
        # 画笔工具按钮
        self.brush_button = QPushButton("画笔")
        self.brush_button.clicked.connect(lambda: self._on_tool_selected("brush"))
        tools_layout.addWidget(self.brush_button)
        
        # 橡皮工具按钮
        self.eraser_button = QPushButton("橡皮")
        self.eraser_button.clicked.connect(lambda: self._on_tool_selected("eraser"))
        tools_layout.addWidget(self.eraser_button)
        
        # 将工具组添加到主布局
        self.layout.addWidget(tools_group)
    
    def _init_line_width_control(self):
        """初始化线宽控制器"""
        width_group = QGroupBox("线宽设置")
        width_layout = QVBoxLayout()
        width_group.setLayout(width_layout)
        
        # 线宽标签
        self.width_label = QLabel("线宽: 5px")
        width_layout.addWidget(self.width_label)
        
        # 线宽滑块
        self.width_slider = QSlider(Qt.Horizontal)
        self.width_slider.setMinimum(1)
        self.width_slider.setMaximum(20)
        self.width_slider.setValue(5)
        self.width_slider.setTickPosition(QSlider.TicksBelow)
        self.width_slider.setTickInterval(1)
        self.width_slider.valueChanged.connect(self._on_line_width_changed)
        width_layout.addWidget(self.width_slider)
        
        # 将线宽控制组添加到主布局
        self.layout.addWidget(width_group)
    
    def _init_color_picker(self):
        """初始化颜色选择器"""
        color_group = QGroupBox("颜色选择")
        color_layout = QVBoxLayout()
        color_group.setLayout(color_layout)
        
        # 当前颜色显示
        color_display_layout = QHBoxLayout()
        color_display_layout.addWidget(QLabel("当前颜色:"))
        
        # 颜色预览框
        self.color_preview = QLabel()
        self.color_preview.setFixedSize(40, 20)
        self.color_preview.setStyleSheet("background-color: black;")
        self.current_color = QColor(0, 0, 0)
        color_display_layout.addWidget(self.color_preview)
        
        color_layout.addLayout(color_display_layout)
        
        # 颜色选择按钮
        self.color_button = QPushButton("选择颜色")
        self.color_button.clicked.connect(self._on_color_button_clicked)
        color_layout.addWidget(self.color_button)
        
        # 常用颜色快速选择
        quick_colors_layout = QHBoxLayout()
        quick_colors_layout.addWidget(QLabel("常用颜色:"))
        
        # 常用颜色按钮
        colors = ["black", "red", "green", "blue", "yellow", "purple"]
        for color_name in colors:
            color_btn = QPushButton()
            color_btn.setFixedSize(20, 20)
            color_btn.setStyleSheet(f"background-color: {color_name};")
            color_btn.clicked.connect(lambda checked, c=QColor(color_name): self._on_quick_color_selected(c))
            quick_colors_layout.addWidget(color_btn)
        
        color_layout.addLayout(quick_colors_layout)
        
        # 将颜色选择组添加到主布局
        self.layout.addWidget(color_group)
    
    def _on_tool_selected(self, tool_name):
        """处理工具选择事件"""
        self.current_tool = tool_name
        self._update_tool_buttons_state()
        self.tool_selected.emit(tool_name)
    
    def _update_tool_buttons_state(self):
        """更新工具按钮的选中状态"""
        self.brush_button.setChecked(self.current_tool == "brush")
        self.eraser_button.setChecked(self.current_tool == "eraser")
        
        # 设置样式以高亮显示选中的工具
        self.brush_button.setStyleSheet(
            "QPushButton:checked { background-color: #cceeff; border: 1px solid #66aacc; }"
            if self.current_tool == "brush" else ""
        )
        self.eraser_button.setStyleSheet(
            "QPushButton:checked { background-color: #cceeff; border: 1px solid #66aacc; }"
            if self.current_tool == "eraser" else ""
        )
    
    def _on_line_width_changed(self, value):
        """处理线宽变化事件"""
        self.width_label.setText(f"线宽: {value}px")
        self.line_width_changed.emit(value)
    
    def _on_color_button_clicked(self):
        """处理颜色选择按钮点击事件"""
        color = QColorDialog.getColor(self.current_color, self, "选择颜色")
        if color.isValid():
            self._update_current_color(color)
    
    def _on_quick_color_selected(self, color):
        """处理快速颜色选择事件"""
        self._update_current_color(color)
    
    def _update_current_color(self, color):
        """更新当前选中的颜色"""
        self.current_color = color
        self.color_preview.setStyleSheet(f"background-color: {color.name()};")
        self.color_changed.emit(color)