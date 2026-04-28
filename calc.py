import tkinter as tk
from tkinter import filedialog, messagebox
from customtkinter import CTk, CTkEntry, CTkButton, CTkLabel, CTkOptionMenu, CTkCheckBox, CTkScrollableFrame, CTkToplevel, CTkTabview
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg, NavigationToolbar2Tk
from matplotlib.backend_bases import MouseButton
import pandas as pd
import numpy as np
from sklearn.linear_model import LinearRegression
from sklearn.cluster import KMeans
import random
import threading
import time
import os
import json
import pickle
import sys
import datetime

# 解决 Windows DPI 问题
if sys.platform == "win32":
    import ctypes
    from ctypes import wintypes
    
    # 尝试设置 DPI 感知
    try:
        # Windows 10 1607 及以上版本
        ctypes.windll.shcore.SetProcessDpiAwareness(2)  # PROCESS_PER_MONITOR_DPI_AWARE
    except Exception:
        try:
            # Windows 8.1 及以上版本
            ctypes.windll.user32.SetProcessDPIAware()
        except Exception:
            pass
    
    # 修复 CustomTkinter 在高 DPI 下的缩放问题
    try:
        # 获取当前 DPI
        user32 = ctypes.windll.user32
        user32.SetProcessDPIAware()
        LOGPIXELSX = 88
        hdc = user32.GetDC(0)
        dpi = ctypes.windll.gdi32.GetDeviceCaps(hdc, LOGPIXELSX)
        user32.ReleaseDC(0, hdc)
        scaling_factor = dpi / 96.0
    except Exception:
        scaling_factor = 1.0
else:
    scaling_factor = 1.0

class ModernDataVisualizationApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Modern Data Visualization App")
        self.root.geometry("1400x900")

        # Initialize data storage
        self.data = []
        self.df = None  # For imported data
        self.columns = []  # Columns in the dataset
        self.numerical_columns = []  # Numerical columns for calculations
        self.categorical_columns = []  # Categorical columns for grouping
        
        # 新增：项目相关属性
        self.project_file = None
        self.analysis_steps = []
        self.code_changes = []
        
        # 新增：图表交互相关属性
        self.legend_items = {}
        self.data_series = {}
        self.tooltip = None
        self.zoom_pan_locked = False
        
        # 新增：导出相关属性
        self.export_dpi = 300
        self.export_transparent = False
        
        # 新增：坐标轴配置
        self.x_range = [None, None]
        self.y_range = [None, None]
        self.x_log = False
        self.y_log = False
        
        # 新增：当前图表配置
        self.chart_config = {
            'chart_type': 'Line Graph',
            'selected_column': '',
            'ml_option': 'None',
            'title': '',
            'xlabel': '',
            'ylabel': ''
        }
        
        # 新增：数据点悬停相关
        self.current_hover_point = None
        self.tooltip_window = None
        
        # 新增：图例可见性控制
        self.series_visibility = {}

        # 创建主布局
        self.create_layout()

        # Start real-time data streaming thread
        self.streaming_thread = threading.Thread(target=self.real_time_streaming, daemon=True)
        self.streaming_thread.start()
        
        # 记录分析步骤
        self.add_analysis_step("应用程序启动")

    def create_layout(self):
        # 主容器
        self.main_container = tk.Frame(self.root)
        self.main_container.pack(fill=tk.BOTH, expand=True)
        
        # 左侧边栏
        self.sidebar = tk.Frame(self.main_container, width=280, bg="#2E3440")
        self.sidebar.pack(side=tk.LEFT, fill=tk.Y)
        self.sidebar.pack_propagate(False)
        
        # 右侧主内容区
        self.main_content = tk.Frame(self.main_container, bg="#3B4252")
        self.main_content.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True)
        
        # 在侧边栏中创建可滚动框架
        self.sidebar_scrollable = CTkScrollableFrame(self.sidebar, width=260, bg_color="#2E3440")
        self.sidebar_scrollable.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        # 数据输入区域
        self.create_data_input_section()
        
        # 图表类型选择
        self.create_chart_type_section()
        
        # 坐标轴配置
        self.create_axis_config_section()
        
        # 机器学习选项
        self.create_ml_section()
        
        # 导出设置
        self.create_export_settings_section()
        
        # 操作按钮
        self.create_action_buttons_section()
        
        # 项目管理
        self.create_project_section()
        
        # 主内容区布局
        self.create_main_content_layout()
        
        # 绑定事件
        self.bind_events()

    def create_data_input_section(self):
        # 数据输入区域标题
        data_label = CTkLabel(self.sidebar_scrollable, text="📊 数据管理", font=("Arial", 14, "bold"))
        data_label.pack(pady=(10, 5))
        
        # 输入字段
        self.input_label = CTkLabel(self.sidebar_scrollable, text="输入数据 (逗号分隔):", font=("Arial", 12))
        self.input_label.pack(pady=(5, 2))
        
        self.input_entry = CTkEntry(self.sidebar_scrollable, width=240, font=("Arial", 12))
        self.input_entry.pack(pady=(2, 10))
        
        # 列选择
        self.column_label = CTkLabel(self.sidebar_scrollable, text="选择列:", font=("Arial", 12))
        self.column_label.pack(pady=(5, 2))
        
        self.column_option = CTkOptionMenu(self.sidebar_scrollable, values=[], width=240)
        self.column_option.pack(pady=(2, 10))

    def create_chart_type_section(self):
        # 图表类型选择
        chart_label = CTkLabel(self.sidebar_scrollable, text="📈 图表类型", font=("Arial", 14, "bold"))
        chart_label.pack(pady=(15, 5))
        
        self.chart_type_label = CTkLabel(self.sidebar_scrollable, text="选择图表类型:", font=("Arial", 12))
        self.chart_type_label.pack(pady=(5, 2))
        
        self.chart_type = CTkOptionMenu(
            self.sidebar_scrollable, 
            values=["Line Graph", "Bar Chart", "Pie Chart", "Scatter Plot", "Histogram", "Area Chart"],
            width=240
        )
        self.chart_type.pack(pady=(2, 10))

    def create_axis_config_section(self):
        # 坐标轴配置
        axis_label = CTkLabel(self.sidebar_scrollable, text="📐 坐标轴配置", font=("Arial", 14, "bold"))
        axis_label.pack(pady=(15, 5))
        
        # X轴范围
        x_range_frame = tk.Frame(self.sidebar_scrollable, bg="#2E3440")
        x_range_frame.pack(fill=tk.X, pady=2)
        
        CTkLabel(x_range_frame, text="X轴范围:", font=("Arial", 11)).pack(side=tk.LEFT, padx=5)
        self.x_min_entry = CTkEntry(x_range_frame, width=60)
        self.x_min_entry.pack(side=tk.LEFT, padx=2)
        CTkLabel(x_range_frame, text="到", font=("Arial", 11)).pack(side=tk.LEFT, padx=2)
        self.x_max_entry = CTkEntry(x_range_frame, width=60)
        self.x_max_entry.pack(side=tk.LEFT, padx=2)
        
        # Y轴范围
        y_range_frame = tk.Frame(self.sidebar_scrollable, bg="#2E3440")
        y_range_frame.pack(fill=tk.X, pady=2)
        
        CTkLabel(y_range_frame, text="Y轴范围:", font=("Arial", 11)).pack(side=tk.LEFT, padx=5)
        self.y_min_entry = CTkEntry(y_range_frame, width=60)
        self.y_min_entry.pack(side=tk.LEFT, padx=2)
        CTkLabel(y_range_frame, text="到", font=("Arial", 11)).pack(side=tk.LEFT, padx=2)
        self.y_max_entry = CTkEntry(y_range_frame, width=60)
        self.y_max_entry.pack(side=tk.LEFT, padx=2)
        
        # 对数轴选项
        log_frame = tk.Frame(self.sidebar_scrollable, bg="#2E3440")
        log_frame.pack(fill=tk.X, pady=5)
        
        self.x_log_var = tk.BooleanVar()
        self.x_log_check = CTkCheckBox(log_frame, text="X轴对数", variable=self.x_log_var)
        self.x_log_check.pack(side=tk.LEFT, padx=10)
        
        self.y_log_var = tk.BooleanVar()
        self.y_log_check = CTkCheckBox(log_frame, text="Y轴对数", variable=self.y_log_var)
        self.y_log_check.pack(side=tk.LEFT, padx=10)
        
        # 缩放平移锁定
        self.zoom_lock_var = tk.BooleanVar()
        self.zoom_lock_check = CTkCheckBox(self.sidebar_scrollable, text="锁定缩放平移", variable=self.zoom_lock_var)
        self.zoom_lock_check.pack(pady=5)

    def create_ml_section(self):
        # 机器学习选项
        ml_label = CTkLabel(self.sidebar_scrollable, text="🤖 机器学习", font=("Arial", 14, "bold"))
        ml_label.pack(pady=(15, 5))
        
        self.ml_label = CTkLabel(self.sidebar_scrollable, text="选择机器学习方法:", font=("Arial", 12))
        self.ml_label.pack(pady=(5, 2))
        
        self.ml_option = CTkOptionMenu(
            self.sidebar_scrollable, 
            values=["None", "Trend Line", "Clustering"],
            width=240
        )
        self.ml_option.pack(pady=(2, 10))
        
        # 实时数据流
        self.streaming_var = tk.BooleanVar()
        self.streaming_check = CTkCheckBox(self.sidebar_scrollable, text="启用实时数据流", variable=self.streaming_var)
        self.streaming_check.pack(pady=5)

    def create_export_settings_section(self):
        # 导出设置
        export_label = CTkLabel(self.sidebar_scrollable, text="💾 导出设置", font=("Arial", 14, "bold"))
        export_label.pack(pady=(15, 5))
        
        # DPI设置
        dpi_frame = tk.Frame(self.sidebar_scrollable, bg="#2E3440")
        dpi_frame.pack(fill=tk.X, pady=2)
        
        CTkLabel(dpi_frame, text="导出DPI:", font=("Arial", 11)).pack(side=tk.LEFT, padx=5)
        self.dpi_entry = CTkEntry(dpi_frame, width=80)
        self.dpi_entry.insert(0, "300")
        self.dpi_entry.pack(side=tk.LEFT, padx=5)
        
        # 透明背景选项
        self.transparent_var = tk.BooleanVar()
        self.transparent_check = CTkCheckBox(self.sidebar_scrollable, text="透明背景 (PNG/SVG)", variable=self.transparent_var)
        self.transparent_check.pack(pady=5)

    def create_action_buttons_section(self):
        # 操作按钮
        action_label = CTkLabel(self.sidebar_scrollable, text="🎯 操作", font=("Arial", 14, "bold"))
        action_label.pack(pady=(15, 5))
        
        # 更新可视化按钮
        self.update_button = CTkButton(
            self.sidebar_scrollable, 
            text="更新可视化", 
            command=self.update_visualization,
            width=240,
            height=40
        )
        self.update_button.pack(pady=5)
        
        # 导入数据按钮
        self.import_button = CTkButton(
            self.sidebar_scrollable, 
            text="导入数据 (CSV)", 
            command=self.import_data,
            width=240
        )
        self.import_button.pack(pady=3)
        
        # 导出数据按钮
        self.export_data_button = CTkButton(
            self.sidebar_scrollable, 
            text="导出数据集", 
            command=self.export_dataset,
            width=240
        )
        self.export_data_button.pack(pady=3)
        
        # 导出图表按钮
        self.export_graph_button = CTkButton(
            self.sidebar_scrollable, 
            text="导出图表", 
            command=self.export_graph,
            width=240
        )
        self.export_graph_button.pack(pady=3)
        
        # 批量导出按钮
        self.batch_export_button = CTkButton(
            self.sidebar_scrollable, 
            text="批量导出图表", 
            command=self.batch_export_graphs,
            width=240
        )
        self.batch_export_button.pack(pady=3)

    def create_project_section(self):
        # 项目管理
        project_label = CTkLabel(self.sidebar_scrollable, text="📁 项目管理", font=("Arial", 14, "bold"))
        project_label.pack(pady=(15, 5))
        
        # 保存项目按钮
        self.save_project_button = CTkButton(
            self.sidebar_scrollable, 
            text="保存项目", 
            command=self.save_project,
            width=240
        )
        self.save_project_button.pack(pady=3)
        
        # 加载项目按钮
        self.load_project_button = CTkButton(
            self.sidebar_scrollable, 
            text="加载项目", 
            command=self.load_project,
            width=240
        )
        self.load_project_button.pack(pady=3)
        
        # 添加分析步骤记录
        self.add_step_button = CTkButton(
            self.sidebar_scrollable, 
            text="记录分析步骤", 
            command=self.record_analysis_step,
            width=240
        )
        self.add_step_button.pack(pady=3)

    def create_main_content_layout(self):
        # 顶部：统计信息区域
        self.calculation_frame = CTkScrollableFrame(self.main_content, bg_color="#4C566A", height=150)
        self.calculation_frame.pack(side=tk.TOP, fill=tk.X, padx=10, pady=10)
        
        # 中间：图表区域
        self.chart_frame = tk.Frame(self.main_content, bg="#3B4252")
        self.chart_frame.pack(side=tk.TOP, fill=tk.BOTH, expand=True, padx=10, pady=5)
        
        # 创建 Matplotlib 图表
        self.fig, self.ax = plt.subplots(figsize=(10, 6), dpi=100)
        self.fig.patch.set_facecolor('#3B4252')
        self.ax.set_facecolor('#4C566A')
        
        self.canvas = FigureCanvasTkAgg(self.fig, master=self.chart_frame)
        self.canvas.get_tk_widget().pack(side=tk.TOP, fill=tk.BOTH, expand=True)
        
        # 底部：工具栏
        self.toolbar_frame = tk.Frame(self.main_content, bg="#3B4252")
        self.toolbar_frame.pack(side=tk.BOTTOM, fill=tk.X, padx=10, pady=10)
        
        self.toolbar = NavigationToolbar2Tk(self.canvas, self.toolbar_frame)
        self.toolbar.update()
        
        # 添加状态标签
        self.status_label = CTkLabel(
            self.toolbar_frame, 
            text="就绪 | 提示: 悬停数据点查看详情，点击图例显示/隐藏系列",
            font=("Arial", 10)
        )
        self.status_label.pack(side=tk.RIGHT, padx=10)

    def bind_events(self):
        # 绑定鼠标事件用于悬停提示
        self.canvas.mpl_connect('motion_notify_event', self.on_hover)
        self.canvas.mpl_connect('button_press_event', self.on_click)
        self.canvas.mpl_connect('pick_event', self.on_pick)

    def update_visualization(self):
        if self.df is None:
            messagebox.showwarning("警告", "请先导入数据")
            return

        # 获取选中的列
        selected_column = self.column_option.get()
        if not selected_column or selected_column not in self.df.columns:
            messagebox.showwarning("警告", "请选择有效的列")
            return

        # 获取数据
        self.data = self.df[selected_column]
        
        # 更新图表配置
        self.chart_config['selected_column'] = selected_column
        self.chart_config['chart_type'] = self.chart_type.get()
        self.chart_config['ml_option'] = self.ml_option.get()
        
        # 清空之前的绘图
        self.ax.clear()
        self.legend_items = {}
        self.data_series = {}
        self.series_visibility = {}
        
        # 获取图表类型
        chart_type = self.chart_type.get()
        
        # 应用坐标轴配置
        self.apply_axis_config()
        
        # 根据图表类型绘图
        self.plot_chart(chart_type, selected_column)
        
        # 应用机器学习
        self.apply_machine_learning()
        
        # 设置图表样式
        self.set_chart_style(chart_type, selected_column)
        
        # 添加图例并设置点击事件
        self.add_interactive_legend()
        
        # 重绘画布
        self.canvas.draw()
        
        # 记录分析步骤
        self.add_analysis_step(f"更新可视化: {chart_type} - {selected_column}")
        
        # 更新状态
        self.status_label.configure(text=f"已更新 | {chart_type} - {selected_column} | 数据点: {len(self.data)}")

    def plot_chart(self, chart_type, selected_column):
        if chart_type == "Line Graph":
            line, = self.ax.plot(self.data, marker='o', color='#5E81AC', linewidth=2, markersize=6, picker=5)
            self.data_series['main'] = line
            self.series_visibility['main'] = True
            
        elif chart_type == "Bar Chart":
            bars = self.ax.bar(range(len(self.data)), self.data, color='#A3BE8C', edgecolor='#4C566A', picker=5)
            self.data_series['main'] = bars
            self.series_visibility['main'] = True
            
        elif chart_type == "Pie Chart":
            if self.data.dtype == "object":
                counts = self.data.value_counts()
                wedges, texts, autotexts = self.ax.pie(
                    counts, labels=counts.index, autopct='%1.1f%%', 
                    startangle=90, colors=plt.cm.tab20.colors
                )
                self.data_series['main'] = wedges
            else:
                wedges, texts, autotexts = self.ax.pie(
                    self.data, labels=[f"Data {i+1}" for i in range(len(self.data))], 
                    autopct='%1.1f%%', startangle=90, colors=plt.cm.tab20.colors
                )
                self.data_series['main'] = wedges
            self.series_visibility['main'] = True
            
        elif chart_type == "Scatter Plot":
            if len(self.df.columns) > 1:
                x_column = self.df.columns[0]
                scatter = self.ax.scatter(
                    self.df[x_column], self.data, color='#BF616A', 
                    s=50, alpha=0.7, picker=5
                )
                self.chart_config['xlabel'] = x_column
            else:
                scatter = self.ax.scatter(
                    range(len(self.data)), self.data, color='#BF616A', 
                    s=50, alpha=0.7, picker=5
                )
            self.data_series['main'] = scatter
            self.series_visibility['main'] = True
            
        elif chart_type == "Histogram":
            n, bins, patches = self.ax.hist(
                self.data, bins=10, color='#B48EAD', 
                edgecolor='#4C566A', alpha=0.7
            )
            self.data_series['main'] = patches
            self.series_visibility['main'] = True
            
        elif chart_type == "Area Chart":
            area = self.ax.fill_between(
                range(len(self.data)), self.data, 
                color='#D08770', alpha=0.4
            )
            line, = self.ax.plot(self.data, color='#D08770', linewidth=2)
            self.data_series['main'] = [area, line]
            self.series_visibility['main'] = True

    def apply_axis_config(self):
        # 应用 X 轴范围
        try:
            x_min = self.x_min_entry.get()
            x_max = self.x_max_entry.get()
            if x_min:
                self.x_range[0] = float(x_min)
            if x_max:
                self.x_range[1] = float(x_max)
        except ValueError:
            pass
        
        # 应用 Y 轴范围
        try:
            y_min = self.y_min_entry.get()
            y_max = self.y_max_entry.get()
            if y_min:
                self.y_range[0] = float(y_min)
            if y_max:
                self.y_range[1] = float(y_max)
        except ValueError:
            pass
        
        # 应用对数轴
        self.x_log = self.x_log_var.get()
        self.y_log = self.y_log_var.get()
        
        # 应用缩放平移锁定
        self.zoom_pan_locked = self.zoom_lock_var.get()
        
        # 设置轴范围
        if self.x_range[0] is not None and self.x_range[1] is not None:
            self.ax.set_xlim(self.x_range[0], self.x_range[1])
        if self.y_range[0] is not None and self.y_range[1] is not None:
            self.ax.set_ylim(self.y_range[0], self.y_range[1])
        
        # 设置对数轴
        if self.x_log:
            self.ax.set_xscale('log')
        else:
            self.ax.set_xscale('linear')
            
        if self.y_log:
            self.ax.set_yscale('log')
        else:
            self.ax.set_yscale('linear')

    def set_chart_style(self, chart_type, selected_column):
        # 设置标题
        self.ax.set_title(f"{chart_type} ({selected_column})", color='#ECEFF4', fontsize=14, fontweight='bold')
        
        # 设置轴标签颜色
        self.ax.tick_params(axis='x', colors='#D8DEE9')
        self.ax.tick_params(axis='y', colors='#D8DEE9')
        
        # 设置边框颜色
        for spine in self.ax.spines.values():
            spine.set_color('#D8DEE9')

    def add_interactive_legend(self):
        # 添加图例
        if self.chart_type.get() != "Pie Chart":
            legend = self.ax.legend(facecolor='#4C566A', edgecolor='#D8DEE9', labelcolor='#ECEFF4')
            
            # 为图例项绑定点击事件
            if legend:
                for legend_line, orig_line in zip(legend.get_lines(), [self.data_series.get('main')]):
                    if legend_line and orig_line:
                        legend_line.set_picker(5)
                        self.legend_items[legend_line] = orig_line

    def apply_machine_learning(self):
        ml_option = self.ml_option.get()
        if ml_option == "Trend Line" and len(self.data) > 1:
            X = np.array(range(len(self.data))).reshape(-1, 1)
            y = np.array(self.data)
            model = LinearRegression()
            model.fit(X, y)
            trend = model.predict(X)
            line, = self.ax.plot(X, trend, color='#BF616A', linestyle='--', linewidth=2, label="Trend Line")
            self.data_series['trend'] = line
            self.series_visibility['trend'] = True
            self.ax.legend()
            
        elif ml_option == "Clustering" and len(self.data) > 1:
            X = np.array(range(len(self.data))).reshape(-1, 1)
            kmeans = KMeans(n_clusters=2, random_state=42)
            kmeans.fit(X)
            clusters = kmeans.predict(X)
            
            # 绘制聚类结果
            scatter = self.ax.scatter(range(len(self.data)), self.data, c=clusters, cmap='viridis', s=50, picker=5)
            self.data_series['main'] = scatter
            self.ax.set_title("Clustering Results", color='#ECEFF4', fontsize=14, fontweight='bold')

    def on_hover(self, event):
        # 处理鼠标悬停事件
        if event.inaxes != self.ax:
            self.hide_tooltip()
            return
        
        # 检查缩放平移锁定
        if self.zoom_pan_locked:
            return
        
        # 检查是否在数据点上
        contains, index = self.check_contains(event)
        
        if contains and index is not None:
            self.show_tooltip(event, index)
        else:
            self.hide_tooltip()

    def check_contains(self, event):
        # 检查鼠标位置是否在数据点上
        if 'main' not in self.data_series:
            return False, None
        
        series = self.data_series['main']
        
        if hasattr(series, 'contains'):
            # 对于 Line2D 和 PathCollection
            contains, attr = series.contains(event)
            if contains:
                ind = attr.get('ind', [])
                if len(ind) > 0:
                    return True, ind[0]
        
        return False, None

    def show_tooltip(self, event, index):
        # 显示悬停提示
        if self.tooltip_window is not None:
            self.tooltip_window.destroy()
        
        # 创建提示窗口
        self.tooltip_window = tk.Toplevel(self.root)
        self.tooltip_window.wm_overrideredirect(True)
        self.tooltip_window.wm_geometry(f"+{event.x + 10}+{event.y + 10}")
        
        # 获取数据点信息
        value = self.data.iloc[index] if hasattr(self.data, 'iloc') else self.data[index]
        column_name = self.column_option.get()
        
        # 创建提示内容
        tooltip_text = f"索引: {index}\n列: {column_name}\n值: {value:.4f}"
        
        if self.df is not None and index < len(self.df):
            row_data = self.df.iloc[index]
            tooltip_text += f"\n\n行数据:\n{row_data.to_string()}"
        
        label = tk.Label(
            self.tooltip_window, 
            text=tooltip_text,
            bg="#2E3440",
            fg="#ECEFF4",
            font=("Arial", 10),
            padx=10,
            pady=5,
            relief=tk.SOLID,
            borderwidth=1
        )
        label.pack()

    def hide_tooltip(self):
        # 隐藏悬停提示
        if self.tooltip_window is not None:
            self.tooltip_window.destroy()
            self.tooltip_window = None

    def on_click(self, event):
        # 处理点击事件
        pass

    def on_pick(self, event):
        # 处理图例点击事件 - 显示/隐藏数据系列
        legend_line = event.artist
        
        if legend_line in self.legend_items:
            # 切换数据系列可见性
            orig_line = self.legend_items[legend_line]
            visible = not orig_line.get_visible()
            orig_line.set_visible(visible)
            
            # 更新图例透明度
            legend_line.set_alpha(1.0 if visible else 0.2)
            
            self.canvas.draw()
            
            # 更新状态
            series_name = "Trend Line" if orig_line.get_label() == "Trend Line" else "Main Series"
            status = "显示" if visible else "隐藏"
            self.status_label.configure(text=f"{status}: {series_name}")

    def import_data(self):
        # 导入数据
        file_path = filedialog.askopenfilename(
            title="选择数据文件",
            filetypes=[
                ("CSV Files", "*.csv"),
                ("Excel Files", "*.xlsx;*.xls"),
                ("JSON Files", "*.json"),
                ("All Files", "*.*")
            ]
        )
        
        if file_path:
            try:
                # 根据文件扩展名选择读取方式
                ext = os.path.splitext(file_path)[1].lower()
                
                if ext == '.csv':
                    self.df = pd.read_csv(file_path)
                elif ext in ['.xlsx', '.xls']:
                    self.df = pd.read_excel(file_path)
                elif ext == '.json':
                    self.df = pd.read_json(file_path)
                else:
                    # 尝试所有格式
                    try:
                        self.df = pd.read_csv(file_path)
                    except:
                        try:
                            self.df = pd.read_excel(file_path)
                        except:
                            self.df = pd.read_json(file_path)
                
                # 更新列信息
                self.columns = self.df.columns.tolist()
                self.column_option.configure(values=self.columns)
                self.column_option.set(self.columns[0])
                
                # 检测数值列和分类列
                self.numerical_columns = self.df.select_dtypes(include=[np.number]).columns.tolist()
                self.categorical_columns = self.df.select_dtypes(exclude=[np.number]).columns.tolist()
                
                # 显示统计信息
                self.show_overall_calculations()
                
                # 记录分析步骤
                self.add_analysis_step(f"导入数据: {os.path.basename(file_path)}")
                
                # 更新状态
                self.status_label.configure(text=f"已导入: {os.path.basename(file_path)} | {len(self.df)} 行, {len(self.columns)} 列")
                
                messagebox.showinfo("成功", f"成功导入 {os.path.basename(file_path)}\n{len(self.df)} 行, {len(self.columns)} 列")
                
            except Exception as e:
                messagebox.showerror("错误", f"导入数据失败: {str(e)}")

    def show_overall_calculations(self):
        # 清空之前的统计信息
        for widget in self.calculation_frame.winfo_children():
            widget.destroy()
        
        if self.df is None:
            return
        
        # 标题
        title_label = CTkLabel(
            self.calculation_frame, 
            text="📊 数据统计概览", 
            font=("Arial", 14, "bold")
        )
        title_label.pack(pady=(10, 5))
        
        # 创建统计信息框架
        stats_container = tk.Frame(self.calculation_frame, bg="#4C566A")
        stats_container.pack(fill=tk.X, pady=5)
        
        # 显示数值列统计
        if self.numerical_columns:
            num_label = CTkLabel(
                stats_container, 
                text="📈 数值列统计:", 
                font=("Arial", 12, "bold")
            )
            num_label.pack(anchor=tk.W, padx=10, pady=5)
            
            for col in self.numerical_columns:
                stats = self.df[col].describe()
                stats_text = f"""
{col}:
  计数: {stats['count']:.0f}
  平均值: {stats['mean']:.2f}
  标准差: {stats['std']:.2f}
  最小值: {stats['min']:.2f}
  25%分位: {stats['25%']:.2f}
  中位数: {stats['50%']:.2f}
  75%分位: {stats['75%']:.2f}
  最大值: {stats['max']:.2f}
"""
                label = CTkLabel(
                    stats_container, 
                    text=stats_text, 
                    font=("Consolas", 10),
                    justify=tk.LEFT
                )
                label.pack(anchor=tk.W, padx=20, pady=2)
        
        # 显示分类列统计
        if self.categorical_columns:
            cat_label = CTkLabel(
                stats_container, 
                text="📊 分类列统计:", 
                font=("Arial", 12, "bold")
            )
            cat_label.pack(anchor=tk.W, padx=10, pady=(15, 5))
            
            for col in self.categorical_columns:
                counts = self.df[col].value_counts()
                counts_text = f"{col} (共 {len(counts)} 类):\n"
                counts_text += "\n".join([f"  {key}: {value}" for key, value in counts.head(10).items()])
                if len(counts) > 10:
                    counts_text += f"\n  ... 还有 {len(counts) - 10} 类"
                
                label = CTkLabel(
                    stats_container, 
                    text=counts_text, 
                    font=("Consolas", 10),
                    justify=tk.LEFT
                )
                label.pack(anchor=tk.W, padx=20, pady=2)

    def export_dataset(self):
        # 导出数据集
        if self.df is None:
            messagebox.showwarning("警告", "请先导入数据")
            return
        
        # 打开保存对话框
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
        
        if file_path:
            try:
                ext = os.path.splitext(file_path)[1].lower()
                
                if ext == '.csv':
                    self.df.to_csv(file_path, index=False, encoding='utf-8-sig')
                elif ext == '.xlsx':
                    self.df.to_excel(file_path, index=False)
                elif ext == '.json':
                    self.df.to_json(file_path, orient='records', indent=2, force_ascii=False)
                else:
                    # 默认保存为 CSV
                    self.df.to_csv(file_path, index=False, encoding='utf-8-sig')
                
                # 记录分析步骤
                self.add_analysis_step(f"导出数据集: {os.path.basename(file_path)}")
                
                # 更新状态
                self.status_label.configure(text=f"已导出: {os.path.basename(file_path)}")
                
                messagebox.showinfo("成功", f"数据集已成功导出到:\n{file_path}")
                
            except Exception as e:
                messagebox.showerror("错误", f"导出数据集失败: {str(e)}")

    def export_graph(self):
        # 导出图表
        if self.df is None:
            messagebox.showwarning("警告", "请先导入数据并创建图表")
            return
        
        # 打开保存对话框
        file_path = filedialog.asksaveasfilename(
            title="导出图表",
            defaultextension=".png",
            filetypes=[
                ("PNG Files", "*.png"),
                ("JPEG Files", "*.jpg;*.jpeg"),
                ("PDF Files", "*.pdf"),
                ("SVG Files", "*.svg"),
                ("TIFF Files", "*.tiff;*.tif"),
                ("All Files", "*.*")
            ]
        )
        
        if file_path:
            try:
                # 获取导出设置
                try:
                    dpi = int(self.dpi_entry.get())
                except ValueError:
                    dpi = 300
                
                transparent = self.transparent_var.get()
                
                # 根据文件扩展名选择导出格式
                ext = os.path.splitext(file_path)[1].lower()
                
                # 保存图表
                save_kwargs = {
                    'dpi': dpi,
                    'bbox_inches': 'tight',
                    'facecolor': self.fig.get_facecolor()
                }
                
                if transparent and ext in ['.png', '.svg']:
                    save_kwargs['transparent'] = True
                
                if ext == '.svg':
                    self.fig.savefig(file_path, format='svg', **save_kwargs)
                elif ext in ['.tiff', '.tif']:
                    self.fig.savefig(file_path, format='tiff', **save_kwargs)
                else:
                    self.fig.savefig(file_path, **save_kwargs)
                
                # 记录分析步骤
                self.add_analysis_step(f"导出图表: {os.path.basename(file_path)} (DPI: {dpi})")
                
                # 更新状态
                self.status_label.configure(text=f"已导出图表: {os.path.basename(file_path)} (DPI: {dpi})")
                
                messagebox.showinfo("成功", f"图表已成功导出到:\n{file_path}\n分辨率: {dpi} DPI")
                
            except Exception as e:
                messagebox.showerror("错误", f"导出图表失败: {str(e)}")

    def batch_export_graphs(self):
        # 批量导出图表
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
        
        # 打开导出设置对话框
        self.show_batch_export_dialog(export_dir)

    def show_batch_export_dialog(self, export_dir):
        # 创建批量导出设置对话框
        dialog = CTkToplevel(self.root)
        dialog.title("批量导出设置")
        dialog.geometry("400x500")
        dialog.transient(self.root)
        dialog.grab_set()
        
        # 标题
        title_label = CTkLabel(dialog, text="批量导出图表设置", font=("Arial", 16, "bold"))
        title_label.pack(pady=20)
        
        # 选择要导出的列
        columns_label = CTkLabel(dialog, text="选择要导出的数值列:", font=("Arial", 12))
        columns_label.pack(pady=(10, 5))
        
        columns_frame = CTkScrollableFrame(dialog, height=150)
        columns_frame.pack(pady=5, padx=20, fill=tk.X)
        
        column_vars = {}
        for col in self.numerical_columns:
            var = tk.BooleanVar(value=True)
            cb = CTkCheckBox(columns_frame, text=col, variable=var)
            cb.pack(anchor=tk.W, pady=2)
            column_vars[col] = var
        
        # 选择图表类型
        chart_label = CTkLabel(dialog, text="选择图表类型:", font=("Arial", 12))
        chart_label.pack(pady=(10, 5))
        
        chart_types = ["Line Graph", "Bar Chart", "Scatter Plot", "Histogram", "Area Chart"]
        chart_vars = {}
        chart_frame = tk.Frame(dialog)
        chart_frame.pack(pady=5)
        
        for chart_type in chart_types:
            var = tk.BooleanVar(value=True)
            cb = CTkCheckBox(chart_frame, text=chart_type, variable=var)
            cb.pack(side=tk.LEFT, padx=5)
            chart_vars[chart_type] = var
        
        # 导出格式
        format_label = CTkLabel(dialog, text="导出格式:", font=("Arial", 12))
        format_label.pack(pady=(10, 5))
        
        format_frame = tk.Frame(dialog)
        format_frame.pack(pady=5)
        
        format_vars = {}
        formats = [("PNG", ".png"), ("JPEG", ".jpg"), ("PDF", ".pdf"), ("SVG", ".svg"), ("TIFF", ".tiff")]
        for fmt_name, fmt_ext in formats:
            var = tk.BooleanVar(value=True if fmt_ext == ".png" else False)
            cb = CTkCheckBox(format_frame, text=fmt_name, variable=var)
            cb.pack(side=tk.LEFT, padx=5)
            format_vars[fmt_ext] = var
        
        # DPI 设置
        dpi_label = CTkLabel(dialog, text="导出 DPI:", font=("Arial", 12))
        dpi_label.pack(pady=(10, 5))
        
        dpi_entry = CTkEntry(dialog, width=100)
        dpi_entry.insert(0, "300")
        dpi_entry.pack(pady=5)
        
        # 按钮框架
        button_frame = tk.Frame(dialog)
        button_frame.pack(pady=20)
        
        def on_export():
            # 获取选择的列
            selected_columns = [col for col, var in column_vars.items() if var.get()]
            if not selected_columns:
                messagebox.showwarning("警告", "请至少选择一列")
                return
            
            # 获取选择的图表类型
            selected_charts = [chart for chart, var in chart_vars.items() if var.get()]
            if not selected_charts:
                messagebox.showwarning("警告", "请至少选择一种图表类型")
                return
            
            # 获取选择的格式
            selected_formats = [fmt for fmt, var in format_vars.items() if var.get()]
            if not selected_formats:
                messagebox.showwarning("警告", "请至少选择一种导出格式")
                return
            
            # 获取 DPI
            try:
                dpi = int(dpi_entry.get())
            except ValueError:
                dpi = 300
            
            # 执行批量导出
            dialog.destroy()
            self.do_batch_export(export_dir, selected_columns, selected_charts, selected_formats, dpi)
        
        export_button = CTkButton(button_frame, text="开始导出", command=on_export, width=100)
        export_button.pack(side=tk.LEFT, padx=10)
        
        cancel_button = CTkButton(button_frame, text="取消", command=dialog.destroy, width=100)
        cancel_button.pack(side=tk.LEFT, padx=10)

    def do_batch_export(self, export_dir, selected_columns, selected_charts, selected_formats, dpi):
        # 执行批量导出
        total = len(selected_columns) * len(selected_charts) * len(selected_formats)
        current = 0
        errors = []
        
        # 保存当前状态
        original_chart_type = self.chart_type.get()
        original_column = self.column_option.get()
        
        try:
            for column in selected_columns:
                # 更新列选择
                self.column_option.set(column)
                
                for chart_type in selected_charts:
                    # 更新图表类型
                    self.chart_type.set(chart_type)
                    
                    # 更新可视化
                    self.update_visualization()
                    
                    # 导出为各种格式
                    for fmt in selected_formats:
                        current += 1
                        filename = f"{column}_{chart_type.replace(' ', '_')}{fmt}"
                        file_path = os.path.join(export_dir, filename)
                        
                        try:
                            save_kwargs = {
                                'dpi': dpi,
                                'bbox_inches': 'tight',
                                'facecolor': self.fig.get_facecolor()
                            }
                            
                            if fmt == '.svg':
                                self.fig.savefig(file_path, format='svg', **save_kwargs)
                            elif fmt in ['.tiff', '.tif']:
                                self.fig.savefig(file_path, format='tiff', **save_kwargs)
                            else:
                                self.fig.savefig(file_path, **save_kwargs)
                            
                            # 更新状态
                            self.status_label.configure(text=f"批量导出中: {current}/{total} - {filename}")
                            self.root.update()
                            
                        except Exception as e:
                            errors.append(f"{filename}: {str(e)}")
            
            # 恢复原始状态
            self.chart_type.set(original_chart_type)
            if original_column in self.columns:
                self.column_option.set(original_column)
            self.update_visualization()
            
            # 显示结果
            if errors:
                error_msg = "\n".join(errors[:10])
                if len(errors) > 10:
                    error_msg += f"\n... 还有 {len(errors) - 10} 个错误"
                messagebox.showwarning("完成", f"批量导出完成，但有 {len(errors)} 个错误:\n{error_msg}")
            else:
                messagebox.showinfo("成功", f"批量导出完成!\n共导出 {total} 个文件到:\n{export_dir}")
            
            # 记录分析步骤
            self.add_analysis_step(f"批量导出: {total} 个图表到 {export_dir}")
            
            # 更新状态
            self.status_label.configure(text=f"批量导出完成: {total} 个文件")
            
        except Exception as e:
            messagebox.showerror("错误", f"批量导出失败: {str(e)}")

    def save_project(self):
        # 保存项目
        file_path = filedialog.asksaveasfilename(
            title="保存项目",
            defaultextension=".dvproj",
            filetypes=[
                ("Data Visualization Project", "*.dvproj"),
                ("All Files", "*.*")
            ]
        )
        
        if file_path:
            try:
                # 准备项目数据
                project_data = {
                    'version': '1.0',
                    'save_time': datetime.datetime.now().isoformat(),
                    'chart_config': self.chart_config.copy(),
                    'analysis_steps': self.analysis_steps.copy(),
                    'code_changes': self.code_changes.copy(),
                    'export_settings': {
                        'dpi': self.export_dpi,
                        'transparent': self.export_transparent
                    },
                    'axis_config': {
                        'x_range': self.x_range.copy(),
                        'y_range': self.y_range.copy(),
                        'x_log': self.x_log,
                        'y_log': self.y_log,
                        'zoom_pan_locked': self.zoom_pan_locked
                    }
                }
                
                # 如果有数据，保存数据
                if self.df is not None:
                    project_data['data'] = {
                        'columns': self.columns,
                        'numerical_columns': self.numerical_columns,
                        'categorical_columns': self.categorical_columns,
                        'data_csv': self.df.to_csv(index=False)
                    }
                
                # 保存项目文件
                with open(file_path, 'w', encoding='utf-8') as f:
                    json.dump(project_data, f, indent=2, ensure_ascii=False)
                
                self.project_file = file_path
                
                # 记录分析步骤
                self.add_analysis_step(f"保存项目: {os.path.basename(file_path)}")
                
                # 更新状态
                self.status_label.configure(text=f"项目已保存: {os.path.basename(file_path)}")
                
                messagebox.showinfo("成功", f"项目已成功保存到:\n{file_path}")
                
            except Exception as e:
                messagebox.showerror("错误", f"保存项目失败: {str(e)}")

    def load_project(self):
        # 加载项目
        file_path = filedialog.askopenfilename(
            title="加载项目",
            filetypes=[
                ("Data Visualization Project", "*.dvproj"),
                ("All Files", "*.*")
            ]
        )
        
        if file_path:
            try:
                # 读取项目文件
                with open(file_path, 'r', encoding='utf-8') as f:
                    project_data = json.load(f)
                
                # 恢复配置
                if 'chart_config' in project_data:
                    self.chart_config = project_data['chart_config']
                
                if 'analysis_steps' in project_data:
                    self.analysis_steps = project_data['analysis_steps']
                
                if 'code_changes' in project_data:
                    self.code_changes = project_data['code_changes']
                
                if 'export_settings' in project_data:
                    settings = project_data['export_settings']
                    self.export_dpi = settings.get('dpi', 300)
                    self.export_transparent = settings.get('transparent', False)
                    self.dpi_entry.delete(0, tk.END)
                    self.dpi_entry.insert(0, str(self.export_dpi))
                    self.transparent_var.set(self.export_transparent)
                
                if 'axis_config' in project_data:
                    axis_cfg = project_data['axis_config']
                    self.x_range = axis_cfg.get('x_range', [None, None])
                    self.y_range = axis_cfg.get('y_range', [None, None])
                    self.x_log = axis_cfg.get('x_log', False)
                    self.y_log = axis_cfg.get('y_log', False)
                    self.zoom_pan_locked = axis_cfg.get('zoom_pan_locked', False)
                    
                    # 更新 UI
                    if self.x_range[0] is not None:
                        self.x_min_entry.delete(0, tk.END)
                        self.x_min_entry.insert(0, str(self.x_range[0]))
                    if self.x_range[1] is not None:
                        self.x_max_entry.delete(0, tk.END)
                        self.x_max_entry.insert(0, str(self.x_range[1]))
                    if self.y_range[0] is not None:
                        self.y_min_entry.delete(0, tk.END)
                        self.y_min_entry.insert(0, str(self.y_range[0]))
                    if self.y_range[1] is not None:
                        self.y_max_entry.delete(0, tk.END)
                        self.y_max_entry.insert(0, str(self.y_range[1]))
                    
                    self.x_log_var.set(self.x_log)
                    self.y_log_var.set(self.y_log)
                    self.zoom_lock_var.set(self.zoom_pan_locked)
                
                # 恢复数据
                if 'data' in project_data:
                    data_info = project_data['data']
                    from io import StringIO
                    self.df = pd.read_csv(StringIO(data_info['data_csv']))
                    self.columns = data_info['columns']
                    self.numerical_columns = data_info['numerical_columns']
                    self.categorical_columns = data_info['categorical_columns']
                    
                    # 更新 UI
                    self.column_option.configure(values=self.columns)
                    if self.columns:
                        self.column_option.set(self.columns[0])
                    
                    # 显示统计信息
                    self.show_overall_calculations()
                
                # 恢复图表配置
                if self.chart_config['chart_type']:
                    self.chart_type.set(self.chart_config['chart_type'])
                if self.chart_config['ml_option']:
                    self.ml_option.set(self.chart_config['ml_option'])
                
                # 更新可视化
                if self.df is not None:
                    self.update_visualization()
                
                self.project_file = file_path
                
                # 记录分析步骤
                self.add_analysis_step(f"加载项目: {os.path.basename(file_path)}")
                
                # 更新状态
                self.status_label.configure(text=f"项目已加载: {os.path.basename(file_path)}")
                
                messagebox.showinfo("成功", f"项目已成功加载:\n{file_path}\n\n所有配置和数据已恢复!")
                
            except Exception as e:
                messagebox.showerror("错误", f"加载项目失败: {str(e)}")

    def record_analysis_step(self):
        # 记录分析步骤
        dialog = CTkToplevel(self.root)
        dialog.title("记录分析步骤")
        dialog.geometry("400x300")
        dialog.transient(self.root)
        dialog.grab_set()
        
        # 标题
        title_label = CTkLabel(dialog, text="记录当前分析步骤", font=("Arial", 14, "bold"))
        title_label.pack(pady=10)
        
        # 步骤描述
        desc_label = CTkLabel(dialog, text="步骤描述:", font=("Arial", 12))
        desc_label.pack(pady=(10, 5))
        
        desc_text = tk.Text(dialog, height=8, width=45, font=("Arial", 11))
        desc_text.pack(pady=5, padx=20)
        
        # 自动生成的描述
        auto_desc = f"时间: {datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n"
        if self.df is not None:
            auto_desc += f"数据: {len(self.df)} 行, {len(self.columns)} 列\n"
            auto_desc += f"当前列: {self.column_option.get()}\n"
            auto_desc += f"图表类型: {self.chart_type.get()}\n"
            auto_desc += f"机器学习: {self.ml_option.get()}"
        
        desc_text.insert(tk.END, auto_desc)
        
        # 按钮框架
        button_frame = tk.Frame(dialog)
        button_frame.pack(pady=20)
        
        def on_save():
            description = desc_text.get("1.0", tk.END).strip()
            if description:
                self.add_analysis_step(description)
                dialog.destroy()
                messagebox.showinfo("成功", "分析步骤已记录!")
            else:
                messagebox.showwarning("警告", "请输入步骤描述")
        
        save_button = CTkButton(button_frame, text="保存", command=on_save, width=100)
        save_button.pack(side=tk.LEFT, padx=10)
        
        cancel_button = CTkButton(button_frame, text="取消", command=dialog.destroy, width=100)
        cancel_button.pack(side=tk.LEFT, padx=10)

    def add_analysis_step(self, description):
        # 添加分析步骤
        step = {
            'timestamp': datetime.datetime.now().isoformat(),
            'description': description
        }
        self.analysis_steps.append(step)
        
        # 限制步骤数量
        if len(self.analysis_steps) > 100:
            self.analysis_steps = self.analysis_steps[-100:]

    def real_time_streaming(self):
        # 实时数据流
        while True:
            if self.streaming_var.get() and self.df is not None:
                try:
                    # 向数据添加随机值
                    if len(self.numerical_columns) > 0:
                        col = self.numerical_columns[0]
                        new_value = self.df[col].iloc[-1] + random.uniform(-5, 5)
                        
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
                        self.df = pd.concat([self.df, pd.DataFrame([new_row])], ignore_index=True)
                        
                        # 限制数据点数量
                        if len(self.df) > 100:
                            self.df = self.df.iloc[-100:]
                        
                        # 更新可视化
                        self.root.after(0, self.update_visualization)
                        
                except Exception as e:
                    pass
            
            time.sleep(1)

if __name__ == "__main__":
    # 设置 matplotlib 样式
    plt.style.use('default')
    
    # 创建应用
    root = CTk()
    
    # 设置 CustomTkinter 主题
    try:
        import customtkinter
        customtkinter.set_appearance_mode("dark")
        customtkinter.set_default_color_theme("blue")
    except:
        pass
    
    # 创建应用实例
    app = ModernDataVisualizationApp(root)
    
    # 运行主循环
    root.mainloop()
