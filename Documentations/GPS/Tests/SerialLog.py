#! /usr/bin/python
"""
* Copyright 2001-2012 Broadcom Corporation -- http://www.broadcom.com
* This program is the proprietary software of Broadcom Corporation and/or
* its licensors, and may only be used, duplicated, modified or distributed
* pursuant to the terms and conditions of a separate, written license
* agreement executed between you and Broadcom (an "Authorized License").
* Except as set forth in an Authorized License, Broadcom grants no license
* (express or implied), right to use, or waiver of any kind with respect to
* the Software, and Broadcom expressly reserves all rights in and to the
* Software and all intellectual property rights therein. IF YOU HAVE NO
* AUTHORIZED LICENSE, THEN YOU HAVE NO RIGHT TO USE THIS SOFTWARE IN ANY
* WAY, AND SHOULD IMMEDIATELY NOTIFY BROADCOM AND DISCONTINUE ALL USE OF
* THE SOFTWARE.
"""

import sys

def refine(fname, token=' H<-A'):
    f = file(fname)
    data = []
    for l in f.readlines():
        index = l.find(token)
        if index > 0:
            data.append(l[index + len(token):].strip())
    # Write the raw data to a new file
    fname_raw = fname + '_raw.txt'
    f = file(fname_raw, 'w')
    f.write('\n'.join(data))
    f.close()
    print 'Created', fname_raw
    
    # Write the packetize data to a new file
    fname_packet = fname + '_packets.txt'
    f = file(fname_packet, 'w')
    lines = ' '.join(data)
    f.write(lines.replace('FC FE', 'FC\nFE'))
    f.close()
    print 'Created', fname_packet

if __name__ == '__main__':
    fname = sys.argv[1]
    token = sys.argv[2]
    refine(fname, token)