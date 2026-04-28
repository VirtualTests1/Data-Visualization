#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Modern Data Visualization Application
======================================
A powerful data visualization tool with:
- High DPI support for Windows
- Interactive legends and tooltips
- Multiple export formats
- Project management
- Performance optimizations
"""

import sys
import os
import json
import pickle
import datetime
import threading
import time
import random
from io import StringIO

# ============================================================
# DPI 感知设置 - 必须在创建任何 GUI 元素之前执行
# ============================================================

# Windows 高 DPI 支持
_dpi_scaling_factor = 1.0

if sys.platform == 'win32':
    try:
        import ctypes
        from ctypes import wintypes
        
        # 尝试设置 DPI 感知级别
        # 注意：必须在创建任何窗口之前调用
        try:
            # Windows 10 1607+ (Creators Update)
            # PROCESS_PER_MONITOR_DPI_AWARE_V2 = 3
            # 但为了兼容性，先尝试 PROCESS_PER_MONITOR_DPI_AWARE = 2
            ctypes.windll.shcore.SetProcessDpiAwareness(2)
        except (AttributeError, OSError):
            try:
                # Windows 8.1+
                ctypes.windll.user32.SetProcessDpiAware()
            except (AttributeError, OSError):
                # Windows 8 及以下 - 不支持
                pass
        
        # 获取实际的 DPI 缩放因子
        try:
            user32 = ctypes.windll.user32
            LOGPIXELSX = 88
            hdc = user32.GetDC(0)
            if hdc:
                dpi = ctypes.windll.gdi32.GetDeviceCaps(hdc, LOGPIXELSX)
                user32.ReleaseDC(0, hdc)
                _dpi_scaling_factor = dpi / 96.0
        except Exception:
            _dpi_scaling_factor = 1.0
            
    except Exception as e:
        # 静默失败，不影响应用启动
        print(f"DPI 初始化警告: {e}")
        _dpi_scaling_factor = 1.0

# ============================================================
# 延迟导入 GUI 库 - 确保 DPI 设置已完成
# ============================================================

import numpy as np
import pandas as pd

# Matplotlib 配置 - 在导入 pyplot 之前设置
import matplotlib
matplotlib.use('TkAgg')  # 明确指定后端
matplotlib.rcParams['figure.dpi'] = 100
matplotlib.rcParams['figure.autolayout'] = True
matplotlib.rcParams['font.sans-serif'] = ['SimHei', 'Microsoft YaHei', 'Arial Unicode MS', 'DejaVu Sans']
matplotlib.rcParams['axes.unicode_minus'] = False

import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg, NavigationToolbar2Tk
from matplotlib.backend_bases import MouseButton
from matplotlib.lines import Line2D
from matplotlib.patches import Patch, Rectangle, Wedge, Polygon
from matplotlib.collections import PathCollection, PatchCollection

# 现在导入 tkinter 和 customtkinter
import tkinter as tk
from tkinter import filedialog, messagebox
from customtkinter import (
    CTk, CTkEntry, CTkButton, CTkLabel, CTkOptionMenu, 
    CTkCheckBox, CTkScrollableFrame, CTkToplevel, CTkFrame
)

# 机器学习
try:
    from sklearn.linear_model import LinearRegression
    from sklearn.cluster import KMeans
    HAS_SKLEARN = True
except ImportError:
    HAS_SKLEARN = False

# Excel 支持
try:
    import openpyxl
    HAS_OPENPYXL = True
except ImportError:
    HAS_OPENPYXL = False

try:
    import xlrd
    HAS_XLRD = True
except ImportError:
    HAS_XLRD = False


class ModernDataVisualizationApp:
    """
    现代数据可视化应用主类
    """
    
    # 类级别的常量
    CHART_TYPES = {
        "Line Graph": {"name": "折线图", "color": "#5E81AC"},
        "Bar Chart": {"name": "柱状图", "color": "#A3BE8C"},
        "Pie Chart": {"name": "饼图", "color": "#D08770"},
        "Scatter Plot": {"name": "散点图", "color": "#BF616A"},
        "Histogram": {"name": "直方图", "color": "#B48EAD"},
        "Area Chart": {"name": "面积图", "color": "#EBCB8B"},
    }
    
    EXPORT_FORMATS = {
        "PNG": {"ext": ".png", "transparent": True},
        "JPEG": {"ext": ".jpg", "transparent": False},
        "PDF": {"ext": ".pdf", "transparent": False},
        "SVG": {"ext": ".svg", "transparent": True},
        "TIFF": {"ext": ".tiff", "transparent": True},
    }
    
    def __init__(self, root):
        """
        初始化应用
        """
        self.root = root
        self.root.title("Modern Data Visualization App")
        self.root.geometry(f"{int(1400 * _dpi_scaling_factor)}x{int(900 * _dpi_scaling_factor)}")
        self.root.minsize(int(1000 * _dpi_scaling_factor), int(700 * _dpi_scaling_factor))
        
        # ============================================================
        # 数据存储
        # ============================================================
        self.df = None
        self.columns = []
        self.numerical_columns = []
        self.categorical_columns = []
        
        # ============================================================
        # 状态管理
        # ============================================================
        self._is_updating = False
        self._update_scheduled = False
        self._last_update_time = 0
        self._update_cooldown = 100  # 毫秒
        
        # ============================================================
        # 图表配置
        # ============================================================
        self.chart_config = {
            'chart_type': 'Line Graph',
            'selected_column': '',
            'ml_option': 'None',
            'title': '',
            'xlabel': '',
            'ylabel': ''
        }
        
        self.axis_config = {
            'x_min': None,
            'x_max': None,
            'y_min': None,
            'y_max': None,
            'x_log': False,
            'y_log': False,
            'zoom_locked': False
        }
        
        self.export_config = {
            'dpi': 300,
            'transparent': False
        }
        
        # ============================================================
        # 图表元素引用（用于高效更新）
        # ============================================================
        self._fig = None
        self._ax = None
        self._canvas = None
        self._toolbar = None
        
        # 绘图元素引用
        self._plot_elements = {}
        self._legend = None
        self._legend_handles = {}
        
        # 交互状态
        self._tooltip_window = None
        self._current_hover_index = None
        self._series_visibility = {}
        
        # ============================================================
        # 项目管理
        # ============================================================
        self.project_file = None
        self.analysis_steps = []
        
        # ============================================================
        # 实时数据流
        # ============================================================
        self._streaming_enabled = False
        self._streaming_var = None
        self._streaming_thread = None
        self._streaming_paused = False
        
        # ============================================================
        # 构建 UI
        # ============================================================
        self._build_ui()
        
        # ============================================================
        # 初始化图表
        # ============================================================
        self._init_chart()
        
        # ============================================================
        # 绑定事件（必须在 _init_chart 之后，因为需要 self._canvas）
        # ============================================================
        self._bind_events()
        
        # ============================================================
        # 记录启动步骤
        # ============================================================
        self._add_analysis_step("应用程序启动")

    # ============================================================
    # UI 构建方法
    # ============================================================
    
    def _build_ui(self):
        """构建用户界面"""
        # 主容器
        self._main_container = tk.Frame(self.root)
        self._main_container.pack(fill=tk.BOTH, expand=True)
        
        # 左侧边栏
        self._sidebar = tk.Frame(self._main_container, width=int(280 * _dpi_scaling_factor), bg="#2E3440")
        self._sidebar.pack(side=tk.LEFT, fill=tk.Y)
        self._sidebar.pack_propagate(False)
        
        # 右侧主内容区
        self._main_content = tk.Frame(self._main_container, bg="#3B4252")
        self._main_content.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True)
        
        # 侧边栏可滚动区域
        self._sidebar_scroll = CTkScrollableFrame(
            self._sidebar, 
            width=int(260 * _dpi_scaling_factor), 
            bg_color="#2E3440"
        )
        self._sidebar_scroll.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        # 构建各个功能区域
        self._build_data_section()
        self._build_chart_section()
        self._build_axis_section()
        self._build_ml_section()
        self._build_export_section()
        self._build_action_section()
        self._build_project_section()
        self._build_main_content()

    def _build_data_section(self):
        """构建数据管理区域"""
        CTkLabel(
            self._sidebar_scroll, 
            text="📊 数据管理", 
            font=("Arial", int(14 * _dpi_scaling_factor), "bold")
        ).pack(pady=(10, 5))
        
        # 列选择
        CTkLabel(
            self._sidebar_scroll, 
            text="选择数据列:", 
            font=("Arial", int(11 * _dpi_scaling_factor))
        ).pack(pady=(5, 2))
        
        self._column_var = tk.StringVar(value="")
        self._column_menu = CTkOptionMenu(
            self._sidebar_scroll,
            variable=self._column_var,
            values=[],
            width=int(240 * _dpi_scaling_factor)
        )
        self._column_menu.pack(pady=(2, 10))

    def _build_chart_section(self):
        """构建图表类型选择区域"""
        CTkLabel(
            self._sidebar_scroll, 
            text="📈 图表类型", 
            font=("Arial", int(14 * _dpi_scaling_factor), "bold")
        ).pack(pady=(15, 5))
        
        self._chart_type_var = tk.StringVar(value="Line Graph")
        self._chart_type_menu = CTkOptionMenu(
            self._sidebar_scroll,
            variable=self._chart_type_var,
            values=list(self.CHART_TYPES.keys()),
            width=int(240 * _dpi_scaling_factor),
            command=self._on_chart_type_change
        )
        self._chart_type_menu.pack(pady=(2, 10))

    def _build_axis_section(self):
        """构建坐标轴配置区域"""
        CTkLabel(
            self._sidebar_scroll, 
            text="📐 坐标轴配置", 
            font=("Arial", int(14 * _dpi_scaling_factor), "bold")
        ).pack(pady=(15, 5))
        
        # X 轴范围
        x_frame = tk.Frame(self._sidebar_scroll, bg="#2E3440")
        x_frame.pack(fill=tk.X, pady=2)
        
        CTkLabel(x_frame, text="X轴:", font=("Arial", int(10 * _dpi_scaling_factor))).pack(side=tk.LEFT, padx=5)
        self._x_min_entry = CTkEntry(x_frame, width=int(50 * _dpi_scaling_factor))
        self._x_min_entry.pack(side=tk.LEFT, padx=2)
        CTkLabel(x_frame, text="-", font=("Arial", int(10 * _dpi_scaling_factor))).pack(side=tk.LEFT, padx=2)
        self._x_max_entry = CTkEntry(x_frame, width=int(50 * _dpi_scaling_factor))
        self._x_max_entry.pack(side=tk.LEFT, padx=2)
        
        # Y 轴范围
        y_frame = tk.Frame(self._sidebar_scroll, bg="#2E3440")
        y_frame.pack(fill=tk.X, pady=2)
        
        CTkLabel(y_frame, text="Y轴:", font=("Arial", int(10 * _dpi_scaling_factor))).pack(side=tk.LEFT, padx=5)
        self._y_min_entry = CTkEntry(y_frame, width=int(50 * _dpi_scaling_factor))
        self._y_min_entry.pack(side=tk.LEFT, padx=2)
        CTkLabel(y_frame, text="-", font=("Arial", int(10 * _dpi_scaling_factor))).pack(side=tk.LEFT, padx=2)
        self._y_max_entry = CTkEntry(y_frame, width=int(50 * _dpi_scaling_factor))
        self._y_max_entry.pack(side=tk.LEFT, padx=2)
        
        # 对数轴和锁定
        log_frame = tk.Frame(self._sidebar_scroll, bg="#2E3440")
        log_frame.pack(fill=tk.X, pady=5)
        
        self._x_log_var = tk.BooleanVar(value=False)
        CTkCheckBox(log_frame, text="X对数", variable=self._x_log_var).pack(side=tk.LEFT, padx=5)
        
        self._y_log_var = tk.BooleanVar(value=False)
        CTkCheckBox(log_frame, text="Y对数", variable=self._y_log_var).pack(side=tk.LEFT, padx=5)
        
        self._zoom_lock_var = tk.BooleanVar(value=False)
        CTkCheckBox(
            self._sidebar_scroll, 
            text="锁定缩放平移", 
            variable=self._zoom_lock_var
        ).pack(pady=5)

    def _build_ml_section(self):
        """构建机器学习区域"""
        CTkLabel(
            self._sidebar_scroll, 
            text="🤖 机器学习", 
            font=("Arial", int(14 * _dpi_scaling_factor), "bold")
        ).pack(pady=(15, 5))
        
        ml_values = ["None", "Trend Line", "Clustering"] if HAS_SKLEARN else ["None"]
        self._ml_var = tk.StringVar(value="None")
        self._ml_menu = CTkOptionMenu(
            self._sidebar_scroll,
            variable=self._ml_var,
            values=ml_values,
            width=int(240 * _dpi_scaling_factor)
        )
        self._ml_menu.pack(pady=(2, 10))
        
        # 实时数据流
        self._streaming_var = tk.BooleanVar(value=False)
        self._streaming_check = CTkCheckBox(
            self._sidebar_scroll,
            text="启用实时数据流",
            variable=self._streaming_var,
            command=self._on_streaming_toggle
        )
        self._streaming_check.pack(pady=5)

    def _build_export_section(self):
        """构建导出设置区域"""
        CTkLabel(
            self._sidebar_scroll, 
            text="💾 导出设置", 
            font=("Arial", int(14 * _dpi_scaling_factor), "bold")
        ).pack(pady=(15, 5))
        
        # DPI 设置
        dpi_frame = tk.Frame(self._sidebar_scroll, bg="#2E3440")
        dpi_frame.pack(fill=tk.X, pady=2)
        
        CTkLabel(dpi_frame, text="DPI:", font=("Arial", int(10 * _dpi_scaling_factor))).pack(side=tk.LEFT, padx=5)
        self._dpi_var = tk.StringVar(value="300")
        self._dpi_entry = CTkEntry(
            dpi_frame, 
            width=int(60 * _dpi_scaling_factor),
            textvariable=self._dpi_var
        )
        self._dpi_entry.pack(side=tk.LEFT, padx=5)
        
        # 透明背景
        self._transparent_var = tk.BooleanVar(value=False)
        CTkCheckBox(
            self._sidebar_scroll,
            text="透明背景 (PNG/SVG)",
            variable=self._transparent_var
        ).pack(pady=5)

    def _build_action_section(self):
        """构建操作按钮区域"""
        CTkLabel(
            self._sidebar_scroll, 
            text="🎯 操作", 
            font=("Arial", int(14 * _dpi_scaling_factor), "bold")
        ).pack(pady=(15, 5))
        
        # 更新按钮
        self._update_btn = CTkButton(
            self._sidebar_scroll,
            text="更新可视化",
            command=self._schedule_update,
            width=int(240 * _dpi_scaling_factor),
            height=int(40 * _dpi_scaling_factor)
        )
        self._update_btn.pack(pady=5)
        
        # 导入数据
        self._import_btn = CTkButton(
            self._sidebar_scroll,
            text="导入数据 (CSV/Excel/JSON)",
            command=self._import_data,
            width=int(240 * _dpi_scaling_factor)
        )
        self._import_btn.pack(pady=3)
        
        # 导出数据集
        self._export_data_btn = CTkButton(
            self._sidebar_scroll,
            text="导出数据集",
            command=self._export_dataset,
            width=int(240 * _dpi_scaling_factor)
        )
        self._export_data_btn.pack(pady=3)
        
        # 导出图表
        self._export_chart_btn = CTkButton(
            self._sidebar_scroll,
            text="导出图表",
            command=self._export_chart,
            width=int(240 * _dpi_scaling_factor)
        )
        self._export_chart_btn.pack(pady=3)
        
        # 批量导出
        self._batch_export_btn = CTkButton(
            self._sidebar_scroll,
            text="批量导出",
            command=self._batch_export,
            width=int(240 * _dpi_scaling_factor)
        )
        self._batch_export_btn.pack(pady=3)

    def _build_project_section(self):
        """构建项目管理区域"""
        CTkLabel(
            self._sidebar_scroll, 
            text="📁 项目管理", 
            font=("Arial", int(14 * _dpi_scaling_factor), "bold")
        ).pack(pady=(15, 5))
        
        # 保存项目
        self._save_project_btn = CTkButton(
            self._sidebar_scroll,
            text="保存项目",
            command=self._save_project,
            width=int(240 * _dpi_scaling_factor)
        )
        self._save_project_btn.pack(pady=3)
        
        # 加载项目
        self._load_project_btn = CTkButton(
            self._sidebar_scroll,
            text="加载项目",
            command=self._load_project,
            width=int(240 * _dpi_scaling_factor)
        )
        self._load_project_btn.pack(pady=3)
        
        # 记录步骤
        self._record_step_btn = CTkButton(
            self._sidebar_scroll,
            text="记录分析步骤",
            command=self._record_analysis_step,
            width=int(240 * _dpi_scaling_factor)
        )
        self._record_step_btn.pack(pady=3)

    def _build_main_content(self):
        """构建主内容区域"""
        # 统计信息区域
        self._stats_frame = CTkScrollableFrame(
            self._main_content,
            bg_color="#4C566A",
            height=int(120 * _dpi_scaling_factor)
        )
        self._stats_frame.pack(side=tk.TOP, fill=tk.X, padx=10, pady=10)
        
        # 图表区域
        self._chart_frame = tk.Frame(self._main_content, bg="#3B4252")
        self._chart_frame.pack(side=tk.TOP, fill=tk.BOTH, expand=True, padx=10, pady=5)
        
        # 工具栏区域
        self._toolbar_frame = tk.Frame(self._main_content, bg="#3B4252")
        self._toolbar_frame.pack(side=tk.BOTTOM, fill=tk.X, padx=10, pady=10)
        
        # 状态栏
        self._status_var = tk.StringVar(value="就绪 | 请先导入数据")
        self._status_label = CTkLabel(
            self._toolbar_frame,
            textvariable=self._status_var,
            font=("Arial", int(10 * _dpi_scaling_factor))
        )
        self._status_label.pack(side=tk.RIGHT, padx=10)

    def _init_chart(self):
        """初始化 Matplotlib 图表"""
        # 创建图形和坐标轴
        self._fig, self._ax = plt.subplots(
            figsize=(10, 6),
            dpi=100,
            constrained_layout=True
        )
        
        # 设置背景色
        self._fig.patch.set_facecolor('#3B4252')
        self._ax.set_facecolor('#4C566A')
        
        # 创建画布
        self._canvas = FigureCanvasTkAgg(self._fig, master=self._chart_frame)
        self._canvas.get_tk_widget().pack(side=tk.TOP, fill=tk.BOTH, expand=True)
        
        # 创建工具栏
        self._toolbar = NavigationToolbar2Tk(self._canvas, self._toolbar_frame)
        self._toolbar.update()
        
        # 初始绘制
        self._canvas.draw()

    def _bind_events(self):
        """绑定事件处理"""
        # 鼠标事件
        self._canvas.mpl_connect('motion_notify_event', self._on_mouse_move)
        self._canvas.mpl_connect('figure_leave_event', self._on_figure_leave)
        self._canvas.mpl_connect('pick_event', self._on_pick)
        
        # 窗口关闭
        self.root.protocol("WM_DELETE_WINDOW", self._on_close)

    # ============================================================
    # 事件处理方法
    # ============================================================
    
    def _on_chart_type_change(self, *args):
        """图表类型改变时的处理"""
        # 可以在这里添加一些即时反馈
        pass

    def _on_streaming_toggle(self):
        """实时数据流开关切换"""
        self._streaming_enabled = self._streaming_var.get()
        
        if self._streaming_enabled and self._streaming_thread is None:
            # 启动数据流线程
            self._streaming_thread = threading.Thread(
                target=self._streaming_worker,
                daemon=True
            )
            self._streaming_thread.start()
            self._update_status("实时数据流已启用")
        elif not self._streaming_enabled:
            self._update_status("实时数据流已暂停")

    def _on_mouse_move(self, event):
        """鼠标移动事件 - 显示悬停提示"""
        if self._is_updating or self.df is None:
            return
        
        # 检查是否在坐标轴内
        if event.inaxes != self._ax:
            self._hide_tooltip()
            return
        
        # 检查缩放锁定 - 锁定时不显示提示以避免干扰
        if self._zoom_lock_var.get():
            self._hide_tooltip()
            return
        
        # 检测是否悬停在数据点上
        hover_index = self._find_hover_point(event)
        
        if hover_index is not None:
            self._show_tooltip(event, hover_index)
        else:
            self._hide_tooltip()

    def _on_figure_leave(self, event):
        """鼠标离开图表区域"""
        self._hide_tooltip()

    def _on_pick(self, event):
        """点击事件处理 - 图例交互"""
        artist = event.artist
        
        # 检查是否点击了图例中的线条
        if artist in self._legend_handles:
            series_name = self._legend_handles[artist]
            self._toggle_series_visibility(series_name)
            return
        
        # 检查是否点击了数据点
        # 这里可以添加数据点点击的处理

    def _on_close(self):
        """窗口关闭处理"""
        # 停止任何后台线程
        self._streaming_enabled = False
        
        # 关闭 Matplotlib 图形
        plt.close('all')
        
        # 销毁窗口
        self.root.destroy()

    # ============================================================
    # 数据导入/导出方法
    # ============================================================
    
    def _import_data(self):
        """导入数据文件"""
        file_path = filedialog.askopenfilename(
            title="选择数据文件",
            filetypes=[
                ("支持的格式", "*.csv *.xlsx *.xls *.json"),
                ("CSV Files", "*.csv"),
                ("Excel Files", "*.xlsx *.xls"),
                ("JSON Files", "*.json"),
                ("All Files", "*.*")
            ]
        )
        
        if not file_path:
            return
        
        try:
            ext = os.path.splitext(file_path)[1].lower()
            
            # 根据扩展名选择读取方式
            if ext == '.csv':
                self.df = pd.read_csv(file_path)
            elif ext in ['.xlsx', '.xls']:
                if ext == '.xlsx' and HAS_OPENPYXL:
                    self.df = pd.read_excel(file_path, engine='openpyxl')
                elif ext == '.xls' and HAS_XLRD:
                    self.df = pd.read_excel(file_path, engine='xlrd')
                else:
                    # 尝试自动检测
                    self.df = pd.read_excel(file_path)
            elif ext == '.json':
                self.df = pd.read_json(file_path)
            else:
                # 尝试所有格式
                for reader in [pd.read_csv, pd.read_excel, pd.read_json]:
                    try:
                        self.df = reader(file_path)
                        break
                    except:
                        continue
                
                if self.df is None:
                    raise ValueError(f"不支持的文件格式: {ext}")
            
            # 更新列信息
            self._update_columns()
            
            # 显示统计信息
            self._show_statistics()
            
            # 记录步骤
            self._add_analysis_step(f"导入数据: {os.path.basename(file_path)}")
            
            # 更新状态
            self._update_status(
                f"已导入: {os.path.basename(file_path)} | "
                f"{len(self.df)} 行, {len(self.columns)} 列"
            )
            
            messagebox.showinfo(
                "成功",
                f"成功导入 {os.path.basename(file_path)}\n"
                f"{len(self.df)} 行, {len(self.columns)} 列"
            )
            
        except Exception as e:
            messagebox.showerror("导入失败", f"错误: {str(e)}")

    def _update_columns(self):
        """更新列信息"""
        if self.df is None:
            return
        
        self.columns = self.df.columns.tolist()
        self.numerical_columns = self.df.select_dtypes(include=[np.number]).columns.tolist()
        self.categorical_columns = self.df.select_dtypes(exclude=[np.number]).columns.tolist()
        
        # 更新下拉菜单
        self._column_menu.configure(values=self.columns)
        if self.columns:
            self._column_var.set(self.columns[0])
            self.chart_config['selected_column'] = self.columns[0]

    def _show_statistics(self):
        """显示数据统计信息"""
        # 清空现有内容
        for widget in self._stats_frame.winfo_children():
            widget.destroy()
        
        if self.df is None:
            return
        
        # 标题
        CTkLabel(
            self._stats_frame,
            text="📊 数据统计概览",
            font=("Arial", int(12 * _dpi_scaling_factor), "bold")
        ).pack(pady=(5, 10))
        
        # 创建统计容器
        stats_container = tk.Frame(self._stats_frame, bg="#4C566A")
        stats_container.pack(fill=tk.X, pady=5)
        
        # 显示数值列统计
        if self.numerical_columns:
            num_label = CTkLabel(
                stats_container,
                text="📈 数值列统计:",
                font=("Arial", int(10 * _dpi_scaling_factor), "bold")
            )
            num_label.pack(anchor=tk.W, padx=10, pady=5)
            
            # 为每个数值列创建统计信息
            for col in self.numerical_columns[:5]:  # 限制显示数量
                stats = self.df[col].describe()
                stats_text = (
                    f"{col}:\n"
                    f"  均值: {stats['mean']:.2f} | "
                    f"标准差: {stats['std']:.2f} | "
                    f"范围: [{stats['min']:.2f}, {stats['max']:.2f}]"
                )
                CTkLabel(
                    stats_container,
                    text=stats_text,
                    font=("Consolas", int(9 * _dpi_scaling_factor)),
                    justify=tk.LEFT
                ).pack(anchor=tk.W, padx=20, pady=2)
            
            if len(self.numerical_columns) > 5:
                CTkLabel(
                    stats_container,
                    text=f"... 还有 {len(self.numerical_columns) - 5} 个数值列",
                    font=("Arial", int(9 * _dpi_scaling_factor))
                ).pack(anchor=tk.W, padx=20, pady=2)
        
        # 显示分类列统计
        if self.categorical_columns:
            cat_label = CTkLabel(
                stats_container,
                text="📊 分类列统计:",
                font=("Arial", int(10 * _dpi_scaling_factor), "bold")
            )
            cat_label.pack(anchor=tk.W, padx=10, pady=(15, 5))
            
            for col in self.categorical_columns[:3]:
                counts = self.df[col].value_counts()
                counts_text = f"{col}: {len(counts)} 个类别"
                CTkLabel(
                    stats_container,
                    text=counts_text,
                    font=("Consolas", int(9 * _dpi_scaling_factor))
                ).pack(anchor=tk.W, padx=20, pady=2)

    def _export_dataset(self):
        """导出数据集"""
        if self.df is None:
            messagebox.showwarning("警告", "请先导入数据")
            return
        
        file_path = filedialog.asksaveasfilename(
            title="导出数据集",
            defaultextension=".csv",
            filetypes=[
                ("CSV Files", "*.csv"),
                ("Excel Files", "*.xlsx"),
                ("JSON Files", "*.json"),
                ("All Files", "*.*")
            ]
        )
        
        if not file_path:
            return
        
        try:
            ext = os.path.splitext(file_path)[1].lower()
            
            if ext == '.csv':
                self.df.to_csv(file_path, index=False, encoding='utf-8-sig')
            elif ext == '.xlsx':
                self.df.to_excel(file_path, index=False, engine='openpyxl')
            elif ext == '.json':
                self.df.to_json(file_path, orient='records', indent=2, force_ascii=False)
            else:
                # 默认 CSV
                self.df.to_csv(file_path, index=False, encoding='utf-8-sig')
            
            self._add_analysis_step(f"导出数据集: {os.path.basename(file_path)}")
            self._update_status(f"已导出: {os.path.basename(file_path)}")
            
            messagebox.showinfo("成功", f"数据集已导出到:\n{file_path}")
            
        except Exception as e:
            messagebox.showerror("导出失败", f"错误: {str(e)}")

    def _export_chart(self):
        """导出当前图表"""
        if self.df is None:
            messagebox.showwarning("警告", "请先导入数据并创建图表")
            return
        
        file_path = filedialog.asksaveasfilename(
            title="导出图表",
            defaultextension=".png",
            filetypes=[
                ("PNG Files", "*.png"),
                ("JPEG Files", "*.jpg"),
                ("PDF Files", "*.pdf"),
                ("SVG Files", "*.svg"),
                ("TIFF Files", "*.tiff"),
                ("All Files", "*.*")
            ]
        )
        
        if not file_path:
            return
        
        try:
            # 获取导出设置
            try:
                dpi = int(self._dpi_var.get())
            except ValueError:
                dpi = 300
            
            transparent = self._transparent_var.get()
            ext = os.path.splitext(file_path)[1].lower()
            
            # 准备保存参数
            save_kwargs = {
                'dpi': dpi,
                'bbox_inches': 'tight',
                'facecolor': self._fig.get_facecolor(),
                'edgecolor': 'none'
            }
            
            # 透明背景（仅支持 PNG 和 SVG）
            if transparent and ext in ['.png', '.svg']:
                save_kwargs['transparent'] = True
                save_kwargs.pop('facecolor', None)
            
            # 根据格式保存
            if ext == '.svg':
                self._fig.savefig(file_path, format='svg', **save_kwargs)
            elif ext in ['.tiff', '.tif']:
                self._fig.savefig(file_path, format='tiff', **save_kwargs)
            else:
                self._fig.savefig(file_path, **save_kwargs)
            
            self._add_analysis_step(
                f"导出图表: {os.path.basename(file_path)} (DPI: {dpi})"
            )
            self._update_status(f"已导出图表: {os.path.basename(file_path)} (DPI: {dpi})")
            
            messagebox.showinfo(
                "成功",
                f"图表已导出到:\n{file_path}\n"
                f"分辨率: {dpi} DPI"
            )
            
        except Exception as e:
            messagebox.showerror("导出失败", f"错误: {str(e)}")

    def _batch_export(self):
        """批量导出图表"""
        if self.df is None:
            messagebox.showwarning("警告", "请先导入数据")
            return
        
        if not self.numerical_columns:
            messagebox.showwarning("警告", "没有数值列可以导出")
            return
        
        # 选择导出目录
        export_dir = filedialog.askdirectory(title="选择导出目录")
        if not export_dir:
            return
        
        # 显示批量导出设置对话框
        self._show_batch_export_dialog(export_dir)

    def _show_batch_export_dialog(self, export_dir):
        """显示批量导出设置对话框"""
        dialog = CTkToplevel(self.root)
        dialog.title("批量导出设置")
        dialog.geometry(f"{int(450 * _dpi_scaling_factor)}x{int(550 * _dpi_scaling_factor)}")
        dialog.transient(self.root)
        dialog.grab_set()
        
        # 标题
        CTkLabel(
            dialog,
            text="批量导出图表设置",
            font=("Arial", int(16 * _dpi_scaling_factor), "bold")
        ).pack(pady=15)
        
        # 选择列
        CTkLabel(
            dialog,
            text="选择数值列 (全选):",
            font=("Arial", int(11 * _dpi_scaling_factor))
        ).pack(pady=(10, 5))
        
        columns_frame = CTkScrollableFrame(dialog, height=int(100 * _dpi_scaling_factor))
        columns_frame.pack(pady=5, padx=20, fill=tk.X)
        
        column_vars = {}
        for col in self.numerical_columns:
            var = tk.BooleanVar(value=True)
            CTkCheckBox(columns_frame, text=col, variable=var).pack(anchor=tk.W, pady=2)
            column_vars[col] = var
        
        # 选择图表类型
        CTkLabel(
            dialog,
            text="选择图表类型:",
            font=("Arial", int(11 * _dpi_scaling_factor))
        ).pack(pady=(15, 5))
        
        chart_frame = tk.Frame(dialog)
        chart_frame.pack(pady=5)
        
        chart_vars = {}
        chart_types = ["Line Graph", "Bar Chart", "Scatter Plot", "Histogram", "Area Chart"]
        for i, chart_type in enumerate(chart_types):
            var = tk.BooleanVar(value=True)
            CTkCheckBox(chart_frame, text=chart_type, variable=var).grid(
                row=i // 3, column=i % 3, padx=5, pady=2, sticky=tk.W
            )
            chart_vars[chart_type] = var
        
        # 选择导出格式
        CTkLabel(
            dialog,
            text="选择导出格式:",
            font=("Arial", int(11 * _dpi_scaling_factor))
        ).pack(pady=(15, 5))
        
        format_frame = tk.Frame(dialog)
        format_frame.pack(pady=5)
        
        format_vars = {}
        for fmt_name, fmt_info in self.EXPORT_FORMATS.items():
            var = tk.BooleanVar(value=(fmt_name == "PNG"))
            CTkCheckBox(format_frame, text=fmt_name, variable=var).pack(side=tk.LEFT, padx=5)
            format_vars[fmt_info['ext']] = var
        
        # DPI 设置
        CTkLabel(
            dialog,
            text="导出 DPI:",
            font=("Arial", int(11 * _dpi_scaling_factor))
        ).pack(pady=(15, 5))
        
        dpi_var = tk.StringVar(value="300")
        CTkEntry(dialog, width=int(80 * _dpi_scaling_factor), textvariable=dpi_var).pack(pady=5)
        
        # 按钮框架
        button_frame = tk.Frame(dialog)
        button_frame.pack(pady=20)
        
        def on_export():
            # 获取选择
            selected_columns = [col for col, var in column_vars.items() if var.get()]
            selected_charts = [chart for chart, var in chart_vars.items() if var.get()]
            selected_formats = [fmt for fmt, var in format_vars.items() if var.get()]
            
            if not selected_columns:
                messagebox.showwarning("警告", "请至少选择一列")
                return
            if not selected_charts:
                messagebox.showwarning("警告", "请至少选择一种图表类型")
                return
            if not selected_formats:
                messagebox.showwarning("警告", "请至少选择一种导出格式")
                return
            
            try:
                dpi = int(dpi_var.get())
            except ValueError:
                dpi = 300
            
            dialog.destroy()
            self._do_batch_export(
                export_dir, selected_columns, selected_charts, selected_formats, dpi
            )
        
        CTkButton(
            button_frame,
            text="开始导出",
            command=on_export,
            width=int(100 * _dpi_scaling_factor)
        ).pack(side=tk.LEFT, padx=10)
        
        CTkButton(
            button_frame,
            text="取消",
            command=dialog.destroy,
            width=int(100 * _dpi_scaling_factor)
        ).pack(side=tk.LEFT, padx=10)

    def _do_batch_export(self, export_dir, columns, chart_types, formats, dpi):
        """执行批量导出"""
        total = len(columns) * len(chart_types) * len(formats)
        current = 0
        errors = []
        
        # 保存当前状态
        original_chart_type = self._chart_type_var.get()
        original_column = self._column_var.get()
        
        try:
            for column in columns:
                self._column_var.set(column)
                
                for chart_type in chart_types:
                    self._chart_type_var.set(chart_type)
                    
                    # 强制更新图表
                    self._update_chart_force()
                    
                    for fmt in formats:
                        current += 1
                        filename = f"{column}_{chart_type.replace(' ', '_')}{fmt}"
                        file_path = os.path.join(export_dir, filename)
                        
                        try:
                            save_kwargs = {
                                'dpi': dpi,
                                'bbox_inches': 'tight',
                                'facecolor': self._fig.get_facecolor()
                            }
                            
                            if fmt == '.svg':
                                self._fig.savefig(file_path, format='svg', **save_kwargs)
                            elif fmt in ['.tiff', '.tif']:
                                self._fig.savefig(file_path, format='tiff', **save_kwargs)
                            else:
                                self._fig.savefig(file_path, **save_kwargs)
                            
                            self._update_status(f"批量导出中: {current}/{total} - {filename}")
                            self.root.update()
                            
                        except Exception as e:
                            errors.append(f"{filename}: {str(e)}")
            
            # 恢复原始状态
            self._chart_type_var.set(original_chart_type)
            if original_column in self.columns:
                self._column_var.set(original_column)
            self._update_chart_force()
            
            # 显示结果
            if errors:
                error_msg = "\n".join(errors[:10])
                if len(errors) > 10:
                    error_msg += f"\n... 还有 {len(errors) - 10} 个错误"
                messagebox.showwarning(
                    "完成",
                    f"批量导出完成，但有 {len(errors)} 个错误:\n{error_msg}"
                )
            else:
                messagebox.showinfo(
                    "成功",
                    f"批量导出完成!\n"
                    f"共导出 {total} 个文件到:\n{export_dir}"
                )
            
            self._add_analysis_step(f"批量导出: {total} 个图表到 {export_dir}")
            self._update_status(f"批量导出完成: {total} 个文件")
            
        except Exception as e:
            messagebox.showerror("导出失败", f"错误: {str(e)}")

    # ============================================================
    # 图表绘制方法
    # ============================================================
    
    def _schedule_update(self):
        """调度更新（带冷却机制）"""
        if self._is_updating:
            self._update_scheduled = True
            return
        
        # 检查冷却时间
        current_time = time.time() * 1000
        if current_time - self._last_update_time < self._update_cooldown:
            if not self._update_scheduled:
                self._update_scheduled = True
                self.root.after(
                    int(self._update_cooldown - (current_time - self._last_update_time)),
                    self._execute_update
                )
            return
        
        self._execute_update()

    def _execute_update(self):
        """执行实际的更新"""
        if self._is_updating:
            return
        
        self._is_updating = True
        self._update_scheduled = False
        self._last_update_time = time.time() * 1000
        
        try:
            self._update_chart_force()
        finally:
            self._is_updating = False
            
            # 检查是否有等待的更新
            if self._update_scheduled:
                self.root.after(10, self._execute_update)

    def _update_chart_force(self):
        """强制更新图表（无冷却）"""
        if self.df is None:
            messagebox.showwarning("警告", "请先导入数据")
            return
        
        # 获取配置
        selected_column = self._column_var.get()
        if not selected_column or selected_column not in self.df.columns:
            messagebox.showwarning("警告", "请选择有效的列")
            return
        
        chart_type = self._chart_type_var.get()
        ml_option = self._ml_var.get()
        
        # 更新配置存储
        self.chart_config.update({
            'chart_type': chart_type,
            'selected_column': selected_column,
            'ml_option': ml_option
        })
        
        # 从 UI 更新坐标轴配置
        self._update_axis_config_from_ui()
        
        # 清空坐标轴
        self._ax.clear()
        self._plot_elements.clear()
        self._legend_handles.clear()
        
        # 获取数据
        data = self.df[selected_column]
        
        # 应用坐标轴设置
        self._apply_axis_settings()
        
        # 根据图表类型绘制
        self._plot_by_type(chart_type, data, selected_column)
        
        # 应用机器学习（如果启用）
        if HAS_SKLEARN:
            self._apply_ml(ml_option, data)
        
        # 设置图表样式
        self._set_chart_style(chart_type, selected_column)
        
        # 创建图例（必须在所有绘图之后）
        self._create_legend()
        
        # 重绘
        self._canvas.draw()
        
        # 记录步骤
        self._add_analysis_step(f"更新可视化: {chart_type} - {selected_column}")
        self._update_status(f"已更新 | {chart_type} - {selected_column} | 数据点: {len(data)}")

    def _update_axis_config_from_ui(self):
        """从 UI 更新坐标轴配置"""
        # X 轴范围
        try:
            x_min = self._x_min_entry.get().strip()
            x_max = self._x_max_entry.get().strip()
            self.axis_config['x_min'] = float(x_min) if x_min else None
            self.axis_config['x_max'] = float(x_max) if x_max else None
        except ValueError:
            pass
        
        # Y 轴范围
        try:
            y_min = self._y_min_entry.get().strip()
            y_max = self._y_max_entry.get().strip()
            self.axis_config['y_min'] = float(y_min) if y_min else None
            self.axis_config['y_max'] = float(y_max) if y_max else None
        except ValueError:
            pass
        
        # 对数轴和锁定
        self.axis_config['x_log'] = self._x_log_var.get()
        self.axis_config['y_log'] = self._y_log_var.get()
        self.axis_config['zoom_locked'] = self._zoom_lock_var.get()

    def _apply_axis_settings(self):
        """应用坐标轴设置"""
        # 设置轴范围
        if self.axis_config['x_min'] is not None and self.axis_config['x_max'] is not None:
            self._ax.set_xlim(self.axis_config['x_min'], self.axis_config['x_max'])
        
        if self.axis_config['y_min'] is not None and self.axis_config['y_max'] is not None:
            self._ax.set_ylim(self.axis_config['y_min'], self.axis_config['y_max'])
        
        # 设置对数轴
        if self.axis_config['x_log']:
            self._ax.set_xscale('log')
        else:
            self._ax.set_xscale('linear')
        
        if self.axis_config['y_log']:
            self._ax.set_yscale('log')
        else:
            self._ax.set_yscale('linear')

    def _plot_by_type(self, chart_type, data, column_name):
        """根据图表类型绘制"""
        chart_info = self.CHART_TYPES.get(chart_type, self.CHART_TYPES["Line Graph"])
        color = chart_info["color"]
        
        # 统一设置 label
        series_label = column_name
        
        if chart_type == "Line Graph":
            line, = self._ax.plot(
                data,
                marker='o',
                color=color,
                linewidth=2,
                markersize=6,
                label=series_label,
                picker=5,
                alpha=0.9
            )
            self._plot_elements['main'] = line
            self._plot_elements['main_type'] = 'line'
            
        elif chart_type == "Bar Chart":
            bars = self._ax.bar(
                range(len(data)),
                data,
                color=color,
                edgecolor='#4C566A',
                alpha=0.85,
                label=series_label
            )
            self._plot_elements['main'] = bars
            self._plot_elements['main_type'] = 'bar'
            
        elif chart_type == "Pie Chart":
            if data.dtype == "object":
                counts = data.value_counts()
                wedges, texts, autotexts = self._ax.pie(
                    counts,
                    labels=counts.index,
                    autopct='%1.1f%%',
                    startangle=90,
                    colors=plt.cm.tab20.colors
                )
            else:
                wedges, texts, autotexts = self._ax.pie(
                    data,
                    labels=[f"Data {i+1}" for i in range(len(data))],
                    autopct='%1.1f%%',
                    startangle=90,
                    colors=plt.cm.tab20.colors
                )
            self._plot_elements['main'] = wedges
            self._plot_elements['main_type'] = 'pie'
            
        elif chart_type == "Scatter Plot":
            if len(self.df.columns) > 1:
                x_column = self.df.columns[0]
                x_data = self.df[x_column]
            else:
                x_column = "Index"
                x_data = range(len(data))
            
            scatter = self._ax.scatter(
                x_data,
                data,
                color=color,
                s=50,
                alpha=0.7,
                label=series_label,
                picker=5,
                edgecolors='white',
                linewidths=0.5
            )
            self._plot_elements['main'] = scatter
            self._plot_elements['main_type'] = 'scatter'
            self.chart_config['xlabel'] = x_column
            
        elif chart_type == "Histogram":
            n, bins, patches = self._ax.hist(
                data,
                bins='auto',
                color=color,
                edgecolor='#4C566A',
                alpha=0.7,
                label=series_label
            )
            self._plot_elements['main'] = patches
            self._plot_elements['main_type'] = 'histogram'
            
        elif chart_type == "Area Chart":
            # 先绘制填充区域
            area = self._ax.fill_between(
                range(len(data)),
                data,
                color=color,
                alpha=0.4
            )
            # 再绘制边界线
            line, = self._ax.plot(
                data,
                color=color,
                linewidth=2,
                label=series_label
            )
            self._plot_elements['main'] = [area, line]
            self._plot_elements['main_type'] = 'area'

    def _apply_ml(self, ml_option, data):
        """应用机器学习"""
        if ml_option == "None" or len(data) < 2:
            return
        
        try:
            X = np.array(range(len(data))).reshape(-1, 1)
            y = np.array(data)
            
            if ml_option == "Trend Line":
                model = LinearRegression()
                model.fit(X, y)
                trend = model.predict(X)
                
                line, = self._ax.plot(
                    X, trend,
                    color='#BF616A',
                    linestyle='--',
                    linewidth=2,
                    label="Trend Line (趋势线)",
                    alpha=0.9
                )
                self._plot_elements['trend'] = line
                
            elif ml_option == "Clustering":
                # 清除之前的绘图，重新绘制聚类结果
                self._ax.clear()
                self._plot_elements.clear()
                
                kmeans = KMeans(n_clusters=2, random_state=42, n_init=10)
                kmeans.fit(X)
                clusters = kmeans.predict(X)
                
                # 绘制聚类结果
                scatter = self._ax.scatter(
                    range(len(data)),
                    data,
                    c=clusters,
                    cmap='viridis',
                    s=50,
                    alpha=0.7,
                    picker=5
                )
                self._plot_elements['main'] = scatter
                self._plot_elements['main_type'] = 'scatter'
                
                # 添加图例
                unique_clusters = np.unique(clusters)
                handles = [
                    plt.Line2D(
                        [0], [0],
                        marker='o',
                        color='w',
                        markerfacecolor=plt.cm.viridis(i / max(unique_clusters)),
                        markersize=10,
                        label=f"Cluster {i+1}"
                    )
                    for i in unique_clusters
                ]
                self._ax.legend(handles=handles)
                
        except Exception as e:
            print(f"ML 应用警告: {e}")

    def _set_chart_style(self, chart_type, column_name):
        """设置图表样式"""
        # 标题
        self._ax.set_title(
            f"{chart_type} ({column_name})",
            color='#ECEFF4',
            fontsize=14,
            fontweight='bold',
            pad=15
        )
        
        # 轴标签
        if chart_type == "Scatter Plot" and self.chart_config.get('xlabel'):
            self._ax.set_xlabel(
                self.chart_config['xlabel'],
                color='#D8DEE9',
                fontsize=11,
                labelpad=10
            )
        else:
            self._ax.set_xlabel(
                "Index" if chart_type != "Histogram" else column_name,
                color='#D8DEE9',
                fontsize=11,
                labelpad=10
            )
        
        if chart_type != "Pie Chart":
            self._ax.set_ylabel(
                "Frequency" if chart_type == "Histogram" else column_name,
                color='#D8DEE9',
                fontsize=11,
                labelpad=10
            )
        
        # 刻度颜色
        self._ax.tick_params(axis='x', colors='#D8DEE9', labelsize=10)
        self._ax.tick_params(axis='y', colors='#D8DEE9', labelsize=10)
        
        # 边框颜色
        for spine in self._ax.spines.values():
            spine.set_color('#D8DEE9')
            spine.set_linewidth(1)
        
        # 网格
        if chart_type != "Pie Chart":
            self._ax.grid(
                True,
                linestyle='--',
                alpha=0.3,
                color='#D8DEE9'
            )

    def _create_legend(self):
        """创建图例（必须在所有绘图之后调用）"""
        chart_type = self._chart_type_var.get()
        
        # 饼图不需要图例
        if chart_type == "Pie Chart":
            return
        
        # 检查是否有可用于图例的元素
        if 'main' not in self._plot_elements:
            return
        
        # 获取图例 handles 和 labels
        handles = []
        labels = []
        
        # 主数据系列
        main_element = self._plot_elements.get('main')
        if main_element is not None:
            # 根据类型获取 handle
            if isinstance(main_element, (Line2D, PatchCollection, PathCollection)):
                handles.append(main_element)
                # 尝试获取 label
                if hasattr(main_element, 'get_label'):
                    label = main_element.get_label()
                    if label and not label.startswith('_'):
                        labels.append(label)
                    else:
                        labels.append(self._column_var.get())
            elif isinstance(main_element, list):
                # 面积图：使用线作为 legend handle
                for elem in main_element:
                    if isinstance(elem, Line2D):
                        handles.append(elem)
                        if hasattr(elem, 'get_label'):
                            label = elem.get_label()
                            if label and not label.startswith('_'):
                                labels.append(label)
                            else:
                                labels.append(self._column_var.get())
                        break
        
        # 趋势线
        if 'trend' in self._plot_elements:
            trend_line = self._plot_elements['trend']
            handles.append(trend_line)
            if hasattr(trend_line, 'get_label'):
                label = trend_line.get_label()
                labels.append(label if label else "Trend Line")
        
        # 如果没有有效的 handles，返回
        if not handles or not labels:
            return
        
        # 创建图例
        try:
            self._legend = self._ax.legend(
                handles=handles,
                labels=labels,
                loc='best',
                facecolor='#4C566A',
                edgecolor='#D8DEE9',
                labelcolor='#ECEFF4',
                fontsize=10,
                framealpha=0.95,
                borderpad=1,
                fancybox=True
            )
            
            # 使图例可点击
            if self._legend:
                for legend_line, orig_handle in zip(self._legend.get_lines(), handles):
                    if legend_line and orig_handle:
                        # 设置可拾取
                        legend_line.set_picker(5)
                        # 存储映射
                        self._legend_handles[legend_line] = 'main' if legend_line == self._legend.get_lines()[0] else 'trend'
                        
        except Exception as e:
            print(f"图例创建警告: {e}")

    # ============================================================
    # 交互方法
    # ============================================================
    
    def _find_hover_point(self, event):
        """查找鼠标悬停的数据点"""
        if 'main' not in self._plot_elements:
            return None
        
        element = self._plot_elements['main']
        element_type = self._plot_elements.get('main_type', '')
        
        try:
            if element_type == 'line':
                # 折线图
                if hasattr(element, 'contains'):
                    contains, attr = element.contains(event)
                    if contains and 'ind' in attr:
                        ind = attr['ind']
                        if len(ind) > 0:
                            return ind[0]
            
            elif element_type == 'scatter':
                # 散点图
                if hasattr(element, 'contains'):
                    contains, attr = element.contains(event)
                    if contains and 'ind' in attr:
                        ind = attr['ind']
                        if len(ind) > 0:
                            return ind[0]
            
            elif element_type == 'bar':
                # 柱状图 - 检查鼠标是否在任何柱子内
                for i, patch in enumerate(element):
                    if hasattr(patch, 'contains'):
                        contains, _ = patch.contains(event)
                        if contains:
                            return i
            
            elif element_type in ['area', 'histogram']:
                # 面积图和直方图 - 简化处理
                if 'main' in self._plot_elements:
                    # 对于面积图，尝试使用线元素
                    if isinstance(self._plot_elements['main'], list):
                        for elem in self._plot_elements['main']:
                            if isinstance(elem, Line2D) and hasattr(elem, 'contains'):
                                contains, attr = elem.contains(event)
                                if contains and 'ind' in attr:
                                    ind = attr['ind']
                                    if len(ind) > 0:
                                        return ind[0]
        
        except Exception as e:
            pass
        
        return None

    def _show_tooltip(self, event, index):
        """显示悬停提示"""
        # 如果索引没有变化，不更新
        if index == self._current_hover_index and self._tooltip_window is not None:
            return
        
        self._current_hover_index = index
        
        # 销毁旧的提示窗口
        self._hide_tooltip()
        
        # 确保索引有效
        if self.df is None or index >= len(self.df):
            return
        
        # 获取数据
        column_name = self._column_var.get()
        value = self.df[column_name].iloc[index]
        
        # 构建提示文本
        tooltip_lines = [
            f"索引: {index}",
            f"列: {column_name}",
            f"值: {value:.4f}" if isinstance(value, (int, float, np.number)) else f"值: {value}"
        ]
        
        # 添加完整行数据
        if index < len(self.df):
            row_data = self.df.iloc[index]
            tooltip_lines.append("")
            tooltip_lines.append("行数据:")
            for col, val in row_data.items():
                if col != column_name:
                    if isinstance(val, (int, float, np.number)):
                        tooltip_lines.append(f"  {col}: {val:.4f}")
                    else:
                        tooltip_lines.append(f"  {col}: {val}")
        
        tooltip_text = "\n".join(tooltip_lines)
        
        # 创建提示窗口
        self._tooltip_window = tk.Toplevel(self.root)
        self._tooltip_window.wm_overrideredirect(True)
        
        # 计算位置（避免超出屏幕）
        x = event.x + 15
        y = event.y + 15
        
        # 检查屏幕边界
        screen_width = self.root.winfo_screenwidth()
        screen_height = self.root.winfo_screenheight()
        
        # 估算窗口大小
        estimated_width = 250
        estimated_height = len(tooltip_lines) * 20 + 20
        
        if x + estimated_width > screen_width:
            x = event.x - estimated_width - 15
        if y + estimated_height > screen_height:
            y = event.y - estimated_height - 15
        
        self._tooltip_window.wm_geometry(f"+{x}+{y}")
        
        # 创建标签
        label = tk.Label(
            self._tooltip_window,
            text=tooltip_text,
            bg="#2E3440",
            fg="#ECEFF4",
            font=("Consolas", int(9 * _dpi_scaling_factor)),
            padx=10,
            pady=8,
            justify=tk.LEFT,
            relief=tk.SOLID,
            borderwidth=1
        )
        label.pack()

    def _hide_tooltip(self):
        """隐藏悬停提示"""
        if self._tooltip_window is not None:
            try:
                self._tooltip_window.destroy()
            except:
                pass
            self._tooltip_window = None
            self._current_hover_index = None

    def _toggle_series_visibility(self, series_name):
        """切换数据系列的可见性"""
        # 确定要切换的元素
        if series_name == 'main':
            element = self._plot_elements.get('main')
        elif series_name == 'trend':
            element = self._plot_elements.get('trend')
        else:
            return
        
        if element is None:
            return
        
        # 切换可见性
        try:
            if isinstance(element, list):
                # 面积图：切换所有元素
                current_visible = None
                for elem in element:
                    if hasattr(elem, 'get_visible'):
                        current_visible = elem.get_visible()
                        break
                
                if current_visible is not None:
                    new_visible = not current_visible
                    for elem in element:
                        if hasattr(elem, 'set_visible'):
                            elem.set_visible(new_visible)
                    
                    # 更新图例
                    self._update_legend_visibility(series_name, new_visible)
            
            elif hasattr(element, 'get_visible'):
                # 单个元素
                current_visible = element.get_visible()
                new_visible = not current_visible
                element.set_visible(new_visible)
                
                # 更新图例
                self._update_legend_visibility(series_name, new_visible)
            
            # 重绘
            self._canvas.draw()
            
            # 更新状态
            status = "显示" if new_visible else "隐藏"
            self._update_status(f"{status}: {series_name}")
            
        except Exception as e:
            print(f"切换可见性警告: {e}")

    def _update_legend_visibility(self, series_name, visible):
        """更新图例项的可见性指示"""
        if self._legend is None:
            return
        
        # 找到对应的图例项并更新透明度
        for legend_line, name in self._legend_handles.items():
            if name == series_name:
                legend_line.set_alpha(1.0 if visible else 0.3)
                break

    # ============================================================
    # 项目管理方法
    # ============================================================
    
    def _save_project(self):
        """保存项目"""
        file_path = filedialog.asksaveasfilename(
            title="保存项目",
            defaultextension=".dvproj",
            filetypes=[
                ("Data Visualization Project", "*.dvproj"),
                ("All Files", "*.*")
            ]
        )
        
        if not file_path:
            return
        
        try:
            # 确保配置是最新的
            self._update_axis_config_from_ui()
            
            # 准备项目数据
            project_data = {
                'version': '1.0',
                'save_time': datetime.datetime.now().isoformat(),
                'chart_config': self.chart_config.copy(),
                'axis_config': self.axis_config.copy(),
                'export_config': {
                    'dpi': int(self._dpi_var.get()) if self._dpi_var.get().isdigit() else 300,
                    'transparent': self._transparent_var.get()
                },
                'analysis_steps': self.analysis_steps.copy()
            }
            
            # 保存数据（如果有）
            if self.df is not None:
                project_data['data'] = {
                    'columns': self.columns,
                    'numerical_columns': self.numerical_columns,
                    'categorical_columns': self.categorical_columns,
                    'data_csv': self.df.to_csv(index=False)
                }
            
            # 保存为 JSON
            with open(file_path, 'w', encoding='utf-8') as f:
                json.dump(project_data, f, indent=2, ensure_ascii=False)
            
            self.project_file = file_path
            self._add_analysis_step(f"保存项目: {os.path.basename(file_path)}")
            self._update_status(f"项目已保存: {os.path.basename(file_path)}")
            
            messagebox.showinfo("成功", f"项目已保存到:\n{file_path}")
            
        except Exception as e:
            messagebox.showerror("保存失败", f"错误: {str(e)}")

    def _load_project(self):
        """加载项目"""
        file_path = filedialog.askopenfilename(
            title="加载项目",
            filetypes=[
                ("Data Visualization Project", "*.dvproj"),
                ("All Files", "*.*")
            ]
        )
        
        if not file_path:
            return
        
        try:
            # 读取项目文件
            with open(file_path, 'r', encoding='utf-8') as f:
                project_data = json.load(f)
            
            # 恢复配置
            if 'chart_config' in project_data:
                self.chart_config = project_data['chart_config']
            
            if 'axis_config' in project_data:
                self.axis_config = project_data['axis_config']
                
                # 更新 UI
                if self.axis_config.get('x_min') is not None:
                    self._x_min_entry.delete(0, tk.END)
                    self._x_min_entry.insert(0, str(self.axis_config['x_min']))
                if self.axis_config.get('x_max') is not None:
                    self._x_max_entry.delete(0, tk.END)
                    self._x_max_entry.insert(0, str(self.axis_config['x_max']))
                if self.axis_config.get('y_min') is not None:
                    self._y_min_entry.delete(0, tk.END)
                    self._y_min_entry.insert(0, str(self.axis_config['y_min']))
                if self.axis_config.get('y_max') is not None:
                    self._y_max_entry.delete(0, tk.END)
                    self._y_max_entry.insert(0, str(self.axis_config['y_max']))
                
                self._x_log_var.set(self.axis_config.get('x_log', False))
                self._y_log_var.set(self.axis_config.get('y_log', False))
                self._zoom_lock_var.set(self.axis_config.get('zoom_locked', False))
            
            if 'export_config' in project_data:
                export_cfg = project_data['export_config']
                self._dpi_var.set(str(export_cfg.get('dpi', 300)))
                self._transparent_var.set(export_cfg.get('transparent', False))
            
            if 'analysis_steps' in project_data:
                self.analysis_steps = project_data['analysis_steps']
            
            # 恢复数据
            if 'data' in project_data:
                data_info = project_data['data']
                from io import StringIO
                self.df = pd.read_csv(StringIO(data_info['data_csv']))
                self.columns = data_info['columns']
                self.numerical_columns = data_info['numerical_columns']
                self.categorical_columns = data_info['categorical_columns']
                
                # 更新 UI
                self._column_menu.configure(values=self.columns)
                if self.columns:
                    self._column_var.set(self.columns[0])
                
                # 显示统计信息
                self._show_statistics()
            
            # 恢复图表配置
            if self.chart_config.get('chart_type'):
                self._chart_type_var.set(self.chart_config['chart_type'])
            if self.chart_config.get('ml_option'):
                self._ml_var.set(self.chart_config['ml_option'])
            
            # 更新可视化
            if self.df is not None:
                self._update_chart_force()
            
            self.project_file = file_path
            self._add_analysis_step(f"加载项目: {os.path.basename(file_path)}")
            self._update_status(f"项目已加载: {os.path.basename(file_path)}")
            
            messagebox.showinfo(
                "成功",
                f"项目已成功加载:\n{file_path}\n\n所有配置和数据已恢复!"
            )
            
        except Exception as e:
            messagebox.showerror("加载失败", f"错误: {str(e)}")

    def _record_analysis_step(self):
        """记录分析步骤"""
        dialog = CTkToplevel(self.root)
        dialog.title("记录分析步骤")
        dialog.geometry(f"{int(400 * _dpi_scaling_factor)}x{int(300 * _dpi_scaling_factor)}")
        dialog.transient(self.root)
        dialog.grab_set()
        
        # 标题
        CTkLabel(
            dialog,
            text="记录当前分析步骤",
            font=("Arial", int(14 * _dpi_scaling_factor), "bold")
        ).pack(pady=10)
        
        # 步骤描述
        CTkLabel(
            dialog,
            text="步骤描述:",
            font=("Arial", int(12 * _dpi_scaling_factor))
        ).pack(pady=(10, 5))
        
        desc_text = tk.Text(
            dialog,
            height=8,
            width=45,
            font=("Arial", int(11 * _dpi_scaling_factor))
        )
        desc_text.pack(pady=5, padx=20)
        
        # 自动生成的描述
        auto_desc = f"时间: {datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n"
        if self.df is not None:
            auto_desc += f"数据: {len(self.df)} 行, {len(self.columns)} 列\n"
            auto_desc += f"当前列: {self._column_var.get()}\n"
            auto_desc += f"图表类型: {self._chart_type_var.get()}\n"
            auto_desc += f"机器学习: {self._ml_var.get()}"
        
        desc_text.insert(tk.END, auto_desc)
        
        # 按钮框架
        button_frame = tk.Frame(dialog)
        button_frame.pack(pady=20)
        
        def on_save():
            description = desc_text.get("1.0", tk.END).strip()
            if description:
                self._add_analysis_step(description)
                dialog.destroy()
                messagebox.showinfo("成功", "分析步骤已记录!")
            else:
                messagebox.showwarning("警告", "请输入步骤描述")
        
        CTkButton(
            button_frame,
            text="保存",
            command=on_save,
            width=int(100 * _dpi_scaling_factor)
        ).pack(side=tk.LEFT, padx=10)
        
        CTkButton(
            button_frame,
            text="取消",
            command=dialog.destroy,
            width=int(100 * _dpi_scaling_factor)
        ).pack(side=tk.LEFT, padx=10)

    def _add_analysis_step(self, description):
        """添加分析步骤"""
        step = {
            'timestamp': datetime.datetime.now().isoformat(),
            'description': description
        }
        self.analysis_steps.append(step)
        
        # 限制步骤数量
        if len(self.analysis_steps) > 100:
            self.analysis_steps = self.analysis_steps[-100:]

    def _streaming_worker(self):
        """实时数据流工作线程"""
        while self._streaming_enabled:
            try:
                if self.df is not None and len(self.numerical_columns) > 0:
                    col = self.numerical_columns[0]
                    
                    # 检查当前列是否是数值列
                    current_col = self._column_var.get()
                    if current_col in self.numerical_columns:
                        col = current_col
                    
                    # 获取最后一个值并添加随机变化
                    last_value = self.df[col].iloc[-1]
                    new_value = last_value + random.uniform(-5, 5)
                    
                    # 创建新行
                    new_row = {}
                    for c in self.columns:
                        if c in self.numerical_columns:
                            new_row[c] = new_value + random.uniform(-2, 2)
                        else:
                            # 对于分类列，随机选择一个值
                            if c in self.df.columns:
                                new_row[c] = random.choice(self.df[c].unique())
                            else:
                                new_row[c] = "Unknown"
                    
                    # 添加到 DataFrame
                    self.df = pd.concat([
                        self.df,
                        pd.DataFrame([new_row])
                    ], ignore_index=True)
                    
                    # 限制数据点数量
                    if len(self.df) > 100:
                        self.df = self.df.iloc[-100:]
                    
                    # 使用 after 调度更新（在主线程中执行）
                    self.root.after(0, self._schedule_update)
                    
            except Exception as e:
                print(f"数据流错误: {e}")
            
            # 等待一段时间
            time.sleep(1.0)

    def _update_status(self, message):
        """更新状态消息"""
        try:
            self._status_var.set(message)
        except:
            pass


# ============================================================
# 主程序入口
# ============================================================

def main():
    """主函数"""
    # 设置 CustomTkinter 主题
    try:
        import customtkinter
        customtkinter.set_appearance_mode("dark")
        customtkinter.set_default_color_theme("blue")
    except Exception as e:
        print(f"主题设置警告: {e}")
    
    # 创建根窗口
    root = CTk()
    
    # 创建应用实例
    app = ModernDataVisualizationApp(root)
    
    # 运行主循环
    root.mainloop()


if __name__ == "__main__":
    main()
