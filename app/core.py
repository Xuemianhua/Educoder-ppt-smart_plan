"""调用头歌接口：取课件元数据、下载原始 PPTX。"""
import os
import re

import requests

API = "https://data.educoder.net"
WEB = "https://www.educoder.net"
DEFAULT_UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36 Edg/131.0.0.0"
)


class EduCoderError(RuntimeError):
    """接口或下载出错，message 可直接展示给用户。"""


def safe_filename(name: str) -> str:
    """去掉 Windows 文件名里不允许的字符。"""
    name = re.sub(r'[<>:"/\\|?*\r\n\t]', "_", name or "").strip()
    return name or "courseware"


class EduCoderClient:
    def __init__(self, course_id: str, plan_id: str, cred: dict, timeout: int = 30):
        self.course_id = course_id
        self.plan_id = plan_id
        self.timeout = timeout
        self.session = requests.Session()
        self.session.headers.update(
            {
                "Accept": "application/json, text/plain, */*",
                "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
                "Content-Type": "application/json; charset=utf-8",
                "Origin": WEB,
                "Pc-Authorization": cred["token"],
                "Referer": cred.get("referer")
                or f"{WEB}/classrooms/student/{course_id}/smart_plan/{plan_id}/ppt_info/info?s=1",
                "User-Agent": cred.get("user_agent") or DEFAULT_UA,
                "X-EDU-Signature": cred["signature"],
                "X-EDU-Timestamp": cred["timestamp"],
                "X-EDU-Type": "pc",
                "X-Original-Host": "www.educoder.net",
                "X-Original-Origin": "https://www.educoder.net",
                "X-Original-Protocol": "https:",
            }
        )
        self.session.cookies.update(cred.get("cookies") or {})
        if not self.session.cookies.get("_educoder_session"):
            self.session.cookies.set("_educoder_session", cred["token"], domain=".educoder.net")

    def plan_info(self) -> dict:
        """GET /api/courses/{course}/smart_plans/{plan}.json"""
        url = f"{API}/api/courses/{self.course_id}/smart_plans/{self.plan_id}.json"
        try:
            r = self.session.get(url, timeout=self.timeout)
        except requests.RequestException as e:
            raise EduCoderError(f"网络请求失败：{e}") from e
        try:
            data = r.json()
        except ValueError as e:
            raise EduCoderError(f"接口返回了非 JSON 内容（HTTP {r.status_code}）") from e
        if data.get("status") != 0:
            msg = data.get("message", "")
            hint = ""
            if data.get("status") == -102:
                hint = "（通常是登录态或签名已过期，请重新抓一次请求头）"
            raise EduCoderError(f"接口返回 {data.get('status')}: {msg}{hint}")
        return data["data"]

    def download(self, outdir: str, progress=None) -> str:
        """下载课件到 outdir，返回保存路径。"""
        def log(msg):
            if progress:
                progress(msg)

        info = self.plan_info()
        att = info.get("attachment") or {}
        link = att.get("download_url")
        if not link:
            raise EduCoderError("该课件没有附件直链，无法下载。")
        title = att.get("title") or f"{info.get('name') or self.plan_id}.pptx"
        if not title.lower().endswith((".pptx", ".ppt")):
            title += ".pptx"

        os.makedirs(outdir, exist_ok=True)
        dest = os.path.join(outdir, safe_filename(title))
        log(f"课件：{info.get('name') or self.plan_id}")

        with self.session.get(link, timeout=180, stream=True) as r:
            if r.status_code != 200:
                raise EduCoderError(f"文件下载失败：HTTP {r.status_code}")
            total = 0
            tmp = dest + ".part"
            with open(tmp, "wb") as f:
                for chunk in r.iter_content(1 << 16):
                    if chunk:
                        f.write(chunk)
                        total += len(chunk)
            os.replace(tmp, dest)
        log(f"已下载：{dest}（{total / 1024 / 1024:.2f} MB）")
        return dest
