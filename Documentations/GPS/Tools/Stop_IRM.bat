@echo OFF
echo send $pglirm,quit to localhost port 18724 using UDP
udpclient.exe -w 1 -u localhost 18724 $pglirm,quit
echo send complete