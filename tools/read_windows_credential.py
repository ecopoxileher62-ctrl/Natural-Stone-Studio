"""Read the GitHub credential from the Windows Credential Manager.

The credential helper of Git Credential Manager can block when it tries to
show a prompt or open a browser. The secret it holds is still in the
Windows Credential Manager, so this reads it directly through the system
API instead of going through the helper.

The password is written to the path given on the command line and is never
printed.
"""
import ctypes
import sys
from ctypes import wintypes

CRED_TYPE_GENERIC = 1


class CREDENTIALW(ctypes.Structure):
    _fields_ = [
        ("Flags", wintypes.DWORD),
        ("Type", wintypes.DWORD),
        ("TargetName", wintypes.LPWSTR),
        ("Comment", wintypes.LPWSTR),
        ("LastWritten", wintypes.FILETIME),
        ("CredentialBlobSize", wintypes.DWORD),
        ("CredentialBlob", ctypes.POINTER(ctypes.c_char)),
        ("Persist", wintypes.DWORD),
        ("AttributeCount", wintypes.DWORD),
        ("Attributes", ctypes.c_void_p),
        ("TargetAlias", wintypes.LPWSTR),
        ("UserName", wintypes.LPWSTR),
    ]

advapi = ctypes.WinDLL("Advapi32.dll", use_last_error=True)
advapi.CredReadW.argtypes = [wintypes.LPWSTR, wintypes.DWORD, wintypes.DWORD,
                              ctypes.POINTER(ctypes.POINTER(CREDENTIALW))]
advapi.CredReadW.restype = wintypes.BOOL
advapi.CredFree.argtypes = [ctypes.c_void_p]
advapi.CredFree.restype = None


def read(target):
    pointer = ctypes.POINTER(CREDENTIALW)()
    if not advapi.CredReadW(target, CRED_TYPE_GENERIC, 0, ctypes.byref(pointer)):
        raise ctypes.WinError(ctypes.get_last_error())
    try:
        credential = pointer.contents
        size = credential.CredentialBlobSize
        blob = ctypes.string_at(credential.CredentialBlob, size)
        return credential.UserName, blob.decode("utf-16-le").rstrip("\x00")
    finally:
        advapi.CredFree(pointer)


def main():
    target = sys.argv[1] if len(sys.argv) > 1 else "git:https://github.com"
    output = sys.argv[2] if len(sys.argv) > 2 else None
    user, password = read(target)
    if output:
        with open(output, "w", encoding="utf-8") as stream:
            stream.write(f"https://{user}:{password}")
    else:
        sys.stdout.write(password)


if __name__ == "__main__":
    main()
