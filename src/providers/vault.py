"""Current Windows account only. Never return credentials through the UI bridge."""
import ctypes as c
from ctypes import wintypes as w
import re

TARGET='ForgeLab/OpenCodeGo'
class Credential(c.Structure):
    _fields_=[('Flags',w.DWORD),('Type',w.DWORD),('TargetName',w.LPWSTR),
              ('Comment',w.LPWSTR),('LastWritten',w.FILETIME),('CredentialBlobSize',w.DWORD),
              ('CredentialBlob',c.c_void_p),('Persist',w.DWORD),('AttributeCount',w.DWORD),
              ('Attributes',c.c_void_p),('TargetAlias',w.LPWSTR),('UserName',w.LPWSTR)]

_PROVIDERS = {
    'go': (TARGET, 'OpenCode Go', r'oc_sk_[a-zA-Z0-9_-]{20,180}'),
    'deepseek': ('ForgeLab/DeepSeek', 'DeepSeek', r'sk-[a-zA-Z0-9_-]{20,180}'),
}

def read(provider='go'):
    target, _, pattern = _PROVIDERS[provider]
    if not hasattr(c,'WinDLL'):
        return ''
    dll=c.WinDLL('advapi32',use_last_error=True)
    p=c.POINTER(Credential)()
    if not dll.CredReadW(target,1,0,c.byref(p)):
        return ''
    try:
        value=c.string_at(p.contents.CredentialBlob,p.contents.CredentialBlobSize).decode('utf-16-le')
        return value if re.fullmatch(pattern,value) else ''
    finally:
        dll.CredFree(p)

def store(value, provider='go'):
    target, label, pattern = _PROVIDERS[provider]
    if not re.fullmatch(pattern,value):
        raise ValueError('invalid credential')
    dll=c.WinDLL('advapi32',use_last_error=True)
    blob=c.create_unicode_buffer(value)
    cred=Credential(Type=1,TargetName=target,UserName=label,Persist=2,
                    CredentialBlobSize=len(value)*2,CredentialBlob=c.addressof(blob))
    try:
        if not dll.CredWriteW(c.byref(cred),0):
            raise OSError(c.get_last_error())
    finally:
        c.memset(c.addressof(blob),0,c.sizeof(blob))
    if read(provider)!=value:
        raise ValueError('credential verification failed')
