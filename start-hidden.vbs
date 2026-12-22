' FreeLLM router: start node src/index.js hidden, log to data\server.log
Set fso = CreateObject("Scripting.FileSystemObject")
Set sh = CreateObject("WScript.Shell")
sh.CurrentDirectory = fso.GetParentFolderName(WScript.ScriptFullName)
sh.Run "cmd /c node src\index.js >> data\server.log 2>&1", 0, False
