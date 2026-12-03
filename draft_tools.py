# -*- coding: utf-8 -*-
"""草稿(明文 dict)的读取与字幕修复。时间单位:微秒。值为 0 的字段会被剪映省略。"""
import json
def dump(d): return json.dumps(d, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
def rng(x):
    r = x.get("target_timerange", {}); return r.get("start", 0), r.get("duration", 0)
def text_of(m):
    try: return json.loads(m.get("content", ""))["text"]
    except (ValueError, KeyError, TypeError): pass
    return m.get("recognize_text") or "".join((m.get("words") or {}).get("text", []))
def tracks(d):
    """识别字幕所在的轨道(flag=1)。普通标题文字不算。"""
    for t in d.get("tracks", []):
        if t.get("type") == "text" and t.get("flag") == 1: yield sorted(t.get("segments", []), key=rng)
def materials(d): return {m["id"]: m for m in d.get("materials", {}).get("texts", [])}
def cues(d):
    M = materials(d)
    return [{"start": rng(x)[0], "end": sum(rng(x)), "text": text_of(M.get(x["material_id"], {}))} for s in tracks(d) for x in s]
def summary(d):
    gaps = short = n = 0
    for s in tracks(d):
        n += len(s); short += sum(rng(x)[1] < 500000 for x in s)
        gaps += sum(rng(y)[0] > sum(rng(x)) for x, y in zip(s, s[1:]))
    return {"duration_s": round(d.get("duration", 0)/1e6, 2), "tracks": [{"type": t.get("type"), "segments": len(t.get("segments", []))} for t in d.get("tracks", [])],
            "subtitles": n, "subtitles_with_gap": gaps, "subtitles_under_0.5s": short}
def fix(d, max_gap=500000, min_cut=100000):
    """补上被剪切点截断的字幕。返回 [(片段id, 旧时长, 新时长)]。"""
    M = materials(d); done = []; fps = d.get("fps") or 30
    for s in tracks(d):
        for x, y in zip(s, s[1:]):
            a, n = rng(x); nx = rng(y)[0]
            if nx <= a+n: continue
            w = M.get(x["material_id"], {}).get("words") or {}
            e = (w.get("end_time") or [0])[-1]*1000; end = a+n
            if e-n > min_cut: end = max(end, min(nx, int(round((a+e)*fps/1e6)*1000000/fps)))
            if 0 < nx-end <= max_gap: end = nx
            if end > a+n: x["target_timerange"]["duration"] = end-a; done.append((x["id"], n, end-a))
    return done
