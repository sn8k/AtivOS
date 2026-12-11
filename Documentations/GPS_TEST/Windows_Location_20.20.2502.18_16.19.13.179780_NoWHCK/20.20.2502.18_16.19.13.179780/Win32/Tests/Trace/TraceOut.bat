@echo off
REM * Copyright 2013 Broadcom Corporation -- http://www.broadcom.com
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

setlocal
set YYYY=%date:~10%
set MM=%date:~4,-8%
set DD=%date:~7,-5%
set MM=%MM: =0%
set DD=%DD: =0%
set NOW=%time::=-%
set NOW=%NOW: =0%

tracefmt.exe "%~dp0Location.etl" -p "%~dp0TMF" -o "%~dp0Location-%YYYY%-%MM%-%DD%_%NOW%.log" || goto USER_ERROR

goto FINISH

:USER_ERROR
echo.
@echo  
echo ======================== SUGGESTIONS ========================
echo Ensure tracefmt.exe from Windows Kits is copied to %SystemRoot%\
echo Otherwise, the trace session was not started
echo Run TraceFlush.bat or TraceEnd.bat to get latest traces
echo ======================== SUGGESTIONS ========================
pause
:FINISH
endlocal
