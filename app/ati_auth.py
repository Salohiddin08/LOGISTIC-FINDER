"""ATI access tokens stay in process memory or Windows current-user DPAPI."""
import os,ctypes
from ctypes import wintypes
from pathlib import Path

class TokenVault:
    def __init__(self,base):
        self.path=Path(base)/'ati_access_token.dpapi';self._token=''
        if os.name=='nt' and self.path.exists():
            try:self._token=_dpapi(self.path.read_bytes(),False).decode('utf-8')
            except (OSError,ValueError):self._token=''
    def get(self):return self._token
    def set(self,token,remember=True):
        token=str(token).strip()
        if not token or len(token)>4096 or any(c.isspace() or ord(c)<33 for c in token):
            raise ValueError('ATI access_token ni bo‘shliqsiz kiriting.')
        # Store only on Windows and only with explicit opt-in. No plaintext file.
        if remember and os.name=='nt':
            encrypted=_dpapi(token.encode(),True)
            tmp=self.path.with_suffix('.tmp');tmp.write_bytes(encrypted);os.replace(tmp,self.path)
        else:self.path.unlink(missing_ok=True)
        self._token=token
    def clear(self):
        self.path.unlink(missing_ok=True);self._token=''

def _dpapi(data,encrypt):
    if os.name!='nt':raise OSError('DPAPI requires Windows')
    class Blob(ctypes.Structure):
        _fields_=[('cbData',wintypes.DWORD),('pbData',ctypes.POINTER(ctypes.c_ubyte))]
    buf=(ctypes.c_ubyte*len(data)).from_buffer_copy(data)
    inp=Blob(len(data),buf);out=Blob()
    crypt=ctypes.WinDLL('crypt32',use_last_error=True);kernel=ctypes.WinDLL('kernel32',use_last_error=True)
    P=ctypes.POINTER(Blob)
    crypt.CryptProtectData.argtypes=[P,wintypes.LPCWSTR,P,ctypes.c_void_p,ctypes.c_void_p,wintypes.DWORD,P]
    crypt.CryptProtectData.restype=wintypes.BOOL
    crypt.CryptUnprotectData.argtypes=[P,ctypes.c_void_p,P,ctypes.c_void_p,ctypes.c_void_p,wintypes.DWORD,P]
    crypt.CryptUnprotectData.restype=wintypes.BOOL
    kernel.LocalFree.argtypes=[ctypes.c_void_p];kernel.LocalFree.restype=ctypes.c_void_p
    fn=crypt.CryptProtectData if encrypt else crypt.CryptUnprotectData
    if not fn(ctypes.byref(inp),None,None,None,None,1,ctypes.byref(out)):
        raise OSError(ctypes.get_last_error(),'Windows DPAPI failed')
    try:return ctypes.string_at(out.pbData,out.cbData)
    finally:kernel.LocalFree(ctypes.cast(out.pbData,ctypes.c_void_p))
