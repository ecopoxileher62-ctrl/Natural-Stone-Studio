' Natural Stone Studio - Windows trial launcher (no console window).
Option Explicit
Dim shell, fso, here
Set shell = CreateObject("WScript.Shell")
Set fso = CreateObject("Scripting.FileSystemObject")
here = fso.GetParentFolderName(WScript.ScriptFullName)
shell.CurrentDirectory = here
If WScript.Arguments.Count = 1 Then
    If WScript.Arguments(0) = "--check" Then WScript.Quit 0
End If
shell.Run """" & here & "\python\pythonw.exe"" -m nss_app", 1, False
