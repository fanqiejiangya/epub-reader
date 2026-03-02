import os
import zipfile
import tempfile
import shutil
from lxml import etree
from PIL import Image, ImageTk
import tkinter as tk
from tkinter import filedialog, messagebox

class SimpleEpubComicReader:
    def __init__(self, root):
        self.root = root
        self.root.title("极简EPUB漫画阅读器")
        self.root.geometry("960x1280")  # 漫画常用分辨率

        # 核心变量
        self.temp_dir = ""          # EPUB解压临时目录
        self.image_paths = []       # 所有漫画图片路径
        self.current_page = 0       # 当前页码

        # 极简UI
        self._init_ui()

    def _init_ui(self):
        """初始化极简UI"""
        # 打开文件按钮
        self.open_btn = tk.Button(self.root, text="选择EPUB漫画", command=self.open_epub)
        self.open_btn.pack(pady=10)

        # 图片展示画布
        self.canvas = tk.Canvas(self.root, bg="black")
        self.canvas.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        # 翻页按钮
        btn_frame = tk.Frame(self.root)
        btn_frame.pack(pady=10)

        tk.Button(btn_frame, text="上一页", command=self.prev_page).pack(side=tk.LEFT, padx=20)
        tk.Button(btn_frame, text="下一页", command=self.next_page).pack(side=tk.RIGHT, padx=20)

    def open_epub(self):
        """打开并解析EPUB文件"""
        # 选择EPUB文件
        epub_path = filedialog.askopenfilename(filetypes=[("EPUB文件", "*.epub")])
        if not epub_path:
            return

        # 清理旧数据
        self._clean_temp()
        self.image_paths.clear()
        self.current_page = 0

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

            # 显示第一页
            self.show_page(0)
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

    def show_page(self, page_idx):
        """显示指定页码的图片"""
        if 0 <= page_idx < len(self.image_paths):
            self.current_page = page_idx
            # 读取并缩放图片（适配画布）
            img = Image.open(self.image_paths[page_idx])
            canvas_w = self.canvas.winfo_width() or 960
            canvas_h = self.canvas.winfo_height() or 1280
            img.thumbnail((canvas_w, canvas_h), Image.Resampling.LANCZOS)
            
            # 显示图片
            self.tk_img = ImageTk.PhotoImage(img)
            self.canvas.delete("all")
            self.canvas.create_image(canvas_w//2, canvas_h//2, image=self.tk_img)

    def prev_page(self):
        """上一页"""
        if self.current_page > 0:
            self.show_page(self.current_page - 1)

    def next_page(self):
        """下一页"""
        if self.current_page < len(self.image_paths) - 1:
            self.show_page(self.current_page + 1)

    def _clean_temp(self):
        """清理临时目录"""
        if self.temp_dir and os.path.exists(self.temp_dir):
            shutil.rmtree(self.temp_dir, ignore_errors=True)
        self.temp_dir = ""

    def __del__(self):
        """程序退出时清理临时文件"""
        self._clean_temp()

if __name__ == "__main__":
    # 解决PIL的re依赖问题（精简版补充）
    import re
    root = tk.Tk()
    app = SimpleEpubComicReader(root)
    root.mainloop()