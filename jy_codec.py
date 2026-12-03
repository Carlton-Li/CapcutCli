# -*- coding: utf-8 -*-
"""调用本机剪映 videoeditor.dll 加解密草稿(做法参考 jy-draftc, MIT)。
用法: py -3 jy_codec.py dec|enc 输入 输出 --jy 剪映版本目录   (不覆盖已有文件)"""
import ctypes as C, sys, os, argparse
from pathlib import Path
B="V?$allocator@D@2@@std@@"; R="QEAA?AV?$basic_string@DU?$char_traits@D@std@@"
DEC="?decrypt@EncryptUtils@lvve@@"+R+B+"AEBV34@0AEA_N@Z"
ENC="?encrypt@EncryptUtils@lvve@@"+R+B+"AEBV34@@Z"
ENA="?enable@EncryptUtils@lvve@@QEAAX_N@Z"
class Str(C.Structure): _fields_=[("buf",C.c_ubyte*16),("size",C.c_uint64),("cap",C.c_uint64)]
keep=[]
def mk(b):
    s=Str(); p=C.create_string_buffer(b+b"\0"*16); keep.append(p)
    s.size=len(b)
    if len(b)<16: C.memmove(s.buf,p,16); s.cap=15
    else:
        C.memmove(s.buf,C.byref(C.c_void_p(C.addressof(p))),8); s.cap=len(b)
    return s
def get(s):
    a=C.addressof(s) if s.cap<16 else C.c_void_p.from_buffer(s.buf).value
    return C.string_at(a,s.size) if s.size else b""
class Codec:
    def __init__(self,jy):
        jy=str(Path(jy).resolve()); self.ck=os.add_dll_directory(jy); os.chdir(jy)
        d=C.CDLL(jy+r"\videoeditor.dll"); v=C.c_void_p
        def f(n,r,*a):
            x=getattr(d,n); x.restype=r; x.argtypes=a; return x
        self.d=f(DEC,v,v,v,v,v,v); self.e=f(ENC,v,v,v,v); self.en=f(ENA,None,v,C.c_bool)
    def dec(self,b):
        o,i,p,ok=Str(),mk(b),mk(b"{}"),C.c_bool(False)
        self.d(None,C.byref(o),C.byref(i),C.byref(p),C.byref(ok)); r=get(o)
        if not ok.value or not r: raise SystemExit(f"解密失败 ok={ok.value} len={len(r)}")
        return r
    def enc(self,b):
        self.en(None,True); o,i=Str(),mk(b); self.e(None,C.byref(o),C.byref(i)); r=get(o)
        if not r or self.dec(r)!=b: raise SystemExit("加密回环校验失败")
        return r
if __name__=="__main__":
    a=argparse.ArgumentParser(); a.add_argument("op",choices=["dec","enc"]); a.add_argument("src"); a.add_argument("dst"); a.add_argument("--jy",required=True); o=a.parse_args()
    s,t=Path(o.src).resolve(),Path(o.dst).resolve()
    if t.exists(): raise SystemExit("输出已存在,拒绝覆盖")
    c=Codec(o.jy); r=getattr(c,o.op)(s.read_bytes()); t.write_bytes(r); print("OK",len(r),flush=True); os._exit(0)
