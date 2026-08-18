#!/usr/bin/env python3
"""
HTML to Markdown Converter for GL Object Properties
Converts official H3C HTML documentation to Markdown format

AI_FingerPrint_UUID: 20260514-dD6J5QbF
"""

from bs4 import BeautifulSoup
import sys
import os

def html_table_to_markdown(table):
    """Convert HTML table to Markdown table"""
    result = []
    rows = table.find_all('tr')

    if not rows:
        return ""

    # Header
    header_row = rows[0]
    headers = [th.get_text(strip=True) for th in header_row.find_all(['th', 'td'])]
    result.append("| " + " | ".join(headers) + " |")
    result.append("| " + " | ".join(["---"] * len(headers)) + " |")

    # Data rows
    for row in rows[1:]:
        cells = row.find_all(['td', 'th'])
        cell_texts = []
        for cell in cells:
            text = cell.get_text(strip=True)
            # Handle code snippets in cells
            code = cell.find('code')
            if code:
                text = f"`{code.get_text(strip=True)}`"
            cell_texts.append(text)
        result.append("| " + " | ".join(cell_texts) + " |")

    return "\n".join(result)

def convert_html_to_markdown(html_file_path, output_file_path):
    """Main conversion function"""
    with open(html_file_path, 'r', encoding='utf-8') as f:
        html_content = f.read()

    soup = BeautifulSoup(html_content, 'html.parser')
    markdown_lines = []

    # Title
    title = soup.find('title')
    if title:
        markdown_lines.append(f"# {title.get_text(strip=True)}\n")

    # Process sections
    current_section = None
    for element in soup.find_all(['h1', 'h2', 'h3', 'table', 'p', 'pre', 'ul', 'ol', 'code']):

        if element.name == 'h1':
            markdown_lines.append(f"# {element.get_text(strip=True)}\n")

        elif element.name == 'h2':
            markdown_lines.append(f"\n## {element.get_text(strip=True)}\n")

        elif element.name == 'h3':
            markdown_lines.append(f"\n### {element.get_text(strip=True)}\n")

        elif element.name == 'table':
            markdown_lines.append(html_table_to_markdown(element))
            markdown_lines.append("")

        elif element.name == 'p':
            text = element.get_text(strip=True)
            if text:
                markdown_lines.append(f"{text}")

        elif element.name == 'pre':
            code = element.get_text(strip=True)
            markdown_lines.append(f"```")
            markdown_lines.append(code)
            markdown_lines.append(f"```")

        elif element.name in ['ul', 'ol']:
            items = element.find_all('li', recursive=False)
            marker = "-" if element.name == 'ul' else "1."
            for i, li in enumerate(items):
                num = str(i+1) if element.name == 'ol' else marker
                text = li.get_text(strip=True)
                markdown_lines.append(f"{num} {text}")
            markdown_lines.append("")

        elif element.name == 'code' and element.parent.name != 'pre':
            markdown_lines.append(f"`{element.get_text(strip=True)}`")

    # Write output
    with open(output_file_path, 'w', encoding='utf-8') as f:
        f.write("\n".join(markdown_lines))

    print(f"✅ 转换完成: {html_file_path} -> {output_file_path}")
    print(f"📊 输出行数: {len(markdown_lines)}")

if __name__ == "__main__":
    if len(sys.argv) < 3:
        print("用法: python html_to_markdown_converter.py <input.html> <output.md>")
        sys.exit(1)

    html_file = sys.argv[1]
    md_file = sys.argv[2]

    if not os.path.exists(html_file):
        print(f"❌ 错误: HTML文件不存在: {html_file}")
        sys.exit(1)

    convert_html_to_markdown(html_file, md_file)