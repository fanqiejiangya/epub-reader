import zipfile
from bs4 import BeautifulSoup
import tkinter as tk
from tkinter import filedialog

def show_reading_order():
    file_path = filedialog.askopenfilename(filetypes=[("EPUB", "*.epub")])
    if not file_path:
        return
    
    with zipfile.ZipFile(file_path, 'r') as epub:
        # 找到OPF文件
        opf_file = next(f for f in epub.namelist() if f.endswith('.opf'))
        
        # 解析OPF
        soup = BeautifulSoup(epub.read(opf_file), 'xml')
        
        # 获取阅读顺序
        print("\n=== 阅读顺序 ===")
        spine = soup.find('spine')
        manifest = soup.find('manifest')
        
        for i, itemref in enumerate(spine.find_all('itemref'), 1):
            item_id = itemref.get('idref')
            item = manifest.find('item', {'id': item_id})
            if item:
                print(f"{i}. {item.get('href')}")

# 简单文件选择
root = tk.Tk()
root.withdraw()  # 隐藏主窗口
show_reading_order()