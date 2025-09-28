#!/usr/bin/env python
# -*- coding: utf-8 -*-

from PySide6.QtWidgets import (
    QDockWidget, QWidget, QVBoxLayout, QPushButton, 
    QListWidget, QListWidgetItem, QHBoxLayout, QLabel, 
    QInputDialog, QMessageBox, QGroupBox
)
from PySide6.QtGui import QIcon, QPixmap, QColor
from PySide6.QtCore import Qt, Signal, Slot
from grid9_app.core.document_manager import DocumentManager


class LayersPanel(QDockWidget):
    """右侧图层面板"""
    
    # 定义信号
    layer_selected = Signal(int)  # 图层选择信号
    
    def __init__(self, document_manager):
        super().__init__("图层面板")
        
        # 文档管理器引用
        self.document_manager = document_manager
        
        # 设置面板属性
        self.setAllowedAreas(Qt.LeftDockWidgetArea | Qt.RightDockWidgetArea)
        self.setFeatures(QDockWidget.DockWidgetMovable | QDockWidget.DockWidgetFloatable)
        
        # 创建内部部件
        self.widget = QWidget()
        self.layout = QVBoxLayout(self.widget)
        self.setWidget(self.widget)
        
        # 初始化UI组件
        self._init_layers_list()
        self._init_layer_controls()
        
        # 添加拉伸空间
        self.layout.addStretch()
    
    def _init_layers_list(self):
        """初始化图层列表"""
        layers_group = QGroupBox("图层")
        layers_layout = QVBoxLayout()
        layers_group.setLayout(layers_layout)
        
        # 图层列表
        self.layers_list = QListWidget()
        self.layers_list.setAlternatingRowColors(True)
        self.layers_list.setSelectionMode(QListWidget.SingleSelection)
        self.layers_list.itemSelectionChanged.connect(self._on_layer_selected)
        
        # 右键菜单支持
        self.layers_list.setContextMenuPolicy(Qt.CustomContextMenu)
        self.layers_list.customContextMenuRequested.connect(self._show_context_menu)
        
        layers_layout.addWidget(self.layers_list)
        
        # 将图层列表组添加到主布局
        self.layout.addWidget(layers_group)
    
    def _init_layer_controls(self):
        """初始化图层控制按钮"""
        controls_layout = QHBoxLayout()
        
        # 新建图层按钮
        self.new_layer_button = QPushButton("+")
        self.new_layer_button.setToolTip("新建图层")
        self.new_layer_button.clicked.connect(self.document_manager.add_new_layer)
        controls_layout.addWidget(self.new_layer_button)
        
        # 删除图层按钮
        self.delete_layer_button = QPushButton("-")
        self.delete_layer_button.setToolTip("删除图层")
        self.delete_layer_button.clicked.connect(self._on_delete_layer)
        controls_layout.addWidget(self.delete_layer_button)
        
        # 将控制按钮添加到主布局
        self.layout.addLayout(controls_layout)
    
    def update_layers_list(self):
        """更新图层列表"""
        self.layers_list.clear()
        
        # 反向添加图层，使顶层图层显示在列表顶部
        for i, layer in enumerate(reversed(self.document_manager.layers)):
            item = QListWidgetItem(layer.name)
            item.setData(Qt.UserRole, len(self.document_manager.layers) - 1 - i)  # 存储原始索引
            
            # 设置图层可见性
            item.setCheckState(Qt.Checked if layer.visible else Qt.Unchecked)
            
            # 高亮显示当前图层
            if i == len(self.document_manager.layers) - 1 - self.document_manager.current_layer_index:
                font = item.font()
                font.setBold(True)
                item.setFont(font)
                
            self.layers_list.addItem(item)
        
        # 连接项目状态变化信号
        self.layers_list.itemChanged.connect(self._on_item_changed)
    
    def _on_layer_selected(self):
        """处理图层选择事件"""
        selected_items = self.layers_list.selectedItems()
        if selected_items:
            # 获取选中的项目
            item = selected_items[0]
            original_index = item.data(Qt.UserRole)
            
            # 设置当前图层
            self.document_manager.set_current_layer(original_index)
    
    def _on_item_changed(self, item):
        """处理图层项目变化事件（如可见性变化）"""
        original_index = item.data(Qt.UserRole)
        
        # 更新图层可见性
        if original_index < len(self.document_manager.layers):
            self.document_manager.layers[original_index].visible = (
                item.checkState() == Qt.Checked
            )
            
            # 更新图层项的可见性
            if self.document_manager.layers[original_index].item:
                self.document_manager.layers[original_index].item.setVisible(
                    item.checkState() == Qt.Checked
                )
    
    def _on_delete_layer(self):
        """处理删除图层事件"""
        if len(self.document_manager.layers) <= 1:
            QMessageBox.warning(self, "警告", "至少需要保留一个图层！")
            return
        
        selected_items = self.layers_list.selectedItems()
        if selected_items:
            # 获取选中的项目
            item = selected_items[0]
            original_index = item.data(Qt.UserRole)
            
            # 确认删除
            reply = QMessageBox.question(
                self, "确认删除", 
                f"确定要删除图层 '{self.document_manager.layers[original_index].name}' 吗？",
                QMessageBox.Yes | QMessageBox.No, QMessageBox.No
            )
            
            if reply == QMessageBox.Yes:
                self.document_manager.remove_layer(original_index)
    
    def _show_context_menu(self, position):
        """显示右键菜单"""
        # 这里可以添加更多上下文菜单选项
        pass