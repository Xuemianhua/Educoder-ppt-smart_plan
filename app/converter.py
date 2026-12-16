"""把 PPTX 转成 PDF：Windows 用本机 PowerPoint，其它系统用 LibreOffice。"""
import os
import shutil
import subprocess
import sys

_PS_SCRIPT = r"""
param([string]$Src, [string]$Dst)
$ErrorActionPreference = "Stop"
$ppt = New-Object -ComObject PowerPoint.Application
try {
  $pres = $ppt.Presentations.Open($Src, $true, $false, $false)
  try { $pres.SaveAs($Dst, 32) } finally { $pres.Close() }
} finally {
  $ppt.Quit()
  [System.Runtime.InteropServices.Marshal]::ReleaseComObject($ppt) | Out-Null
}
"""


def convert_pptx_to_pdf(pptx_path: str, out_path: str = None, log=print) -> str:
    """返回生成的 PDF 路径。找不到转换器时抛 RuntimeError。"""
    if out_path is None:
        out_path = os.path.splitext(pptx_path)[0] + ".pdf"
    if os.path.exists(out_path):
        log(f"PDF 已存在，跳过：{out_path}")
        return out_path

    if sys.platform == "win32" and _convert_with_powerpoint(pptx_path, out_path, log):
        return out_path
    if _convert_with_soffice(pptx_path, out_path, log):
        return out_path

    raise RuntimeError(
        "没有找到可用的转换工具：Windows 需要安装 Microsoft PowerPoint；"
        "其它系统需要安装 LibreOffice（命令 soffice）。"
    )


def _convert_with_powerpoint(src: str, dst: str, log) -> bool:
    """通过 PowerPoint COM 转换。脚本只用 ASCII 字符，中文路径通过参数传入。"""
    exe = shutil.which("powershell") or shutil.which("pwsh")
    if not exe:
        return False
    script = os.path.join(os.environ.get("TEMP", "."), "_edu_ppt_convert.ps1")
    try:
        with open(script, "w", encoding="utf-8-sig") as f:
            f.write(_PS_SCRIPT)
        log("正在用本机 PowerPoint 转换 PDF…")
        r = subprocess.run(
            [exe, "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", script, "-Src", src, "-Dst", dst],
            capture_output=True, timeout=600,
        )
    except Exception as e:  # noqa: BLE001
        log(f"PowerPoint 转换失败：{e}")
        return False
    finally:
        try:
            os.remove(script)
        except OSError:
            pass
    if r.returncode == 0 and os.path.exists(dst):
        log(f"已生成 PDF：{dst}")
        return True
    err = (r.stderr or r.stdout or b"").decode("utf-8", "replace").strip()
    log(f"PowerPoint 转换失败：{err[:300]}")
    return False


def _convert_with_soffice(src: str, dst: str, log) -> bool:
    exe = shutil.which("soffice") or shutil.which("libreoffice")
    if not exe:
        return False
    log("正在用 LibreOffice 转换 PDF…")
    outdir = os.path.dirname(dst)
    try:
        r = subprocess.run(
            [exe, "--headless", "--convert-to", "pdf", "--outdir", outdir, src],
            capture_output=True, timeout=600,
        )
    except Exception as e:  # noqa: BLE001
        log(f"LibreOffice 转换失败：{e}")
        return False
    produced = os.path.join(outdir, os.path.splitext(os.path.basename(src))[0] + ".pdf")
    if r.returncode == 0 and os.path.exists(produced):
        if produced != dst:
            os.replace(produced, dst)
        log(f"已生成 PDF：{dst}")
        return True
    log("LibreOffice 转换失败：" + (r.stderr or b"").decode("utf-8", "replace")[:300])
    return False
