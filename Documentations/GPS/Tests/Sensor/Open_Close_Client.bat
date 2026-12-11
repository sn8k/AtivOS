@echo off
REM * Copyright 2012 Broadcom Corporation -- http://www.broadcom.com
REM * This program is the proprietary software of Broadcom Corporation and/or
REM * its licensors, and may only be used, duplicated, modified or distributed
REM * pursuant to the terms and conditions of a separate, written license
REM * agreement executed between you and Broadcom (an "Authorized License").
REM * Except as set forth in an Authorized License, Broadcom grants no license
REM * (express or implied), right to use, or waiver of any kind with respect to
REM * the Software, and Broadcom expressly reserves all rights in and to the
REM * Software and all intellectual property rights therein. IF YOU HAVE NO
REM * AUTHORIZED LICENSE, THEN YOU HAVE NO RIGHT TO USE THIS SOFTWARE IN ANY
REM * WAY, AND SHOULD IMMEDIATELY NOTIFY BROADCOM AND DISCONTINUE ALL USE OF
REM * THE SOFTWARE.

setlocal EnableDelayedExpansion

echo Validate repeatedly client can open/close
echo Ensure traceview is setup to capture into a log file
pause

set n=0

:AGAIN

set /a x=%random% %% 9
if %x%==0 set x=8
echo Repetition %n%, client count %x%, %date% %time%

for /l %%i in (1,1,%x%) do (
    REM echo.    Starting client %%i !time!
    start %~dp0..\..\Tools\SensorDiagnosticTool.exe
    set /a t=!random! %% 7
    ping 1.1.1.1 -n !t! -w 1000 > nul.txt
)

REM Wait for tools to execute for some number of seconds
ping 1.1.1.1 -n 26 -w 1000 > nul

REM Kill the tools
taskkill /f /im SensorDiagnosticTool.exe > nul
ping 1.1.1.1 -n 1 -w 1000 > nul
	
set /a n=%n% + 1

REM 24 hours for 30 seconds each iteration: 2 * 60 * 24 = 3072
if %n% LSS 3072 goto AGAIN

:FINISH
endlocal
pause
