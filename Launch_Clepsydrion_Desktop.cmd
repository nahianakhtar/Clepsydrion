@echo off
setlocal
set "ROOT=%~dp0"
set "PYTHONPATH=%ROOT%src"
if exist "%USERPROFILE%\Desktop\RD_Live_Workbench\.venv312\Scripts\pythonw.exe" (
    start "" "%USERPROFILE%\Desktop\RD_Live_Workbench\.venv312\Scripts\pythonw.exe" "%ROOT%Clepsydrion_Desktop.pyw"
) else (
    start "" pythonw "%ROOT%Clepsydrion_Desktop.pyw"
)
endlocal
