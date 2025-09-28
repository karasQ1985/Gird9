#!/usr/bin/env python
# -*- coding: utf-8 -*-

from PySide6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QToolBar, QDockWidget, QTabWidget
)
from PySide6.QtGui import QAction, QIcon, QKeySequence
from PySide6.QtCore import Qt, Signal

from grid9_app.core.canvas import CanvasWidget
from grid9_app.ui.tools_panel import ToolsPanel
from grid9_app.ui.layers_panel import LayersPanel
from grid9_app.core.document_manager import DocumentManager
from grid9_app.dialogs.pressure_settings_dialog import PressureSettingsDialog


class Grid9App(QMainWindow):
    """Grid9 九宫格同步绘制工具主应用窗口"""
    
    def __init__(self):
        super().__init__()
        
        # 初始化文档管理器
        self.document_manager = DocumentManager()
        
        # 设置窗口属性
        self.setWindowTitle("Grid9 - 九宫格同步绘制工具")
        self.resize(1200, 800)
        
        # 创建中央部件
        self.central_widget = QWidget()
        self.central_layout = QHBoxLayout(self.central_widget)
        self.setCentralWidget(self.central_widget)
        
        # 创建画布
        self.canvas = CanvasWidget(self.document_manager)
        self.central_layout.addWidget(self.canvas, 1)  # 1表示伸展因子
        
        # 创建左侧工具栏
        self.tools_panel = ToolsPanel(self)
        self.addDockWidget(Qt.LeftDockWidgetArea, self.tools_panel)
        
        # 创建右侧图层面板
        self.layers_panel = LayersPanel(self.document_manager)
        self.addDockWidget(Qt.RightDockWidgetArea, self.layers_panel)
        
        # 创建菜单栏
        self._create_menu_bar()
        
        # 创建状态栏
        self.statusBar().showMessage("准备就绪")
        
        # 连接信号和槽
        self._connect_signals_slots()
    
    def _create_menu_bar(self):
        """创建菜单栏"""
        menu_bar = self.menuBar()
        
        # 文件菜单
        file_menu = menu_bar.addMenu("文件")
        
        # 新建文档
        new_action = QAction("新建文档", self)
        new_action.setShortcut(QKeySequence("Ctrl+N"))
        new_action.triggered.connect(self.document_manager.new_document)
        file_menu.addAction(new_action)
        
        # 保存文档
        save_action = QAction("保存文档", self)
        save_action.setShortcut(QKeySequence("Ctrl+S"))
        save_action.triggered.connect(self.document_manager.save_document)
        file_menu.addAction(save_action)
        
        file_menu.addSeparator()
        
        # 退出应用
        exit_action = QAction("退出", self)
        exit_action.setShortcut(QKeySequence("Ctrl+Q"))
        exit_action.triggered.connect(self.close)
        file_menu.addAction(exit_action)
        
        # 编辑菜单
        edit_menu = menu_bar.addMenu("编辑")
        
        # 撤销
        undo_action = QAction("撤销", self)
        undo_action.setShortcut(QKeySequence("Ctrl+Z"))
        undo_action.triggered.connect(self.canvas.undo)
        edit_menu.addAction(undo_action)
        
        # 重做
        redo_action = QAction("重做", self)
        redo_action.setShortcut(QKeySequence("Ctrl+Y"))
        redo_action.triggered.connect(self.canvas.redo)
        edit_menu.addAction(redo_action)
        
        edit_menu.addSeparator()
        
        # 压感设置
        pressure_settings_action = QAction("压感设置", self)
        pressure_settings_action.triggered.connect(self._show_pressure_settings)
        edit_menu.addAction(pressure_settings_action)
        
        # 图层菜单
        layer_menu = menu_bar.addMenu("图层")
        
        # 新建图层
        new_layer_action = QAction("新建图层", self)
        new_layer_action.triggered.connect(self.document_manager.add_new_layer)
        layer_menu.addAction(new_layer_action)
        
        # 视图菜单
        view_menu = menu_bar.addMenu("视图")
        
        # 放大
        zoom_in_action = QAction("放大画布", self)
        zoom_in_action.setShortcut(QKeySequence("Ctrl++"))
        zoom_in_action.triggered.connect(self.canvas.zoom_in)
        view_menu.addAction(zoom_in_action)
        
        # 缩小
        zoom_out_action = QAction("缩小画布", self)
        zoom_out_action.setShortcut(QKeySequence("Ctrl+-"))
        zoom_out_action.triggered.connect(self.canvas.zoom_out)
        view_menu.addAction(zoom_out_action)
    
    def _connect_signals_slots(self):
        """连接信号和槽"""
        # 连接工具选择信号
        self.tools_panel.tool_selected.connect(self.canvas.set_current_tool)
        
        # 连接线宽变化信号
        self.tools_panel.line_width_changed.connect(self.canvas.set_line_width)
        
        # 连接颜色变化信号
        self.tools_panel.color_changed.connect(self.canvas.set_color)
        
        # 连接图层变化信号
        self.document_manager.layer_changed.connect(self.canvas.update_current_layer)
        
        # 连接图层列表更新信号
        self.document_manager.layers_updated.connect(self.layers_panel.update_layers_list)
        
        # 初始更新图层列表
        self.layers_panel.update_layers_list()
    
    def _show_pressure_settings(self):
        """显示压感设置对话框"""
        # 获取当前压感设置
        pressure_support = self.canvas.pressure_support
        current_sensitivity = pressure_support.pressure_sensitivity
        current_min_width = pressure_support.min_line_width
        current_max_width = pressure_support.max_line_width
        current_curve_type = pressure_support.curve_type
        
        # 创建并显示对话框
        dialog = PressureSettingsDialog(
            self,
            current_sensitivity=current_sensitivity,
            min_width=current_min_width,
            max_width=current_max_width,
            curve_type=current_curve_type
        )
        
        # 连接信号
        dialog.pressure_settings_changed.connect(self._apply_pressure_settings)
        
        # 显示对话框
        dialog.exec_()
    
    def _apply_pressure_settings(self, sensitivity, min_width, max_width, curve_type):
        """应用压感设置"""
        pressure_support = self.canvas.pressure_support
        pressure_support.set_pressure_sensitivity(sensitivity)
        pressure_support.set_min_line_width(min_width)
        pressure_support.set_max_line_width(max_width)
        pressure_support.set_curve_type(curve_type)
        
        # 更新状态栏消息
        self.statusBar().showMessage(f"压感设置已更新: 灵敏度={sensitivity:.1f}, 线宽范围={min_width:.1f}-{max_width:.1f}px")