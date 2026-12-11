@echo off
call "C:\Program Files\Microsoft Visual Studio\18\Community\VC\Auxiliary\Build\vcvars32.bat" >nul
if errorlevel 1 exit /b 1
cl /nologo /O2 /W3 /LD /MD "E:\SteamLibrary\steamapps\common\EnglishTranslation_MOD\newpal_work\hook_mod\winmm_proxy.c" /Fe:"E:\SteamLibrary\steamapps\common\EnglishTranslation_MOD\newpal_work\hook_mod\winmm.dll" /Fo:"E:\SteamLibrary\steamapps\common\EnglishTranslation_MOD\newpal_work\hook_mod\winmm_proxy.obj" /link /DEF:"E:\SteamLibrary\steamapps\common\EnglishTranslation_MOD\newpal_work\hook_mod\winmm_proxy.def" user32.lib kernel32.lib
