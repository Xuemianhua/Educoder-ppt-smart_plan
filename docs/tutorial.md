# 图文使用教程

这篇教程面向第一次用的人：从打开网页到拿到 PDF，一共 4 步。

![界面截图](images/screenshot.png)

---

## 第 1 步：打开课件页

用浏览器（Edge / Chrome）登录头歌，打开你要下载的那个智慧学习的课件页，地址类似：

```
https://www.educoder.net/classrooms/student/<课程ID>/smart_plan/<计划ID>/ppt_info/info
```

把**整条网址**复制下来，粘贴到程序里的 **① 课件页网址**。

> 工具会从网址里认出「课程 ID」和「计划 ID」。你不需要自己拆。

---

## 第 2 步：找到请求头

1. 在这一页按 `F12`，打开开发者工具。或者在空旷的地方右键，找到检查（以edge为例）。
![检查](images/检查.png)
2. 切到 **网络（Network）** 标签
![network](images/网络.png)
3. 按 `F5` 刷新页面,或者点下检查页面下的刷新按钮。
4. 在请求列表里找到"setting.json"点开。
![找不到说明你没在智慧学习的具体某个课件的页面下](images/setting.png)
5. 在右边点 **标头（Headers）**，往下滚到 **请求标头（Request Headers）**,点击"原始"可以很方便的把整个复制下来。
![Request Headers](images/请求头.png)
6. 从第一行开始，把整块内容都选中、复制

把复制的内容粘贴到程序里的 **② 请求头** 框。

> **懒人办法**：直接右键那条请求 → **复制（Copy）** → **以 cURL 格式复制（Copy as cURL）**，
> 然后整段粘贴进 ②，工具会自动从里面挑出需要的字段。

工具只关心这几个字段，其余（`Accept-Encoding`、`sec-ch-ua` 等）会被自动忽略：

| 字段 | 作用 |
|---|---|
| `Pc-Authorization` | 你的登录态令牌 |
| `X-EDU-Signature` | 请求签名 |
| `X-EDU-Timestamp` | 签名时间戳 |
| `Cookie` | 会话信息（里面有 `_educoder_session`） |
| `Referer` / `User-Agent` | 告诉服务器请求来自哪个页面、什么浏览器 |

---

## 第 3 步：点「开始提取」

- 输出目录默认是程序旁边的 `out\`，可以点「浏览…」改
- 勾选 **下载后自动转成 PDF** 会紧接着调用 PowerPoint / LibreOffice 转换
- 点 **开始提取** 后看下面的运行日志

成功时日志会像这样：

```
课程 ID：YOUR_COURSE_ID    计划 ID：YOUR_PLAN_ID
输出目录：...\out
正在获取课件信息…
课件：某门课的名字
已下载：...\out\某门课的名字.pptx（6.17 MB）
正在用本机 PowerPoint 转换 PDF…
已生成 PDF：...\out\某门课的名字.pdf
完成 ✔
```

---

## 第 4 步：打开输出目录

点 **打开目录**，里面就是 `.pptx`（以及 `.pdf`）。

如果勾选了「记住填写内容」，下次打开程序会自动填好网址和请求头；
但**登录态和签名会过期**（几天到两周），到时候重新做一遍第 2 步，把新的请求头粘进去覆盖即可。

---

## 常见报错

| 提示 | 原因 | 解决 |
|---|---|---|
| `接口返回 -102: 服务器时间与您的设备时间不匹配` | 伪装成时间错误的拒访提示；登录态或签名过期 | 重新抓请求头，注意要选 `data.educoder.net` 的请求 |
| `缺少 X-EDU-Signature 或 X-EDU-Timestamp` | 粘的是网页/图片请求，不是接口请求 | 选一条 `data.educoder.net` 的 `.json` 请求再复制 |
| `该课件没有附件直链` | 这个课件不是以 PPT 附件形式提供的 | 目前版本不支持该类型 |
| `没有找到可用的转换工具` | 机器上没有 PowerPoint / LibreOffice | 只下 PPTX 就行；或安装 LibreOffice |
| `没有 tkinter` | Python 安装时没带 tcl/tk | Windows 重装 python.org 安装包；Linux 装 `python3-tk` |
