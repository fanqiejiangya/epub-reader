import os
import zipfile
import tempfile
import shutil
import re  # 提前导入re，避免运行时报错
from lxml import etree
from PIL import Image, ImageTk
import tkinter as tk
from tkinter import filedialog, messagebox

class SimpleEpubComicReader:
    def __init__(self, root):
        self.root = root
        self.root.title("极简EPUB漫画阅读器（双页从右往左）")
        self.root.geometry("960x720")  # 调整为横屏，适配双页排版

        # 核心变量
        self.temp_dir = ""          # EPUB解压临时目录
        self.image_paths = []       # 所有漫画图片路径
        self.current_double_page = 0  # 当前双页组索引（0=第1-2页，1=第3-4页...）

        # 极简UI
        self._init_ui()

    def _init_ui(self):
        """初始化极简UI"""
        # 打开文件按钮
        self.open_btn = tk.Button(self.root, text="选择EPUB漫画", command=self.open_epub)
        self.open_btn.pack(pady=10)

        # 双页展示画布（分为左右两个区域，右页先显示）
        self.canvas_frame = tk.Frame(self.root, bg="black")
        self.canvas_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # 右页（先读的页，对应从右往左）
        self.canvas_right = tk.Canvas(self.canvas_frame, bg="gray10")
        self.canvas_right.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=(5, 0))
        # 左页（后读的页）
        self.canvas_left = tk.Canvas(self.canvas_frame, bg="gray10")
        self.canvas_left.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=(0, 5))

        # ========== 关键修改1：互换上一组/下一组按钮位置 ==========
        # 翻页按钮（调整为“下一组/上一组”，贴合从右往左逻辑）
        btn_frame = tk.Frame(self.root)
        btn_frame.pack(pady=10, fill=tk.X)  # 让按钮框架占满宽度，方便居中

        # 原位置：prev_double_btn在LEFT，next_double_btn在RIGHT
        # 新位置：next_double_btn在LEFT，prev_double_btn在RIGHT
        self.next_double_btn = tk.Button(btn_frame, text="下一组", command=self.next_double_page)
        self.next_double_btn.pack(side=tk.LEFT, padx=20)
        
        self.page_label = tk.Label(btn_frame, text="0/0")  # 新增页码显示，方便查看
        # 修复：pack的side只能用left/right/top/bottom，居中用anchor+expand
        self.page_label.pack(side=tk.LEFT, fill=tk.X, expand=True)
        
        self.prev_double_btn = tk.Button(btn_frame, text="上一组", command=self.prev_double_page)
        self.prev_double_btn.pack(side=tk.RIGHT, padx=20)

        # ========== 关键修改2：绑定画布点击事件 ==========
        # 绑定右画布点击事件（右侧区域点上一组）
        self.canvas_right.bind("<Button-1>", self.on_right_canvas_click)
        # 绑定左画布点击事件（左侧区域点下一组）
        self.canvas_left.bind("<Button-1>", self.on_left_canvas_click)

    def on_right_canvas_click(self, event):
        """点击右侧画布：右侧区域跳上一组"""
        # 获取画布宽度
        canvas_width = self.canvas_right.winfo_width()
        # 判断点击位置是否在画布右侧1/3区域
        if event.x > canvas_width * 2/3:
            self.prev_double_page()

    def on_left_canvas_click(self, event):
        """点击左侧画布：左侧区域跳下一组"""
        # 获取画布宽度
        canvas_width = self.canvas_left.winfo_width()
        # 判断点击位置是否在画布左侧1/3区域
        if event.x < canvas_width * 1/3:
            self.next_double_page()

    def open_epub(self):
        """打开并解析EPUB文件"""
        # 选择EPUB文件
        epub_path = filedialog.askopenfilename(filetypes=[("EPUB文件", "*.epub")])
        if not epub_path:
            return

        # 清理旧数据
        self._clean_temp()
        self.image_paths.clear()
        self.current_double_page = 0

        try:
            # 1. 解压EPUB到临时目录
            self.temp_dir = tempfile.mkdtemp()
            with zipfile.ZipFile(epub_path, 'r') as zf:
                zf.extractall(self.temp_dir)

            # 2. 找到OPF文件
            opf_path = self._find_opf()
            if not opf_path:
                messagebox.showerror("错误", "未找到OPF配置文件")
                return

            # 3. 解析OPF获取XHTML页面路径
            xhtml_paths = self._parse_opf_get_xhtml(opf_path)
            if not xhtml_paths:
                messagebox.showerror("错误", "未找到漫画页面")
                return

            # 4. 从XHTML提取图片路径
            self.image_paths = self._get_images_from_xhtml(xhtml_paths)
            if not self.image_paths:
                messagebox.showerror("错误", "未找到漫画图片")
                return

            # 显示第一组双页
            self.show_double_page(0)
            
        except Exception as e:
            messagebox.showerror("错误", f"解析失败：{str(e)}")
            self._clean_temp()

    def _find_opf(self):
        """查找OPF文件（核心配置文件）"""
        for root, _, files in os.walk(self.temp_dir):
            for file in files:
                if file.endswith(".opf"):
                    return os.path.join(root, file)
        return None

    def _parse_opf_get_xhtml(self, opf_path):
        """解析OPF，获取所有XHTML页面路径"""
        tree = etree.parse(opf_path)
        ns = {"opf": "http://www.idpf.org/2007/opf"}
        # 筛选出XHTML类型的资源
        items = tree.xpath("//opf:item[@media-type='application/xhtml+xml']", namespaces=ns)
        
        opf_dir = os.path.dirname(opf_path)
        xhtml_paths = []
        for item in items:
            href = item.get("href")
            full_path = os.path.normpath(os.path.join(opf_dir, href))
            if os.path.exists(full_path):
                xhtml_paths.append(full_path)
        
        # 按页码排序（Page_1、Page_2...）
        xhtml_paths.sort(key=lambda x: int(re.search(r"Page_(\d+)", x).group(1)) if re.search(r"Page_(\d+)", x) else 0)
        return xhtml_paths

    def _get_images_from_xhtml(self, xhtml_paths):
        """从XHTML中提取图片路径"""
        image_paths = []
        ns = {"xhtml": "http://www.w3.org/1999/xhtml"}
        
        for xhtml_path in xhtml_paths:
            try:
                tree = etree.parse(xhtml_path)
                img_tags = tree.xpath("//xhtml:img", namespaces=ns)
                for img in img_tags:
                    img_src = img.get("src")
                    if img_src:
                        img_path = os.path.normpath(os.path.join(os.path.dirname(xhtml_path), img_src))
                        if os.path.exists(img_path):
                            image_paths.append(img_path)
            except:
                continue
        return image_paths

    def _load_single_image(self, canvas, page_idx):
        """加载单张图片到指定画布"""
        canvas.delete("all")  # 清空画布
        if 0 <= page_idx < len(self.image_paths):
            # 读取并缩放图片（适配画布）
            img = Image.open(self.image_paths[page_idx])
            canvas_w = canvas.winfo_width() or 640  # 双页各占一半宽度
            canvas_h = canvas.winfo_height() or 960
            img.thumbnail((canvas_w, canvas_h), Image.Resampling.LANCZOS)
            
            # 显示图片
            tk_img = ImageTk.PhotoImage(img)
            canvas.create_image(canvas_w//2, canvas_h//2, image=tk_img)
            canvas.image = tk_img  # 保存引用，避免被GC回收

    def show_double_page(self, double_page_idx):
        """显示指定双页组（核心：双页排版+从右往左）"""
        if double_page_idx < 0:
            return
        
        # 计算当前双页组的页码：double_page_idx=0 → 0(右)/1(左)，double_page_idx=1 → 2(右)/3(左)...
        right_page_idx = double_page_idx * 2    # 右页（先读）
        left_page_idx = double_page_idx * 2 + 1 # 左页（后读）
        
        # 更新当前双页组索引
        self.current_double_page = double_page_idx
        
        # 加载右页（必加载）
        self._load_single_image(self.canvas_right, right_page_idx)
        # 加载左页（若存在）
        if left_page_idx < len(self.image_paths):
            self._load_single_image(self.canvas_left, left_page_idx)
        else:
            self.canvas_left.delete("all")  # 最后一页无左页，清空
        
        # 更新页码显示
        total_double_pages = (len(self.image_paths) + 1) // 2  # 总双页组数
        current_right = right_page_idx + 1
        current_left = left_page_idx + 1 if left_page_idx < len(self.image_paths) else current_right
        self.page_label.config(text=f"第{current_right}-{current_left}页 / 共{len(self.image_paths)}页")
        
        # 禁用/启用翻页按钮
        self.prev_double_btn.config(state=tk.NORMAL if self.current_double_page > 0 else tk.DISABLED)
        self.next_double_btn.config(state=tk.NORMAL if (self.current_double_page + 1) * 2 < len(self.image_paths) else tk.DISABLED)

    def prev_double_page(self):
        """上一组双页（往漫画前面翻）"""
        if self.current_double_page > 0:
            self.show_double_page(self.current_double_page - 1)

    def next_double_page(self):
        """下一组双页（往漫画后面翻，从右往左翻页核心）"""
        if (self.current_double_page + 1) * 2 < len(self.image_paths):
            self.show_double_page(self.current_double_page + 1)

    def _clean_temp(self):
        """清理临时目录"""
        if self.temp_dir and os.path.exists(self.temp_dir):
            shutil.rmtree(self.temp_dir, ignore_errors=True)
        self.temp_dir = ""

    def __del__(self):
        """程序退出时清理临时文件"""
        self._clean_temp()

if __name__ == "__main__":
    root = tk.Tk()
    app = SimpleEpubComicReader(root)
    root.mainloop()