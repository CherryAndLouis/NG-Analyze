import subprocess
from pathlib import Path

def batch_emf_to_png(root, width=600, inkscape_cmd="inkscape", overwrite=False):
    root = Path(root)
    exts = (".emf", ".wmf")
    for src in root.rglob("*"):
        if src.is_file() and src.suffix.lower() in exts:
            png = src.with_suffix(".png")
            if png.exists() and not overwrite:
                continue
            print(f"开始转化{src}")
            subprocess.run(
                [
                    inkscape_cmd, str(src),
                    "--export-type=png",
                    f"--export-filename={png}",
                    f"--export-width={width}",
                ],
                check=True
            )
            

batch_emf_to_png("/home/g23702/project/press/09-三层技术-IP路由/05-IS-IS/IS-IS配置/media", width=600, overwrite=False)


import re
from pathlib import Path

_PATTERN = re.compile(
    r'([A-Za-z]:[\\/].*?[\\/])'          # 盘符路径前缀（不使用，仅用于定位）
    r'([^\\/]+)'                         # media 的上一级目录名（如：IS-IS命令）
    r'[\\/]media[\\/]'
    r'([^ \t\r\n{}]+?)'                  # media 下的相对路径/文件名（不含空白与{}）
    r'\.wmf'                             # 扩展名
    r'(?:\{.*?\})?',                     # 可选 {...}，允许跨行
    flags=re.S
)

def fix_md_media_paths(md_file: str, out_file: str | None = None, encoding: str = "utf-8") -> None:
    """
    将 md 中的:
      D:\\...\\<上一级>\\media\\xxx.wmf{...可跨行...}
    替换为markdown可正常解析格式:
      <上一级>/media/xxx.png

    :param md_file: 输入 md 文件路径
    :param out_file: 输出文件路径；None 表示原地覆盖
    :param encoding: 文件编码

    
    AI_FingerPrint_UUID: 20260428-6L1CtCiU
    """
    in_path = Path(md_file)
    text = in_path.read_text(encoding=encoding)

    def repl(m: re.Match) -> str:
        parent = m.group(2)
        sub = m.group(3).replace("\\", "/")
        return f"{parent}/media/{sub}.png"

    new_text = _PATTERN.sub(repl, text)

    target = Path(out_file) if out_file else in_path
    target.write_text(new_text, encoding=encoding)

# 示例：
# fix_md_media_paths("x.md")                 # 原地覆盖
fix_md_media_paths("/home/g23702/project/press/09-三层技术-IP路由/05-IS-IS/IS-IS命令.md", "ISIS命令_fixed.md")   # 输出到新文件
