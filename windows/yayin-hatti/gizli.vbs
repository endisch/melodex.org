' Zamanlanmis gorev icin: yayin hattini pencere acmadan calistirir.
Set shell = CreateObject("WScript.Shell")
Set fso = CreateObject("Scripting.FileSystemObject")
here = fso.GetParentFolderName(WScript.ScriptFullName)
shell.Run "powershell.exe -NoProfile -ExecutionPolicy Bypass -File """ & here & "\baslat.ps1"" -Otomatik", 0, True
