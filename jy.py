# -*- coding: utf-8 -*-
"""剪映草稿命令行工具。成功时只输出 JSON;失败时输出 {"ok":false,"error":...},退出码 1。"""
import argparse, json, os, shutil, subprocess, sys, tempfile, uuid
from pathlib import Path
HERE = Path(__file__).resolve().parent; sys.path.insert(0, str(HERE))
import draft_tools as D, srt_tools as S
for _s in (sys.stdout, sys.stderr): _s.reconfigure(encoding="utf-8")
class Err(Exception): pass
def jy_dir(o):
    v = o.jy or os.environ.get("JY_DLL_DIR")
    if not v:
        b = Path(os.environ.get("LOCALAPPDATA", ""))/"JianyingPro"/"Apps"
        c = sorted(p.parent for p in b.glob("11.5.*/videoeditor.dll")); v = c[-1] if c else None
    if not v or not (Path(v)/"videoeditor.dll").is_file(): raise Err("找不到剪映 11.5 的 videoeditor.dll;用 --jy 或 JY_DLL_DIR 指定")
    return Path(v)
def codec(o, op, data):
    # 放在子进程里跑:DLL 会往 stdout 打日志,崩溃也不影响主程序
    with tempfile.TemporaryDirectory() as t:
        a, b = Path(t)/"in", Path(t)/"out"; a.write_bytes(data)
        try: r = subprocess.run([sys.executable, str(HERE/"jy_codec.py"), op, str(a), str(b), "--jy", str(jy_dir(o))], capture_output=True, timeout=180)
        except subprocess.TimeoutExpired: raise Err(f"{op} 超时")
        if r.returncode or not b.is_file(): raise Err(f"{op} 失败: " + r.stderr.decode("utf-8", "replace").strip()[-300:])
        return b.read_bytes()
def plain(o, raw): return raw if raw.lstrip()[:1] == b"{" else codec(o, "dec", raw)
def src_file(p):
    p = Path(p); p = p/"draft_content.json" if p.is_dir() else p
    if not p.is_file(): raise Err(f"找不到文件: {p}")
    return p
def load(o): return json.loads(plain(o, src_file(o.draft).read_bytes()))
def new_file(p, data):
    p = Path(p)
    try:
        with open(p, "xb") as f: f.write(data)
    except FileExistsError: raise Err(f"输出已存在,拒绝覆盖: {p}")
    return str(p.resolve())
def running():
    r = subprocess.run(["tasklist", "/FI", "IMAGENAME eq JianyingPro.exe", "/NH"], capture_output=True)
    return b"JianyingPro.exe" in r.stdout
def check(o):
    s = b'{"id":"11111111-2222-3333-4444-555555555555","version":360000,"new_version":"187.0.0","duration":0,"color_space":0,"config":{},"canvas_config":{"width":720,"height":1280},"tracks":[],"materials":{},"keyframes":{},"extra_info":{}}'
    if codec(o, "dec", codec(o, "enc", s)) != s: raise Err("往返结果不一致")
    return {"jy_dir": str(jy_dir(o)), "roundtrip": True, "jianying_running": running()}
def inspect(o): return D.summary(load(o))
def decrypt(o): return {"output": new_file(o.out, plain(o, src_file(o.draft).read_bytes()))}
def encrypt(o):
    b = Path(o.input).read_bytes(); json.loads(b); return {"output": new_file(o.out, codec(o, "enc", b))}
def export_srt(o):
    c = [[x["start"]//1000, x["end"]//1000, x["text"]] for x in D.cues(load(o))]
    return {"subtitles": len(c), "output": new_file(o.out, S.render(sorted(c)).encode("utf-8"))}
def fix_srt(o):
    c = S.parse(Path(o.srt).read_bytes()); n = S.fill(c, round(o.gap*1000), round(o.tail*1000))
    return {"subtitles": len(c), "extended": n, "output": new_file(o.out, S.render(c).encode("utf-8"))}
def fix_draft(o):
    src, dst = Path(o.draft).resolve(), Path(o.out).resolve()
    if not src.is_dir(): raise Err("原草稿必须是文件夹")
    if dst.exists(): raise Err(f"副本已存在,拒绝覆盖: {dst}")
    if src in dst.parents: raise Err("副本不能放在原草稿里面")
    if running() and not o.allow_running and not o.dry_run: raise Err("剪映正在运行,请先保存并完全退出")
    raw = src_file(src).read_bytes(); pb = plain(o, raw); d = json.loads(pb)
    if D.dump(d) != pb: raise Err("无法无损写回,停止")
    before = D.summary(d); done = D.fix(d)
    res = {"before": before, "after": D.summary(d), "extended": len(done), "dry_run": o.dry_run}
    if o.dry_run: return res
    new = D.dump(d) if raw == pb else codec(o, "enc", D.dump(d))
    mb = src_file(src/"draft_meta_info.json").read_bytes(); mp = plain(o, mb); m = json.loads(mp)
    m.update(draft_id=str(uuid.uuid4()).upper(), draft_name=dst.name, draft_fold_path=dst.as_posix())
    meta = D.dump(m) if mb == mp else codec(o, "enc", D.dump(m))
    shutil.copytree(src, dst); n = 0
    for f in dst.rglob("*"):
        if f.is_file() and f.name in ("draft_content.json", "template-2.tmp") and f.read_bytes() == raw: f.write_bytes(new); n += 1
    (dst/"draft_meta_info.json").write_bytes(meta)
    return dict(res, output=str(dst), files_written=n)
def main():
    p = argparse.ArgumentParser(description="剪映草稿工具"); sp = p.add_subparsers(dest="cmd", required=True)
    def add(name, fn, *args):
        q = sp.add_parser(name); q.set_defaults(fn=fn); q.add_argument("--jy", help="剪映 11.5 目录")
        for a in args: q.add_argument(a)
        return q
    add("check", check); add("inspect", inspect, "draft"); add("decrypt", decrypt, "draft", "out")
    add("encrypt", encrypt, "input", "out"); add("export-srt", export_srt, "draft", "out")
    q = add("fix-srt", fix_srt, "srt", "out"); q.add_argument("--gap", type=float, default=1.5); q.add_argument("--tail", type=float, default=.3)
    q = add("fix-draft", fix_draft, "draft", "out"); q.add_argument("--dry-run", action="store_true"); q.add_argument("--allow-running", action="store_true")
    o = p.parse_args()
    try: r = dict(ok=True, **o.fn(o)); rc = 0
    except (Err, OSError, ValueError, KeyError) as e: r = {"ok": False, "error": str(e) or repr(e)}; rc = 1
    print(json.dumps(r, ensure_ascii=False, indent=1)); sys.exit(rc)
if __name__ == "__main__": main()
