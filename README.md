# 头歌课件下载器（EduCoder PPT Downloader）

> 把你在头歌（EduCoder）上能看到的智慧学习，一键提取成**原始 PPTX**，并可自动转成 **PDF**。

[![Download](https://img.shields.io/github/v/release/Xuemianhua/Educoder-ppt-smart_plan)](https://github.com/Xuemianhua/Educoder-ppt-smart_plan/releases/latest)

![界面截图](docs/images/screenshot.png)

非官方小工具，图形界面，填两样东西就能用：**课件页网址** + **浏览器请求头**。

---

## 功能

- 粘贴课件页网址，自动识别课程 ID / 计划 ID
- 支持整段粘贴 F12 里的请求标头，也支持 `Copy as cURL` 的内容
- 直接下载网站提供的**原始 PPTX**（不是逐页截图），文字可复制、可搜索
- 下载后可选自动转 PDF：Windows 用本机 PowerPoint，macOS / Linux 用 LibreOffice
- 一键提取，后台线程执行不卡界面
- 记住上次填写内容（仅保存在本机 `config.json`，已加入 `.gitignore`）

## 快速开始

### 方式一：下载 exe（Windows，免装 Python）

到仓库的 [Releases 页面](https://github.com/Xuemianhua/Educoder-ppt-smart_plan/releases/latest) 页面下载 `educoder-ppt-gui.exe`，双击运行即可。

### 方式二：从源码运行

需要 Python 3.9+（Windows 官方安装包默认带 tkinter）。

```bash
pip install -r requirements.txt
python main.py
```

Windows 也可以直接双击 `run.bat`。

## 使用步骤

1. **粘贴网址**：用浏览器打开要看的那页课件（保持登录），把地址栏里整条网址复制到 ①
2. **粘贴请求头**：按 `F12` → **网络 / Network** → 刷新页面 → 点开一条 `data.educoder.net` 开头的请求 → **标头 / Headers** → **请求标头 / Request Headers**，整段复制粘贴到 ②
   - 或者右键那条请求 → **复制** → **以 cURL 格式复制**，整段粘贴也行
   - 工具只需要其中的 `Pc-Authorization`、`X-EDU-Signature`、`X-EDU-Timestamp`、`Cookie`、`Referer`、`User-Agent`
   - 
3. **点「开始提取」**，等着看日志。成功后在输出目录里得到 `.pptx`（勾选了转 PDF 的话还有 `.pdf`）

更细的图文步骤见 [docs/tutorial.md](docs/tutorial.md)。

## 常见问题

**Q：为什么需要请求头里那几个 `X-EDU-*` 字段？**
A：头歌的 API 会校验 `Pc-Authorization`（登录态）和 `X-EDU-Signature`（签名）。缺了会返回 `-102 服务器时间与您的设备时间不匹配` —— 这句提示是幌子，实际是拒绝访问。

**Q：过几天再用就提示 -102 了？**
A：登录态和签名会过期，重新按「使用步骤 2」抓一次请求头粘进去即可。

**Q：转换 PDF 失败？**
A：Windows 需要装有 Microsoft PowerPoint；macOS / Linux 需要安装 LibreOffice（`soffice` 命令）。只下载 PPTX 不转 PDF 则不需要这些。

**Q：提示没有 tkinter？**
A：Windows 用 python.org 的安装包（默认带 tcl/tk）；Ubuntu 等 Linux 上执行 `sudo apt install python3-tk`。

**Q：下载的课件能分享吗？**
A：版权归原作者和平台所有，请仅用于个人学习备份，不要把下载到的课件传到仓库或公开传播。

## 项目结构

```
educoder-ppt-gui/
├── main.py                 # 入口
├── app/
│   ├── parser.py           # 解析网址、请求头、cURL
│   ├── core.py             # 调用接口、下载课件
│   ├── converter.py        # PPTX → PDF（PowerPoint / LibreOffice）
│   └── ui.py               # tkinter 图形界面
├── tests/                  # 单元测试
├── docs/tutorial.md        # 图文使用教程
├── examples/config.example.json  # 配置字段样板（不含真实凭证）
├── requirements.txt
├── run.bat                 # Windows 双击启动
└── LICENSE
```

## 开发

```bash
python -m unittest discover -s tests -v
```

打包 Windows 单文件 exe（需先 `pip install pyinstaller`）：

```bash
pyinstaller --noconfirm --clean --onefile --windowed --name educoder-ppt-gui main.py
```

## 免责声明

- 本项目是个人学习作品，**与头歌（EduCoder）官方无关**。
- 仅用于备份**你自己有权访问**的课程资料，请遵守目标网站的服务条款与相关法律法规。
- 下载的课件版权归原作者及平台所有，**请勿传播、售卖或用于商业用途**。
- 请勿把 `config.json` 或抓到的请求头提交到仓库 / 发给他人，里面是你的登录凭证。

## License

[MIT](LICENSE)
