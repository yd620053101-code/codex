# PDF红头红章去除工具

**完全独立的本地软件** — 无需安装任何运行环境，双击即可使用。

自动检测并去除PDF文件中的**红色印章**和**红头文字**，输出干净的PDF文件。

---

## 下载即用

下载 `PDF去红头工具.exe`（约95MB），双击运行即可。无需安装 Python 或任何其他依赖。

---

## 功能特点

- 🔍 **智能检测**：基于HSV色彩空间的红色区域检测，精确识别红色印章和红头文字
- 🖼️ **图像修复**：使用Telea图像修复算法填充去除区域，与背景自然融合
- ⚡ **多线程处理**：并行处理多页PDF，大幅提升处理速度
- 📁 **批量处理**：支持一次处理多个PDF文件
- 🎛️ **灵活配置**：可调节红色检测范围、渲染精度、输出质量

## 参数说明

| 参数 | 说明 | 默认值 |
|------|------|--------|
| 渲染精度 | 页面渲染DPI，越高越清晰但速度越慢 | 200 |
| 红色扩散范围 | 在检测到的红色区域周围扩大处理范围 | 2 |
| 输出质量 | JPEG压缩质量百分比 | 85% |
| 红色检测范围 | 标准/宽松/严格 三档预设 | 标准 |

## 工作原理

1. 使用 PyMuPDF 将PDF每页渲染为高清图像
2. 将图像转换为 HSV 色彩空间，检测红色像素区域
3. 对检测到的红色区域进行形态学处理（去噪+膨胀）
4. 使用图像修复算法填充红色区域
5. 将处理后的图像重新组装为新的PDF文件

## 注意事项

- 处理后输出为图片型PDF，文字不再可选中和搜索
- 建议处理前备份原始文件
- 浅红色/粉红色可能需要调整为"宽松"模式
- 页面上所有红色内容都会被一并去除（包括红色图表等）

---

## 开发者：从源码运行

```bash
pip install -r requirements.txt
cd src
python main.py
```

## 开发者：重新打包EXE

```bash
python -m venv build_venv
build_venv\Scripts\python -m pip install PyMuPDF opencv-python-headless numpy Pillow pyinstaller
cd src
..\build_venv\Scripts\python -m PyInstaller --onefile --windowed --name "PDF去红头工具" --clean --noconfirm --collect-all fitz --collect-all cv2 --collect-all numpy --collect-all PIL main.py
```
