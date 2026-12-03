# -*- coding: utf-8 -*-
"""SRT 读写与补空白。"""
import re
def ms(s):
    h, m, x, f = re.match(r"(\d+):(\d+):(\d+)[,.](\d{1,3})", s).groups()
    return (int(h)*60+int(m))*60000+int(x)*1000+int(f.ljust(3, "0"))
def tc(t): return f"{t//3600000:02}:{t//60000%60:02}:{t//1000%60:02},{t%1000:03}"
def parse(raw):
    encs = ("utf-16",) if raw[:2] in (b"\xff\xfe", b"\xfe\xff") else ("utf-8-sig", "gb18030")
    for enc in encs:
        try: s = raw.decode(enc); break
        except UnicodeDecodeError: pass
    else: raise ValueError("无法识别 SRT 编码")
    out = []
    for b in re.split(r"\n\s*\n", s.replace("\r\n", "\n").strip()):
        L = b.split("\n"); i = next((k for k, l in enumerate(L) if "-->" in l), None)
        if i is None: continue
        a, z = L[i].split("-->"); out.append([ms(a.strip()), ms(z.strip()), "\n".join(L[i+1:])])
    return sorted(out, key=lambda c: c[0])
def render(c): return "\n".join(f"{i}\n{tc(a)} --> {tc(b)}\n{t}\n" for i, (a, b, t) in enumerate(c, 1))
def fill(c, gap=1500, tail=300):
    n = 0
    for x, y in zip(c, c[1:]):
        g = y[0]-x[1]
        if g <= 0: continue
        x[1] = y[0] if g <= gap else x[1]+min(tail, g); n += 1
    return n
