@echo OFF
echo send $pglirm,req_pos_single,7777 to localhost port 18724 using UDP
udpclient.exe -w 1 -u localhost 18724 $pglirm,req_pos_single,7777
echo send complete