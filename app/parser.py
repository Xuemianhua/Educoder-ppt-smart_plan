"""解析用户输入：课件网址、浏览器请求头（或 cURL）。"""
import re

SMART_PLAN_RE = re.compile(r"/classrooms/(?:student/)?([^/?#]+)/smart_plan/([^/?#]+)")
HEADER_RE = re.compile(r"^\s*([A-Za-z0-9-]+)\s*:\s*(.*?)\s*$")

# 下载时真正需要的请求头（小写名）
WANTED_HEADERS = {
    "cookie",
    "pc-authorization",
    "x-edu-signature",
    "x-edu-timestamp",
    "referer",
    "user-agent",
}


def parse_classroom_url(url: str):
    """从课件页网址中提取 (课程ID, 计划ID)。

    支持的形态：
      https://www.educoder.net/classrooms/student/<课程ID>/smart_plan/<计划ID>/ppt_info/info
      https://www.educoder.net/classrooms/<课程ID>/smart_plan/<计划ID>/...
    """
    m = SMART_PLAN_RE.search(url or "")
    if not m:
        raise ValueError(
            "无法从网址中识别课件，请确认网址形如：\n"
            "https://www.educoder.net/classrooms/student/<课程ID>/smart_plan/<计划ID>/ppt_info/info"
        )
    return m.group(1), m.group(2)


def parse_headers_text(text: str) -> dict:
    """解析从浏览器复制的请求头文本，返回 {小写名: 值}。

    支持两种来源：
      1. F12 → 网络 → 请求标头 里整段复制的内容（可能带 GET /api/... HTTP/1.1 首行）
      2. 右键“以 cURL 格式复制”得到的 curl 命令（-H 'Name: value'）
    """
    text = (text or "").strip()
    if not text:
        return {}

    if text.lower().startswith("curl ") or " -H " in text or "\n-H " in text:
        raw_lines = [h for _, h in re.findall(r"-H\s+(['\"])(.*?)\1", text)]
    else:
        raw_lines = text.splitlines()

    headers = {}
    for line in raw_lines:
        line = line.strip().strip("'\"")
        if not line or line.startswith(("GET ", "POST ", "HTTP/")):
            continue
        m = HEADER_RE.match(line)
        if not m:
            continue
        name = m.group(1).lower()
        if name in WANTED_HEADERS:
            headers[name] = m.group(2).strip()
    return headers


def headers_to_credentials(headers: dict) -> dict:
    """从请求头字典里挑出下载需要的字段。

    返回:
      token       Pc-Authorization（没有则用 Cookie 里的 _educoder_session）
      signature   X-EDU-Signature
      timestamp   X-EDU-Timestamp
      referer     Referer（可空）
      user_agent  User-Agent（可空）
      cookies     Cookie 解析后的 dict
    """
    h = {str(k).lower(): str(v) for k, v in (headers or {}).items()}

    cookies = {}
    for part in h.get("cookie", "").split(";"):
        if "=" in part:
            k, v = part.split("=", 1)
            cookies[k.strip()] = v.strip()

    token = h.get("pc-authorization") or cookies.get("_educoder_session", "")
    if not token:
        raise ValueError("请求头里既没有 Pc-Authorization，也没有 Cookie 里的 _educoder_session。")
    if not h.get("x-edu-signature") or not h.get("x-edu-timestamp"):
        raise ValueError("请求头里缺少 X-EDU-Signature 或 X-EDU-Timestamp，请确认复制的是 data.educoder.net 的请求。")

    return {
        "token": token,
        "signature": h["x-edu-signature"],
        "timestamp": h["x-edu-timestamp"],
        "referer": h.get("referer", ""),
        "user_agent": h.get("user-agent", ""),
        "cookies": cookies,
    }
