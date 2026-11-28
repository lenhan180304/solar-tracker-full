# -*- coding: utf-8 -*-
"""Sinh web/cloud/cloud.css cho bản CLOUD theo quy tắc unslop (polish): chỉ phủ lên CSS chung, không đổi dữ liệu/id/lệnh.
  - độ đậm 600/700/800 -> 500
  - chữ HOA + giãn chữ -> chữ thường, giãn 0
  - cỡ chữ lẻ (9.5/10/10.5/11/11.5/12.5/13.5/14.5) -> thang 12/13/14/15
Đọc <style> của web/index.html (CSS chung), cộng thêm phần viết tay web/cloud/cloud_base.css."""
import os, re
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
html = open(os.path.join(ROOT, 'web', 'index.html'), encoding='utf-8').read()
css = html[html.index('<style>') + 7: html.index('</style>')]
css = re.sub(r'/\*.*?\*/', '', css, flags=re.S)
SNAP = {9.5: 12, 10: 12, 10.5: 12, 11: 12, 11.5: 12, 12.5: 13, 13.5: 14, 14.5: 15}
out, seen = [], set()
for m in re.finditer(r'([^{}@]+)\{([^{}]*)\}', css):
    sel, body = m.group(1).strip(), m.group(2)
    props = []
    if re.search(r'font-weight:\s*(600|700|800)\b', body): props.append('font-weight:500')
    if re.search(r'text-transform:\s*uppercase', body): props.append('text-transform:none')
    if re.search(r'letter-spacing:\s*[-.0-9]*[1-9][0-9]*px', body): props.append('letter-spacing:0')
    fs = re.search(r'font-size:\s*([0-9.]+)px', body)
    if fs and float(fs.group(1)) in SNAP: props.append('font-size:%dpx' % SNAP[float(fs.group(1))])
    if not props: continue
    parts = [p.strip() for p in sel.split(',') if p.strip() and not re.match(r'^(:root|html|body|\*|from|to|\d)', p.strip())]
    if not parts: continue
    key = (tuple(parts), tuple(props))
    if key in seen: continue
    seen.add(key)
    out.append(','.join('.env-cloud ' + p for p in parts) + '{' + ';'.join(props) + '}')
base = open(os.path.join(ROOT, 'web', 'cloud', 'cloud_base.css'), encoding='utf-8').read()
gen = '\n/* ---- Tự sinh bởi tools/gen_cloud_css.py từ CSS chung (%d quy tắc) ---- */\n' % len(out) + '\n'.join(out) + '\n'
# thanh bên: không animate width (chỉ transform)
gen += '.env-cloud .side{transition:transform .2s ease}\n'
open(os.path.join(ROOT, 'web', 'cloud', 'cloud.css'), 'w', encoding='utf-8', newline='\n').write(gen + chr(10) + base)
print('cloud.css: %d quy tắc tự sinh' % len(out))
