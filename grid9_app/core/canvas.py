#!/usr/bin/env python
# -*- coding: utf-8 -*-

import math
from PySide6.QtWidgets import QGraphicsView, QGraphicsScene, QGraphicsPixmapItem
from PySide6.QtGui import (
    QPixmap, QPainter, QPen, QColor, QPainterPath,
    QTransform, QMouseEvent, QTouchEvent, QWheelEvent
)
from PySide6.QtCore import Qt, QPointF, Signal, Slot, QRectF

from grid9_app.utils.pressure_support import PressureSupport


class CanvasWidget(QGraphicsView):
    """九宫格同步绘制画布组件"""
    
    def __init__(self, document_manager):
        super().__init__()
        
        # 文档管理器引用
        self.document_manager = document_manager
        
        # 画布设置
        self.grid_size = 3  # 3x3九宫格
        self.cell_size = 200  # 每个格子200x200像素
        self.canvas_size = self.cell_size * self.grid_size  # 600x600像素
        
        # 视图设置
        self.zoom_level = 1.0
        self.zoom_min = 0.1
        self.zoom_max = 5.0
        
        # 绘图设置
        self.current_tool = "brush"  # 默认画笔工具
        self.line_width = 5
        self.color = QColor(0, 0, 0)
        self.is_drawing = False
        self.last_point = QPointF()
        self.last_pressure = 1.0  # 默认最大压力
        
        # 撤销/重做栈
        self.undo_stack = []
        self.redo_stack = []
        
        # 创建压感支持
        self.pressure_support = PressureSupport()
        self.pressure_support.set_min_line_width(1.0)
        self.pressure_support.set_max_line_width(20.0)
        self.pressure_support.set_pressure_sensitivity(1.5)
        
        # 创建场景和视图
        self._init_scene()
        self._setup_view()
    
    def _init_scene(self):
        """初始化场景"""
        self.scene = QGraphicsScene(0, 0, self.canvas_size, self.canvas_size)
        self.setScene(self.scene)
        
        # 创建背景网格
        self._draw_grid()
        
        # 添加图层到场景
        for layer in self.document_manager.layers:
            self.scene.addItem(layer.item)
    
    def _draw_grid(self):
        """绘制九宫格背景"""
        grid_pixmap = QPixmap(self.canvas_size, self.canvas_size)
        grid_pixmap.fill(Qt.white)
        
        painter = QPainter(grid_pixmap)
        painter.setPen(QPen(Qt.lightGray, 1, Qt.SolidLine))
        
        # 绘制网格线
        for i in range(1, self.grid_size):
            # 垂直线
            x = i * self.cell_size
            painter.drawLine(x, 0, x, self.canvas_size)
            # 水平线
            y = i * self.cell_size
            painter.drawLine(0, y, self.canvas_size, y)
        
        painter.end()
        
        # 创建网格背景项
        self.grid_item = self.scene.addPixmap(grid_pixmap)
        self.grid_item.setZValue(-1)  # 置于底层
    
    def _setup_view(self):
        """设置视图属性"""
        self.setRenderHint(QPainter.Antialiasing)
        self.setRenderHint(QPainter.SmoothPixmapTransform)
        self.setOptimizationFlags(QGraphicsView.DontAdjustForAntialiasing)
        
        # 启用鼠标跟踪
        self.setMouseTracking(True)
        
        # 设置视图模式
        self.setDragMode(QGraphicsView.RubberBandDrag)
        self.setTransformationAnchor(QGraphicsView.AnchorUnderMouse)
        self.setResizeAnchor(QGraphicsView.AnchorUnderMouse)
    
    def set_current_tool(self, tool_name):
        """设置当前绘图工具"""
        self.current_tool = tool_name
        
        # 根据工具类型设置拖动模式
        if tool_name in ["brush", "eraser"]:
            self.setDragMode(QGraphicsView.NoDrag)
        else:
            self.setDragMode(QGraphicsView.RubberBandDrag)
    
    def set_line_width(self, width):
        """设置线条宽度"""
        self.line_width = width
    
    def set_color(self, color):
        """设置绘图颜色"""
        self.color = color
    
    def update_current_layer(self):
        """更新当前图层"""
        # 重新渲染场景
        self.scene.clear()
        self._draw_grid()
        
        # 重新添加所有图层
        for layer in self.document_manager.layers:
            self.scene.addItem(layer.item)
    
    def mousePressEvent(self, event):
        """鼠标按下事件"""
        if event.button() == Qt.LeftButton:
            if self.current_tool in ["brush", "eraser"]:
                self.is_drawing = True
                
                # 保存当前状态到撤销栈
                self._save_state_for_undo()
                
                # 获取场景中的点击位置
                scene_pos = self.mapToScene(event.pos())
                self.last_point = scene_pos
                
                # 获取压力值
                self.last_pressure = self.pressure_support.get_pressure_from_event(event)
                
                # 绘制点
                self._draw_point(scene_pos, self.last_pressure)
                
                # 在绘制模式下不调用父类方法，避免选择框
                return
        
        super().mousePressEvent(event)
    
    def mouseMoveEvent(self, event):
        """鼠标移动事件"""
        if self.is_drawing and self.current_tool in ["brush", "eraser"]:
            # 获取当前场景位置
            scene_pos = self.mapToScene(event.pos())
            
            # 获取当前压力值
            current_pressure = self.pressure_support.get_pressure_from_event(event)
            
            # 绘制线条
            self._draw_line(self.last_point, scene_pos, self.last_pressure, current_pressure)
            
            # 更新最后位置和压力
            self.last_point = scene_pos
            self.last_pressure = current_pressure
            
            # 在绘制模式下不调用父类方法，避免选择框
            return
        
        super().mouseMoveEvent(event)
    
    def mouseReleaseEvent(self, event):
        """鼠标释放事件"""
        if event.button() == Qt.LeftButton and self.is_drawing:
            self.is_drawing = False
            
            # 清空重做栈
            self.redo_stack.clear()
            
            # 在绘制模式下不调用父类方法，避免选择框
            return
        
        super().mouseReleaseEvent(event)
    
    def wheelEvent(self, event):
        """鼠标滚轮事件 - 用于缩放"""
        delta = event.angleDelta().y()
        if delta > 0:
            self.zoom_in()
        else:
            self.zoom_out()
    
    def _draw_point(self, point, pressure):
        """在所有格子的对应位置绘制平滑的点"""
        if not self.document_manager.current_layer:
            return
        
        # 获取当前图层的pixmap
        layer_pixmap = self.document_manager.current_layer.pixmap.copy()
        
        # 创建画家
        painter = QPainter(layer_pixmap)
        painter.setRenderHint(QPainter.Antialiasing)
        painter.setRenderHint(QPainter.SmoothPixmapTransform)
        
        # 根据工具类型和压力设置画笔/画刷
        if self.current_tool == "brush":
            # 使用压感支持创建画笔
            pen = self.pressure_support.create_pen_with_pressure(self.color, self.line_width, pressure)
            painter.setPen(pen)
        else:  # eraser
            # 橡皮擦也支持压感
            eraser_width = self.pressure_support.get_line_width_for_pressure(self.line_width, pressure)
            painter.setPen(QPen(Qt.white, eraser_width, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
        
        # 计算相对位置并在所有格子中绘制
        rel_x = point.x() % self.cell_size
        rel_y = point.y() % self.cell_size
        
        # 计算点的大小（基于压力）
        if self.current_tool == "brush":
            point_size = self.pressure_support.get_line_width_for_pressure(self.line_width, pressure)
        else:
            point_size = self.pressure_support.get_line_width_for_pressure(self.line_width, pressure)
        
        # 确保点有最小大小
        point_size = max(1.0, point_size)
        
        for i in range(self.grid_size):
            for j in range(self.grid_size):
                x = j * self.cell_size + rel_x
                y = i * self.cell_size + rel_y
                
                # 使用drawEllipse来绘制更平滑的点，而不是drawPoint
                radius = point_size / 2.0
                painter.drawEllipse(x - radius, y - radius, point_size, point_size)
        
        painter.end()
        
        # 更新图层pixmap
        self.document_manager.current_layer.update_pixmap(layer_pixmap)
    
    def _draw_line(self, start_point, end_point, start_pressure, end_pressure):
        """在所有格子的对应位置绘制线条，确保交界区的自然过渡"""
        if not self.document_manager.current_layer:
            return
        
        # 获取当前图层的pixmap
        layer_pixmap = self.document_manager.current_layer.pixmap.copy()
        
        # 创建画家
        painter = QPainter(layer_pixmap)
        painter.setRenderHint(QPainter.Antialiasing)
        painter.setRenderHint(QPainter.SmoothPixmapTransform)
        
        # 绘制带压感变化的平滑线条
        def draw_pressure_line(painter, x1, y1, x2, y2, p1, p2):
            """绘制带压感变化的平滑线条"""
            # 计算线条的长度和方向
            dx = x2 - x1
            dy = y2 - y1
            length = math.sqrt(dx*dx + dy*dy)
            
            if length < 0.1:  # 非常短的线条，直接绘制点
                if self.current_tool == "brush":
                    point_size = self.pressure_support.get_line_width_for_pressure(self.line_width, p1)
                    point_size = max(1.0, point_size)
                    radius = point_size / 2.0
                    painter.drawEllipse(x1 - radius, y1 - radius, point_size, point_size)
                else:  # eraser
                    eraser_width = self.pressure_support.get_line_width_for_pressure(self.line_width, p1)
                    painter.setPen(QPen(Qt.white, eraser_width, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
                    painter.drawPoint(x1, y1)
                return
            
            # 使用Path来绘制平滑曲线，而不是逐点绘制
            path = QPainterPath()
            path.moveTo(x1, y1)
            
            # 计算中间控制点以创建平滑曲线
            control_x = (x1 + x2) / 2
            control_y = (y1 + y2) / 2
            path.quadTo(control_x, control_y, x2, y2)
            
            # 为了支持沿线变化的压力，我们需要分段绘制
            num_segments = max(10, int(length / 2))  # 至少10段，或每2像素一段
            segment_length = 1.0 / num_segments
            
            # 绘制线段
            for i in range(num_segments):
                # 计算当前段的起点和终点
                start_t = i * segment_length
                end_t = (i + 1) * segment_length
                
                # 获取当前段的起点和终点
                start_segment = path.pointAtPercent(start_t)
                end_segment = path.pointAtPercent(end_t)
                
                # 计算当前段的起始和结束压力
                start_segment_pressure = p1 + (p2 - p1) * start_t
                end_segment_pressure = p1 + (p2 - p1) * end_t
                
                # 计算当前段的平均压力
                avg_pressure = (start_segment_pressure + end_segment_pressure) / 2
                
                # 设置画笔
                if self.current_tool == "brush":
                    pen = self.pressure_support.create_pen_with_pressure(self.color, self.line_width, avg_pressure)
                    painter.setPen(pen)
                else:  # eraser
                    eraser_width = self.pressure_support.get_line_width_for_pressure(self.line_width, avg_pressure)
                    painter.setPen(QPen(Qt.white, eraser_width, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
                
                # 绘制线段
                painter.drawLine(start_segment, end_segment)
        
        # 计算整体线条的起始和结束点所在的格子
        start_cell_x = start_point.x() // self.cell_size
        start_cell_y = start_point.y() // self.cell_size
        end_cell_x = end_point.x() // self.cell_size
        end_cell_y = end_point.y() // self.cell_size
        
        # 对于3x3网格，我们需要确保线条在所有格子中的一致性，但避免绘制不合理的贯通直线
        for i in range(self.grid_size):
            for j in range(self.grid_size):
                # 计算当前格子的偏移量
                cell_offset_x = j - start_cell_x
                cell_offset_y = i - start_cell_y
                
                # 计算绝对坐标，但确保线条在所有格子中保持正确的方向和连续性
                # 对于起点所在的格子，使用原始起点
                # 对于其他格子，基于整体线条的方向和长度来确定绘制的线段
                if cell_offset_x == 0 and cell_offset_y == 0:
                    # 起点所在格子，绘制完整线条
                    x1 = start_point.x()
                    y1 = start_point.y()
                    x2 = end_point.x()
                    y2 = end_point.y()
                else:
                    # 其他格子，计算适合该格子的线段
                    # 计算起点在当前格子的相对位置
                    rel_x = start_point.x() % self.cell_size
                    rel_y = start_point.y() % self.cell_size
                    
                    # 计算终点在当前格子的相对位置
                    # 这里我们需要确保线条的方向保持一致，但避免绘制贯通直线
                    # 计算相对于起点格子的偏移
                    dx_total = end_point.x() - start_point.x()
                    dy_total = end_point.y() - start_point.y()
                    
                    # 计算当前格子中的起点和终点
                    x1 = j * self.cell_size + rel_x
                    y1 = i * self.cell_size + rel_y
                    
                    # 计算当前格子中的终点，基于整体线条的方向
                    # 避免绘制过长的贯通直线
                    line_ratio = min(1.0, max(0.1, (self.cell_size * 0.8) / (math.sqrt(dx_total*dx_total + dy_total*dy_total) + 1e-6)))
                    x2 = x1 + dx_total * line_ratio
                    y2 = y1 + dy_total * line_ratio
                
                # 绘制带压感的线条
                draw_pressure_line(painter, x1, y1, x2, y2, start_pressure, end_pressure)
        
        painter.end()
        
        # 更新图层pixmap
        self.document_manager.current_layer.update_pixmap(layer_pixmap)
    
    def _save_state_for_undo(self):
        """保存当前状态到撤销栈"""
        if self.document_manager.current_layer:
            layer_state = self.document_manager.current_layer.pixmap.copy()
            self.undo_stack.append(layer_state)
            
            # 限制撤销栈大小
            if len(self.undo_stack) > 50:
                self.undo_stack.pop(0)
    
    def undo(self):
        """撤销上一步操作"""
        if self.undo_stack and self.document_manager.current_layer:
            # 保存当前状态到重做栈
            self.redo_stack.append(self.document_manager.current_layer.pixmap.copy())
            
            # 恢复上一个状态
            previous_state = self.undo_stack.pop()
            self.document_manager.current_layer.update_pixmap(previous_state.copy())
    
    def redo(self):
        """重做被撤销的操作"""
        if self.redo_stack and self.document_manager.current_layer:
            # 保存当前状态到撤销栈
            self.undo_stack.append(self.document_manager.current_layer.pixmap.copy())
            
            # 恢复下一个状态
            next_state = self.redo_stack.pop()
            self.document_manager.current_layer.update_pixmap(next_state.copy())
    
    def zoom_in(self):
        """放大视图"""
        if self.zoom_level < self.zoom_max:
            self.zoom_level *= 1.2
            self._update_zoom()
    
    def zoom_out(self):
        """缩小视图"""
        if self.zoom_level > self.zoom_min:
            self.zoom_level /= 1.2
            self._update_zoom()
    
    def _update_zoom(self):
        """更新视图缩放"""
        transform = QTransform()
        transform.scale(self.zoom_level, self.zoom_level)
        self.setTransform(transform)