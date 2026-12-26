$s=(New-Object -ComObject WScript.Shell).CreateShortcut("$([Environment]::GetFolderPath('Desktop'))\Ember.lnk")
$s.TargetPath='D:\Programs\localdive\venv\Scripts\pythonw.exe'; $s.Arguments='-X utf8 D:\Projects\jumplite-voice\engine\app.py'
$s.WorkingDirectory='D:\Projects\jumplite-voice'; $s.IconLocation='D:\Projects\jumplite-voice\client\public\assets\icon.ico'; $s.Save(); $s.FullName
