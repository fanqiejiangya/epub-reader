import zipfile
from bs4 import BeautifulSoup
import tkinter as tk
from tkinter import filedialog

def analyze_epub():
    file_path = filedialog.askopenfilename(filetypes=[("EPUB", "*.epub")])
    if not file_path:
        return
    
    with zipfile.ZipFile(file_path, 'r') as epub:
        # 1. 文件列表
        print("\n=== 所有文件 ===")
        for f in epub.namelist():
            print(f)
        
        # 2. 找到OPF
        opf_file = next(f for f in epub.namelist() if f.endswith('.opf'))
        print(f"\n=== OPF文件 ===\n{opf_file}")
        
        # 3. 解析OPF
        soup = BeautifulSoup(epub.read(opf_file), 'xml')
        
        # 4. 元数据
        print("\n=== 元数据 ===")
        metadata = soup.find('metadata')
        if metadata:
            for tag in ['title', 'creator', 'language', 'publisher', 'date']:
                elem = metadata.find(tag)
                if elem:
                    print(f"{tag}: {elem.text}")
        
        # 5. 所有文件清单
        print("\n=== 文件清单(manifest) ===")
        manifest = soup.find('manifest')
        for item in manifest.find_all('item'):
            print(f"ID: {item.get('id')}, Href: {item.get('href')}, Media-type: {item.get('media-type')}")
        
        # 6. 阅读顺序
        print("\n=== 阅读顺序(spine) ===")
        spine = soup.find('spine')
        for i, itemref in enumerate(spine.find_all('itemref'), 1):
            item_id = itemref.get('idref')
            item = manifest.find('item', {'id': item_id})
            if item:
                print(f"{i}. {item.get('href')} (linear: {itemref.get('linear', 'yes')})")
        
        # 7. 目录
        print(f"\n=== 目录 ===\nTOC ID: {spine.get('toc')}")

# 运行
root = tk.Tk()
root.withdraw()
analyze_epub()
input("\n按回车退出...")