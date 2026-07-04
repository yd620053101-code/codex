# -*- coding: utf-8 -*-
"""
PDF红头红章去除工具 - 图形界面
支持拖拽/选择PDF文件，自动检测并去除红色印章和红头文字。
"""

import os
import sys
import threading
import tkinter as tk
from tkinter import filedialog, messagebox, ttk


# ---- PyInstaller 单文件打包兼容 ----
def _get_bundle_dir():
    """获取资源目录（兼容PyInstaller打包和直接运行）"""
    if getattr(sys, "frozen", False):
        return sys._MEIPASS
    return os.path.dirname(os.path.abspath(__file__))


if getattr(sys, "frozen", False):
    sys.path.insert(0, sys._MEIPASS)

from pdf_processor import ProcessConfig, process_pdf


class RedRemoverApp:
    """PDF红头红章去除工具主窗口"""

    TITLE = "PDF红头红章去除工具 v1.0"
    WINDOW_SIZE = "720x620"
    MIN_SIZE = (640, 480)

    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title(self.TITLE)
        self.root.geometry(self.WINDOW_SIZE)
        self.root.minsize(*self.MIN_SIZE)

        self._setup_style()

        self.input_path: str = None
        self.processing: bool = False
        self.config = ProcessConfig()

        self._build_ui()

    def _setup_style(self):
        style = ttk.Style()
        style.theme_use("clam")

        style.configure("TFrame", background="#f0f0f0")
        style.configure("TLabel", background="#f0f0f0", font=("Microsoft YaHei UI", 10))
        style.configure("TButton", font=("Microsoft YaHei UI", 10), padding=8)
        style.configure("Accent.TButton", background="#1a73e8")
        style.configure("TProgressbar", thickness=20)
        style.configure("TLabelframe", background="#f0f0f0", font=("Microsoft YaHei UI", 10))
        style.configure("TLabelframe.Label", background="#f0f0f0",
                        font=("Microsoft YaHei UI", 10, "bold"))

    def _build_ui(self):
        main_frame = ttk.Frame(self.root, padding=20)
        main_frame.pack(fill=tk.BOTH, expand=True)

        # ---- 标题 ----
        ttk.Label(main_frame, text="PDF 红头红章去除工具",
                  font=("Microsoft YaHei UI", 18, "bold")).pack(pady=(0, 5))
        ttk.Label(main_frame, text="自动检测并去除PDF文件中的红色印章和红头文字",
                  font=("Microsoft YaHei UI", 10), foreground="#555").pack(pady=(0, 20))

        # ---- 文件选择 ----
        file_frame = ttk.LabelFrame(main_frame, text="选择PDF文件", padding=15)
        file_frame.pack(fill=tk.X, pady=(0, 15))

        file_row = ttk.Frame(file_frame)
        file_row.pack(fill=tk.X)

        self.file_var = tk.StringVar(value="未选择文件...")
        ttk.Entry(file_row, textvariable=self.file_var, state="readonly",
                  font=("Microsoft YaHei UI", 10)).pack(
            side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 10))
        ttk.Button(file_row, text="选择PDF", command=self._select_file).pack(side=tk.RIGHT)

        # ---- 设置 ----
        settings_frame = ttk.LabelFrame(main_frame, text="处理设置", padding=15)
        settings_frame.pack(fill=tk.X, pady=(0, 15))

        # DPI
        row1 = ttk.Frame(settings_frame)
        row1.pack(fill=tk.X, pady=(0, 8))
        ttk.Label(row1, text="渲染精度 (DPI):").pack(side=tk.LEFT)
        self.dpi_var = tk.IntVar(value=200)
        ttk.Spinbox(row1, from_=72, to=600, increment=10,
                    textvariable=self.dpi_var, width=8).pack(side=tk.LEFT, padx=(10, 0))
        ttk.Label(row1, text="（越高越清晰，处理越慢）", foreground="#888",
                  font=("Microsoft YaHei UI", 9)).pack(side=tk.LEFT, padx=(5, 0))

        # 膨胀
        row2 = ttk.Frame(settings_frame)
        row2.pack(fill=tk.X, pady=(0, 8))
        ttk.Label(row2, text="红色扩散范围:").pack(side=tk.LEFT)
        self.dilate_var = tk.IntVar(value=2)
        ttk.Spinbox(row2, from_=0, to=10, increment=1,
                    textvariable=self.dilate_var, width=8).pack(side=tk.LEFT, padx=(10, 0))
        ttk.Label(row2, text="（0=精确匹配，数值越大覆盖范围越广）", foreground="#888",
                  font=("Microsoft YaHei UI", 9)).pack(side=tk.LEFT, padx=(5, 0))

        # 压缩质量
        row3 = ttk.Frame(settings_frame)
        row3.pack(fill=tk.X, pady=(0, 8))
        ttk.Label(row3, text="输出质量:").pack(side=tk.LEFT)
        self.quality_var = tk.IntVar(value=85)
        quality_scale = ttk.Scale(row3, from_=30, to=100, variable=self.quality_var,
                                  orient=tk.HORIZONTAL,
                                  command=lambda v: self.quality_label.config(
                                      text=f"{int(float(v))}%"))
        quality_scale.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(10, 10))
        self.quality_label = ttk.Label(row3, text="85%", width=5)
        self.quality_label.pack(side=tk.LEFT)

        # 检测范围预设
        row4 = ttk.Frame(settings_frame)
        row4.pack(fill=tk.X)
        ttk.Label(row4, text="红色检测范围:").pack(side=tk.LEFT)

        presets_frame = ttk.Frame(row4)
        presets_frame.pack(side=tk.LEFT, padx=(10, 0))

        self.preset_var = tk.StringVar(value="standard")
        ttk.Radiobutton(presets_frame, text="标准", value="standard",
                        variable=self.preset_var,
                        command=self._on_preset_change).pack(side=tk.LEFT, padx=(0, 10))
        ttk.Radiobutton(presets_frame, text="宽松", value="loose",
                        variable=self.preset_var,
                        command=self._on_preset_change).pack(side=tk.LEFT, padx=(0, 10))
        ttk.Radiobutton(presets_frame, text="严格", value="strict",
                        variable=self.preset_var,
                        command=self._on_preset_change).pack(side=tk.LEFT)

        # ---- 进度 ----
        progress_frame = ttk.LabelFrame(main_frame, text="处理进度", padding=15)
        progress_frame.pack(fill=tk.X, pady=(0, 15))

        self.progress_bar = ttk.Progressbar(progress_frame, mode="determinate")
        self.progress_bar.pack(fill=tk.X)

        self.status_var = tk.StringVar(value="就绪，请选择PDF文件")
        ttk.Label(progress_frame, textvariable=self.status_var,
                  font=("Microsoft YaHei UI", 9),
                  foreground="#666").pack(pady=(5, 0))

        # ---- 操作按钮 ----
        btn_frame = ttk.Frame(main_frame)
        btn_frame.pack(fill=tk.X, pady=(0, 10))

        self.process_btn = ttk.Button(btn_frame, text="▶  开始处理",
                                      command=self._start_processing,
                                      style="Accent.TButton")
        self.process_btn.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 5))

        ttk.Button(btn_frame, text="📁 批量处理",
                   command=self._batch_process).pack(
            side=tk.LEFT, fill=tk.X, expand=True, padx=(5, 5))

        ttk.Button(btn_frame, text="📂 打开输出文件夹",
                   command=self._open_output_dir).pack(
            side=tk.LEFT, fill=tk.X, expand=True, padx=(5, 0))

        # 提示
        ttk.Label(main_frame,
                  text="提示：红色印章/红头文字将被自动检测并去除，输出为新的PDF文件",
                  font=("Microsoft YaHei UI", 9),
                  foreground="#999").pack(pady=(5, 0))

    # -------- 事件处理 --------

    def _on_preset_change(self):
        preset = self.preset_var.get()
        if preset == "loose":
            self.config.red_lower1 = (0, 20, 20)
            self.config.red_upper1 = (15, 255, 255)
            self.config.red_lower2 = (150, 20, 20)
            self.config.red_upper2 = (180, 255, 255)
        elif preset == "strict":
            self.config.red_lower1 = (0, 80, 80)
            self.config.red_upper1 = (8, 255, 255)
            self.config.red_lower2 = (165, 80, 80)
            self.config.red_upper2 = (180, 255, 255)
        else:
            self.config.red_lower1 = (0, 40, 40)
            self.config.red_upper1 = (10, 255, 255)
            self.config.red_lower2 = (160, 40, 40)
            self.config.red_upper2 = (180, 255, 255)

    def _select_file(self):
        path = filedialog.askopenfilename(
            title="选择PDF文件",
            filetypes=[("PDF文件", "*.pdf"), ("所有文件", "*.*")]
        )
        if path:
            self.input_path = path
            self.file_var.set(os.path.basename(path))

    def _get_output_path(self) -> str:
        if not self.input_path:
            return ""
        dir_name = os.path.dirname(self.input_path)
        base_name = os.path.splitext(os.path.basename(self.input_path))[0]
        return os.path.join(dir_name, f"{base_name}_已去除红头.pdf")

    def _set_ui_state(self, enabled: bool):
        self.processing = not enabled
        state = tk.NORMAL if enabled else tk.DISABLED
        self.process_btn.config(state=state)
        # 其他按钮保持可用以允许浏览

    # -------- 处理线程 --------

    def _start_processing(self):
        if self.processing:
            return
        if not self.input_path:
            messagebox.showwarning("提示", "请先选择PDF文件！")
            return
        if not os.path.exists(self.input_path):
            messagebox.showerror("错误", "选择的文件不存在！")
            return

        self.config.render_dpi = self.dpi_var.get()
        self.config.dilate_iterations = self.dilate_var.get()
        self.config.jpeg_quality = self.quality_var.get()

        output_path = self._get_output_path()

        self._set_ui_state(False)
        self.progress_bar["value"] = 0
        self.status_var.set("正在处理...")

        threading.Thread(target=self._process_thread,
                         args=(output_path,), daemon=True).start()

    def _process_thread(self, output_path: str):
        try:
            def progress(pages_done, total, msg):
                self.progress_bar["maximum"] = total
                self.progress_bar["value"] = pages_done
                self.status_var.set(msg)

            result = process_pdf(self.input_path, output_path,
                                 self.config, progress_callback=progress)
            self.root.after(0, self._on_process_complete, result, output_path)
        except Exception as e:
            self.root.after(0, self._on_process_error, str(e))

    def _on_process_complete(self, result: dict, output_path: str):
        self._set_ui_state(True)
        if result["success"]:
            self.progress_bar["value"] = result["total_pages"]
            msg = (f"✅ 处理完成！\n\n"
                   f"总页数: {result['total_pages']}\n"
                   f"检测到红色内容的页: {result['pages_with_red']}\n"
                   f"成功处理页: {result['pages_processed']}\n\n"
                   f"输出文件:\n{output_path}")
            self.status_var.set(f"完成 - 输出: {os.path.basename(output_path)}")
            if messagebox.askyesno("处理完成", msg + "\n\n是否打开输出文件夹？"):
                os.startfile(os.path.dirname(output_path))
        else:
            messagebox.showerror("处理失败",
                                 f"处理出错:\n{result.get('error', '未知错误')}")
            self.status_var.set("处理失败")

    def _on_process_error(self, error: str):
        self._set_ui_state(True)
        messagebox.showerror("处理错误", f"发生异常:\n{error}")
        self.status_var.set("处理出错")

    def _batch_process(self):
        if self.processing:
            return

        paths = filedialog.askopenfilenames(
            title="选择多个PDF文件",
            filetypes=[("PDF文件", "*.pdf"), ("所有文件", "*.*")]
        )
        if not paths:
            return

        self.config.render_dpi = self.dpi_var.get()
        self.config.dilate_iterations = self.dilate_var.get()
        self.config.jpeg_quality = self.quality_var.get()

        self._set_ui_state(False)
        self.progress_bar["value"] = 0
        self.status_var.set(f"批量处理 0/{len(paths)} 个文件...")

        import json
        def run_batch():
            success = fail = 0
            for i, path in enumerate(paths):
                dir_name = os.path.dirname(path)
                base_name = os.path.splitext(os.path.basename(path))[0]
                out = os.path.join(dir_name, f"{base_name}_已去除红头.pdf")

                def progress(pages_done, total, msg):
                    self.progress_bar["value"] = pages_done
                    self.status_var.set(f"[{i+1}/{len(paths)}] {msg}")

                result = process_pdf(path, out, self.config,
                                     progress_callback=progress)
                if result["success"]:
                    success += 1
                else:
                    fail += 1

            def on_done():
                self._set_ui_state(True)
                self.progress_bar["value"] = 0
                msg = f"批量处理完成！\n\n成功: {success} 个\n失败: {fail} 个"
                self.status_var.set(
                    f"批量处理完成: 成功{success}个, 失败{fail}个")
                messagebox.showinfo("批量处理结果", msg)

            self.root.after(0, on_done)

        threading.Thread(target=run_batch, daemon=True).start()

    def _open_output_dir(self):
        if self.input_path and os.path.exists(self.input_path):
            os.startfile(os.path.dirname(self.input_path))
        else:
            os.startfile(os.path.expanduser("~\\Documents"))


def main():
    root = tk.Tk()
    RedRemoverApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
