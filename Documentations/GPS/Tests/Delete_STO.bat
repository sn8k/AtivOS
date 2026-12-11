@echo OFF
SETLOCAL


set Key=HKCU\Software\Broadcom\Location\STO
echo REGKEY.%Key%
call :GetRegValues %Key% tree
echo %y%
IF "%y%"=="0" GOTO skip_hkcu ELSE delete_hkcu

:delete_hkcu
echo delete "%Key%"
reg DELETE "%Key%"
goto hku

:skip_hkcu
echo no STO "%Key%"
goto hku

:hku
set Key=HKU\S-1-5-19\Software\Broadcom\Location\STO
echo REGKEY.%Key%
call :GetRegValues %Key% tree
echo %y%
IF "%y%"=="0" GOTO skip_hku ELSE delete_hku


:delete_hku
echo delete "%Key%"
reg DELETE "%Key%"

GOTO:EOF

:skip_hku
echo no STO "%Key%"
GOTO:EOF

:GetRegValues Key Data Type -- returns all registry values of a given registry key
::                       -- Key   [in]  - registry key
::                       -- Stc   [out] - struct of registry values
:$created 20091123 :$changed 20091123 :$categories Registry, Array
:$source http://www.dostips.com
set /a y=0
if "%~1" NEQ "" echo reg query "%~1"
if "%~2" NEQ "" for /f "delims==" %%A in ('"set %~2. 2>NUL"') do set "%%A="
for /f "tokens=1,2,* skip=4 delims= " %%A in ('reg QUERY "%~1" /z') do (
    rem echo reg query "%~1"
    for /f "tokens=*" %%X in ("%%A") do ( rem this removes the leading tab
        set "%~2.%%X=%%C"
        rem echo %~2.%%X
        rem echo %%C
        set /a y+=1
    )
)
EXIT /b