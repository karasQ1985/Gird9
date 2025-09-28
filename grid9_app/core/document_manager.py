#!/usr/bin/env python
# -*- coding: utf-8 -*-

import os
from datetime import datetime
from PySide6.QtWidgets import QFileDialog, QMessageBox, QGraphicsPixmapItem
from PySide6.QtGui import QPixmap, QImage
from PySide6.QtCore import Qt, Signal, Slot, QObject


class Layer:
    """图层类，用于表示绘图应用中的一个图层"""
    
    def __init__(self, name, width, height):
        self.name = name
        self.width = width
        self.height = height
        self.visible = True
        
        # 创建空白pixmap作为图层内容
        self.pixmap = QPixmap(width, height)
        self.pixmap.fill(Qt.transparent)
        
        # 创建对应的QGraphicsPixmapItem
        self.item = QGraphicsPixmapItem(self.pixmap)
    
    def update_pixmap(self, new_pixmap):
        """更新图层的pixmap"""
        self.pixmap = new_pixmap
        self.item.setPixmap(self.pixmap)


class DocumentManager(QObject):
    """文档管理器，负责管理文档、图层和文件操作"""
    
    # 定义信号
    layer_changed = Signal()  # 图层变化信号
    layers_updated = Signal()  # 图层列表更新信号
    
    def __init__(self):
        super().__init__()
        
        # 文档属性
        self.canvas_size = 600  # 600x600像素的画布
        self.file_path = None
        
        # 图层管理
        self.layers = []
        self.current_layer_index = 0
        
        # 创建初始图层
        self._create_initial_layers()
    
    def _create_initial_layers(self):
        """创建初始图层"""
        # 创建背景图层
        background_layer = Layer("背景", self.canvas_size, self.canvas_size)
        background_layer.pixmap.fill(Qt.white)  # 背景图层填充白色
        self.layers.append(background_layer)
        
        # 创建默认绘制图层
        default_layer = Layer("图层1", self.canvas_size, self.canvas_size)
        self.layers.append(default_layer)
        
        # 设置当前图层为默认绘制图层
        self.current_layer_index = 1
    
    @property
    def current_layer(self):
        """获取当前图层"""
        if 0 <= self.current_layer_index < len(self.layers):
            return self.layers[self.current_layer_index]
        return None
    
    def set_current_layer(self, index):
        """设置当前图层"""
        if 0 <= index < len(self.layers):
            self.current_layer_index = index
            self.layer_changed.emit()
            self.layers_updated.emit()
    
    def add_new_layer(self):
        """添加新图层"""
        # 生成新图层名称
        new_layer_index = len(self.layers)
        new_layer_name = f"图层{new_layer_index}"
        
        # 创建新图层
        new_layer = Layer(new_layer_name, self.canvas_size, self.canvas_size)
        self.layers.append(new_layer)
        
        # 设置新图层为当前图层
        self.current_layer_index = len(self.layers) - 1
        
        # 发出信号
        self.layer_changed.emit()
        self.layers_updated.emit()
    
    def remove_layer(self, index):
        """删除指定图层"""
        if index == 0:  # 不能删除背景图层
            QMessageBox.warning(None, "警告", "背景图层不能被删除！")
            return
        
        if 0 < index < len(self.layers):
            # 移除图层
            self.layers.pop(index)
            
            # 如果当前图层被删除，选择最后一个图层
            if self.current_layer_index >= len(self.layers):
                self.current_layer_index = len(self.layers) - 1
            
            # 发出信号
            self.layer_changed.emit()
            self.layers_updated.emit()
    
    def new_document(self):
        """新建文档"""
        # 确认是否保存当前文档
        if self._should_save_current_document():
            if not self.save_document():
                return  # 用户取消保存
        
        # 重置文档
        self.file_path = None
        self.layers.clear()
        self._create_initial_layers()
        
        # 发出信号
        self.layer_changed.emit()
        self.layers_updated.emit()
    
    def save_document(self):
        """保存文档"""
        # 如果没有文件路径，使用保存对话框
        if not self.file_path:
            return self._save_document_as()
        
        # 合成所有可见图层
        combined_image = self._combine_layers()
        
        # 保存为PNG文件
        if combined_image.save(self.file_path, "PNG"):
            QMessageBox.information(None, "保存成功", f"文件已成功保存到:\n{self.file_path}")
            return True
        else:
            QMessageBox.critical(None, "保存失败", "无法保存文件，请检查文件路径和权限。")
            return False
    
    def _save_document_as(self):
        """另存为文档"""
        # 获取当前日期时间作为默认文件名
        default_filename = f"Grid9_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png"
        
        # 打开保存对话框
        file_path, _ = QFileDialog.getSaveFileName(
            None, "保存文档", default_filename, "PNG图片 (*.png);;所有文件 (*)"
        )
        
        if file_path:
            self.file_path = file_path
            return self.save_document()
        
        return False
    
    def _combine_layers(self):
        """合成所有可见图层"""
        # 创建目标图像
        result = QImage(self.canvas_size, self.canvas_size, QImage.Format_ARGB32)
        result.fill(Qt.transparent)
        
        # 合成每个可见图层
        for layer in self.layers:
            if layer.visible:
                painter = QPainter(result)
                painter.drawImage(0, 0, layer.pixmap.toImage())
                painter.end()
        
        return result
    
    def _should_save_current_document(self):
        """检查是否需要保存当前文档"""
        # 简单实现：如果有图层有内容，就提示保存
        # 在实际应用中，应该比较图层内容是否有变化
        for layer in self.layers[1:]:  # 跳过背景图层
            if not layer.pixmap.isNull():
                reply = QMessageBox.question(
                    None, "保存文档", 
                    "是否要保存当前文档？",
                    QMessageBox.Yes | QMessageBox.No | QMessageBox.Cancel
                )
                
                if reply == QMessageBox.Yes:
                    return True
                elif reply == QMessageBox.Cancel:
                    return False
                
                break
        
        return False