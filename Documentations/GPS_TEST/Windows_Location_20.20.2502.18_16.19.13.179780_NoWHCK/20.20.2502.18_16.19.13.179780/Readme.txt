1. Introduction

This file describes the Broadcom GNSS Geolocation Sensor for Windows 7, 8 or 
newer running on x86 or ARM (Windows 8 or newer only) CPU. If the driver is 
signed with Microsoft certification, it can be deployed for production.

It is highly recommended to carefully study this file for operating and testing.

See *ReleaseNotes.txt for change details.

See UserManual\index.html for descriptions of GNSS engine.

2. Overview

The high level block diagram can be found at Docs\Windows_Location_Sensor.pdf.

2.1 Supported Features
2.1.1 All Broadcom GNSS ASICs since BCM4752
2.1.1.1 BCM4752, BCM47521
2.1.2 Broadcom ASIC connected to ACPI/UART or USB-UART
2.1.2.1 Broadcom ASIC connected to ACPI/UART
    BcmGnss.dll <=> BcmGnssBus.sys <=> SerCx*.sys <=> *Uart*.sys <=> ACPI/UART <=> BCM475x
2.1.2.2 Broadcom ASIC connected to CP210x USB-UART (for x86-based OS only)
    BcmGnss.dll <=> CP210x VCP <=> CP210x <=> BCM475x
2.1.2.2.1 All evaluation kits: Orca, Triggerfish
2.1.2.2.2 Mini-PCIe cards
2.1.3 Radio Manager
2.1.4 LTO and reference time automatically downloaded
2.1.4.1 Note that the LTO decryption key here is only valid temporarily for 
    evaluation. Broadcom reserves the rights to disable the temporary decryption
    key without prior notice. If your real project has signed an agreement to 
    receive permanent LTO service, a dedicated decryption key will be built for
    your project.
2.1.5 Crash recovery
2.1.6 Power Management
2.1.7 SUPL SI - only on platforms with cellular modem and proper implementation
    of AT commands:
    - AT+COPS
    - AT+CREG
    - AT+CIMI
    - AT+CNUM
    - For LTE SI, we will use the non-standard message "AT%IECELLID=1"
    
2.2 Unsupported Features
2.2.1 CBEE
2.2.2 Third-party sensors (HULA)
2.2.3 Control Plane
2.2.4 I2C host interface

2.3 Primary Software Components
2.3.1 BcmGnssLocationSensor.dll - Location sensor driver
2.3.2 GNSS software engines
2.3.2.1 BcmGnss.dll
2.3.3 BcmGnssBus.sys - ACPI/UART&GPIO Driver wrapper exposes ACPI/UART driver 
    as BCMGNSS1 (formerly COM22) for BcmGnss.dll GNSS software engine
2.3.4 BcmGnssGpio*.dll - GPIO plug-in
    
2.4 Secondary Software Components
2.4.1 BcmGnssAtRil.dll - AT command Radio Interface Layer (RIL) for SUPL
    
2.5 Test, configuration and utility files
2.5.1 %OS%\Tests, see section 4.3 below.

2.6 Third Party Software Components
2.6.1 devcon.exe - Microsoft, see devcon_license.rtf

3. Installation and Uninstallation

3.1 Disable Driver Signature Enforcement (this step may be optional on some
    Windows 8 versions)
3.1.1 Run cmd as administrator. 
3.1.1.1 Windows Key + r
3.1.1.2 cmd
3.1.1.3 Right-click cmd on taskbar, choose "Command Prompt\Run as administrator"
3.1.2 bcdedit /set testsigning 1
3.1.3 bcdedit /copy {current} /d "MyBoot"
3.1.4 Add registry value HKEY_LOCAL_MACHINE\System\CurrentControlSet\Control\CI
    UMCIAuditMode REG_DWORD 1
3.1.5 Reboot computer
3.1.6 Click "Change defaults or choose other options"
3.1.7 Click "Choose other options"
3.1.8 Click "Troubleshoot"
3.1.9 Click "Advanced options"
3.1.10 Click "Windows Startup Settings"
3.1.10.1 It may appear as "Change Windows Startup Settings" on some versions
3.1.11 Click "restart"
3.1.12 Choose "Disable Driver Signature Enforcement"

3.2 Boot machine with "Disable Driver Signature Enforcement" as needed. 
3.2.1 Copy the release package to the C:\ drive, say C:\Broadcom_Win8_Location 
so that your have C:\Broadcom_Win8_Location\Readme.txt. Locate the file 
install.bat for your target platform %OS% install_*<ASIC_ID>.bat and run as
administrator. CAREFULLY follow instructions along each step. Don't 
"Press any key" until you've really validated the condition described by the 
installation script.
3.2.1.1 Installing by inf file (recommended/preferred method for Win8 or newer)
3.2.1.1.0 IMPORTANT!!! If a previous version is installed, ensure to manually 
    uninstall it as described in section 3.3
3.2.1.1.1 Right-click on %OS%\BcmGnssBus.inf to choose "Install" and wait for 
    operation to complete.
3.2.1.1.2 Right-click on %OS%\BcmGnssLocationSensor.inf to choose "Install" and 
    wait for operation to complete.
    
3.2.2 For Windows 7 only
3.2.2.1 Install UMDF co-installer for Windows 7 from KB2685813. Direct link is 
http://www.microsoft.com/downloads/details.aspx?FamilyID=f72a5751-88fd-4564-a6bd-df0398976bcc
3.2.2.2 Reboot the computer
3.2.3 To install by scripts run as admin %OS%\install_*<ASIC_ID>.bat. Examples:
3.2.3.1 Windows 8 or newer only
    install.bat             => BCM4752 on ACPI UART/GPIO
    install_4752.bat        => BCM4752 on ACPI UART/GPIO
    install_4752C2.bat      => BCM4750 on ACPI CP210x UART/GPIO
3.2.3.2 Windows 7 or newer
    install_cp210x.bat      => BCM4752 on CP210x UART Bridge
    install_cp210x_4752.bat => BCM4752 on CP210x UART Bridge

3.3 To uninstall, open Device Manager
3.3.1 Right-click on "Sensors\Broadcom GNSS Geolocation Sensor" and choose 
    "Disable", then click "Yes"
3.3.2 Right-click on "Sensors\Broadcom GNSS Geolocation Sensor" and choose 
    "Uninstall"
3.3.3 Check "Delete the driver software for this device" and click "OK"
3.3.4 Right-click on "System devices\Broadcom GNSS Bus Driver" and choose
    "Disable", then click "Yes"
3.3.5 Right-click on "System devices\Broadcom GNSS Bus Driver" and choose
    "Uninstall"
3.3.6 Check "Delete the driver software for this device" and click "OK"
3.3.7 Ensure to navigate away from "PC settings\Wireless", by clicking on other
    entry such as "PC settings\General"
3.3.8 Run uninstall.bat as administrator

3.4 Installing through Device Manager for ACPI Device
3.4.0 IMPORTANT!!! If a previous version is installed, ensure to manually 
uninstall it as described in section 3.3
3.4.1 Installing the Bus Driver
3.4.1.1 Locate "Other devices\Unknown device" with one of the Hardware ID 
ACPI\BCM4752 <- Recommended ID for ASL BIOS code
3.4.1.2 Click "Update Driver"
3.4.1.3 Click "Browse my computer for driver software"
3.4.1.4 Click "Browse" and point to path of %OS%\BcmGnssBus.inf
3.4.1.5 Click "Next" to complete the installation
3.4.2 Installing the Location Driver
3.4.2.1 Right-click "Other devices\Broadcom GNSS Location Provider_22" and 
    choose "Update Driver Software"
3.4.2.2 Click "Browse my computer for driver software"
3.4.2.3 Click "Browse" and point to path of %OS%\BcmGnssLocationSensor.inf 
3.4.2.4 Click "Next" to complete the installation
3.4.2.5 Restart "Broadcom GNSS Geolocation Sensor"

4. Theory of Operation

4.1 Normal Mode
When one or more location client is connected to the sensor, a start command is 
sent from BcmGnssLocationSensor.dll to the BcmGnss.dll. Once the position is 
computed, BcmGnss.dll sends the position data to BcmGnssLocationSensor.dll.
When client count drops to zero, BcmGnssLocationSensor.dll sends a stop command 
BcmGnss.dll to turn off the GNSS engine and puts the ASIC to standby.

4.1.1 Enable Location Sensor
4.1.1.1 Press the "Windows" key on the keyboard
4.1.1.2 Click "PC settings"
4.1.1.3 Click "Privacy"
4.1.1.4 Ensure "Allow apps to use my location" is "On"

To validate the Broadcom location sensor as the only positioning source, ensure 
that all other location sensors such as the one installed by Microsoft 
[Device Manager\Sensors\Windows Location Provider] are disabled. 
This mode can be validated by running SensorDiagnosticTool.exe (SDT) from
http://msdn.microsoft.com/en-us/library/windows/hardware/ff547083(v=vs.85).aspx#tech_sensors.

4.2 Test Mode
To perform bring-up test, unit test or systematic test, one can disable 
BcmGnssLocationSensor.dll and run BcmGnss.dll in batch mode by rundll32. Results
can be analyzed by log files, currently configured in BcmGnssConfig.xml to 
%ProgramData%\Broadcom\Location. It is recommended to remove 
%ProgramData%\Broadcom\Location\SyslogArchive before starting any tests. 

Note that %ProgramData% may be a hidden directory that requires updating 
settings in folder options of Windows explorer.

4.2.1 Host Interface Validation

4.2.1.1 For initial hardware bring-up, run Bringup.bat and follow directions.
    Repeat this test at least three times to ensure GPIO and UART drivers are 
    functioning as expected. See description in Docs\bringup.txt.

4.2.1.2 Prepare three separate DUT machines

4.2.1.2.1 Ensure DUT_1 is receiving GNSS satellite signals.
4.2.1.2.1.1 Run as admin %OS%\Tests\Serial_Stress_Need_Satellites.bat. 
4.2.1.2.1.2 Run as admin %OS%\Tests\Serial_Validate_Endless.bat while the stress 
    test is in progress. Validate no error messages on the console output.
4.2.1.2.1.2.1 The initial portion should take approximately 15 minutes, where
    the log file *CollectAlmanac*.txt will be moved.
4.2.1.2.1.2.2 The middle portion should move the log file in approximately
    every 2~3 seconds. This portion will take approximately 36 hours. If the 
    console stops refreshing or beeps, errors are detected.
4.2.1.2.1.2.3 The final portion will take approximately 15 minutes.
4.2.1.2.1.3 Validate no errors from step 4.2.1.2.1.2, then close the console.
4.2.1.2.1.4 Run as admin %OS%\Tests\Serial_Validate_Offline.bat and validate no
    errors reported.

4.2.1.2.2 Ensure DUT_2 is not receiving GNSS satellite signals by disconnecting
    the GNSS antenna.
4.2.1.2.2.1 Run as admin %OS%\Tests\Serial_Stress_No_Satellites.bat. 
4.2.1.2.2.2 Run as admin %OS%\Tests\Serial_Validate_Endless.bat while the stress 
    test is in progress. Validate no error messages on the console output.
4.2.1.2.2.2.1 The initial portion should take approximately 15 minutes, where
the log file *Continuous*.txt will be moved.
4.2.1.2.2.2.2 The middle portion should move the log file in approximately
every 2 seconds. This portion will take approximately 24 hours. If the 
console stops refreshing or beeps, errors are detected.
4.2.1.2.2.2.3 The final portion will take approximately 15 minutes.
4.2.1.2.2.3 Validate no errors from step 4.2.1.2.2.2, then close the console.
4.2.1.2.2.4 Run as admin %OS%\Tests\Serial_Validate_Offline.bat and validate no
    errors reported.

4.2.1.2.3 Ensure DUT_3 is receiving GNSS satellite signals
4.2.1.2.3.1 Import 
4.2.1.2.3.1.1 %OS%\Tests\LogOn.reg
4.2.1.2.3.1.2 %OS%\Tests\LogRawByteStreamOn.reg
4.2.1.2.3.1.3 %OS%\Tests\LOG_Basic.reg
4.2.1.2.3.2 Disable [Device Manager\Sensors\Broadcom GNSS*]
4.2.1.2.3.3 Enable [Device Manager\Sensors\Broadcom GNSS*]
4.2.1.2.3.4 Run SDT and validate state becomes "Ready"
4.2.1.2.3.5 Run as admin %OS%\Tests\Serial_Validate_Endless.bat while SDT is
    running. Validate no error messages on the console output.
4.2.1.2.3.6 Wait for 24 hours.
4.2.1.2.3.7 Stop SDT.
4.2.1.2.3.8 Disable [Device Manager\Sensors\Broadcom GNSS*]
4.2.1.2.3.9 Validate no errors from step 4.2.1.2.3.5, then close the console.
4.2.1.2.3.10 Run as admin %OS%\Tests\Serial_Validate_Offline.bat and validate no
    errors reported.
4.2.1.2.3.11 Import %OS%\Tests\LogOff.reg
4.2.1.2.3.12 Enable [Device Manager\Sensors\Broadcom GNSS*] to resume normal
    operations.

4.2.1.3 Manually validate the log files from section 4.2.1.2 indeed contain no 
    errors in the end of each log file:
    Tx 0 Seq errors, 0 CRC errors
    Rx 0 Seq errors, 0 CRC errors, 0 Malformed Pckts
4.2.1.3.1 Sample as follows:
    2012/06/21 10:44:53.811 $881802E Gll Ran for 54767.1 Secs
    2012/06/21 10:44:53.811 $881802E Serial Tx:  1890092 packets Tx'd, 0 Seq errors, 0 CRC errors, Avg Rate=489.2 bytes/sec
    2012/06/21 10:44:53.811 $881802E Serial Rx:  2104226 packets Rx'd, 0 Seq errors, 0 CRC errors, 0 Malformed Pckts, Avg Rate=1470.7 bytes/sec
    
4.2.1.4 To validate log files previously collected, run as admin
    %OS%\Tests\Serial_Validate_Offline.bat to validate the test results. 
    Multiple runs may be required due to the large number of log files.
4.2.1.4.1 Sample result showing no errors:
    Displaying errors, if any
    =============================Error Lines Begin=============================
    ==============================Error Lines End==============================
    Ensure no error lines above
    Press any key to continue . . .
4.2.1.4.2 Sample result showing errors:
    Displaying errors, if any
    =============================Error Lines Begin=============================
    SyslogArchive\2012-06-27\gl-2012-06-27-155606-001.txt:2012/06/27 15:56:46.299 $039667C Serial Rx:  2049 packets Rx'd, 45 Seq errors, 13 CRC errors, 8 Malformed Pckts, Avg Rate=1223.8 bytes/sec
    SyslogArchive\2012-06-27\gl-2012-06-27-161747-002.txt:2012/06/27 16:19:48.134 $120658C Serial Rx:  7274 packets Rx'd, 147 Seq errors, 33 CRC errors, 14 Malformed Pckts, Avg Rate=1596.3 bytes/sec
    SyslogArchive\2012-06-27\gl-2012-06-27-161747-003.txt:2012/06/27 16:29:10.250 $682773C Serial Rx:  32617 packets Rx'd, 548 Seq errors, 161 CRC errors, 77 Malformed Pckts, Avg Rate=1481.3 bytes/sec
    SyslogArchive\2012-06-27\gl-Bringup-2012-06-27-161250-001.txt:2012/06/27 16:13:20.078 $029809C Serial Rx:  1782 packets Rx'd, 51 Seq errors, 12 CRC errors, 11 Malformed Pckts, Avg Rate=1572.5 bytes/sec
    ==============================Error Lines End==============================
    Ensure no error lines above
    Press any key to continue . . .
    
4.2.2 Satellite Cache Data
It is extremely important to delete the satellite cache file 
%ProgramData%\Broadcom\Location\gldata.sto (or in registry in newer releases by
Tests/Delete_STO.bat) whenever the RF exposure is switched from live satellites 
to simulator, and vice versa. 

4.2.3 RF Reception Analysis (Single Channel Simulator Required)

4.2.3.1 Simulator Calibration
4.2.3.1.1 Connect the RF output of simulator to the "INT LNA" port of Broadcom 
GNSS evaluation kit that matches the ASIC on your platform. If you don't have 
one, borrow it from Broadcom support engineer.
    BCM4752     => Orca
    BCM47511    => Beluga
    BCM4751     => Thames
    BCM4750     => BASS
4.2.3.1.2 Connect the evaluation kit to a conventional Windows PC with a USB 
cable, and run install_cp210x_<ASIC_ID>.bat as admin and follow instructions.
4.2.3.1.3 On simulator, set PRN1 signal level to -130dBm.
4.2.3.1.4 On the Windows PC, run Tests\Factory_GNSS_Track_Test.bat as 
administrator and wait for it to complete in about 2 minutes. 
4.2.3.1.5 Run rflog.py against the log file to observe the received "Average 
Signal Strength" (ASS). Adjust the simulator output and run again until the 
"ASS" is -130dBm.
4.2.3.1.6 Save this simulator settings for step 4.2.3.2.

4.2.3.2 Validating RF Reception of Device Under Test (DUT)
4.2.3.2.1 Connect the simulator output directly to the DUT.
4.2.3.2.2 Run the simulator per settings in step 4.2.3.1.6
4.2.3.2.3 On the DUT, run Tests\Factory_GNSS_Track_Test.bat as administrator 
and wait for it to complete in about 2 minutes.
4.2.3.2.4 Run rflog.py against the log file to observe the received "ASS". If 
the "ASS" is -131dBm or less, work with the RF/Hardware engineers internally 
and/or Broadcom to make it as close to -130dBm as possible.

4.2.3.3 Typical Signal Gains and Losses
4.2.3.3.1 In general, an LNA accounts for about 1dB (gain).
4.2.3.3.2 In general, a front end saw filter accounts for about -1.2dB (loss).

4.2.3.4 Validating Antenna RF Reception
4.2.3.4.1 Ensure the DUT can run for at least 30 minutes outside the building.
4.2.3.4.2 Ensure the DUT is connected with GNSS antenna and delete the satellite
cache data per section 4.2.2.
4.2.3.4.3 Bring the DUT to a true open-sky area without above or surrounding
obstructions. True open-sky area can be the roof of a tall building, an open 
space parking lot, or a community park (without above or surrounding trees).
4.2.3.4.4 Run Tests\CollectAlmanac.bat as administrator and wait for it to 
complete in about 15 minutes.
4.2.3.4.5 Use ssplot.exe (part of Broadcom.NmeaAnalyzer) to observe the average 
of four strongest satellites received. Compare this with the results in 
section 4.2.3.2.4, and work with RF/Hardware engineers internally and/or 
Broadcom to reduce the losses. Most of the losses can be caused by interference
noise within the DUT. Placing the antenna as close to the GNSS ASIC as possible
is highly recommended. Shielding can also be added to the cable or RF path to 
minimize noise. 

4.2.3.5 Recommendations of Antenna Placement
4.2.3.5.1 As close to the GNSS ASIC as possible to minimize noise.
4.2.3.5.2 On the edge that is unlikely blocked by the user's hands.
4.2.3.5.3 On the edge that is likely to have most exposure to the sky.

4.2.4 For systematic tests, delete the satellite cache data per section 4.2.2.
Expose the DUT to satellite signals and run as administrator in the following 
order. This order is IMPORTANT!!! Do not interrupt the tests, and wait for them
to complete naturally. If interruption is absolutely necessary, kill the process
"rundll32" started by CollectAlmanac.bat.
4.2.4.1 Tests\CollectAlmanac.bat    - Real satellites or GNSS simulator required
4.2.4.1 Tests\Hot_Starts.bat        - Real satellites or GNSS simulator required
4.2.4.2 Tests\Warm_Starts.bat       - Real satellites or GNSS simulator required
4.2.4.3 Tests\Cold_Starts.bat       - Real satellites or GNSS simulator required

4.2.5 For factory test in production line, run Factory_High_SNR.bat and monitor 
the signal strength from NMEA lines through UDP port 18723. For further details,
see UserManual\index.html. Platform maker is responsible for setting the 
pass/fail criteria with trade-off in quality against yield. As a rule of thumb, 
1dB loss is typically acceptable. However, all signal losses should be analyzed 
and recovered as much as possible before production. See section 4.2.3.

4.2.6 Optional, use these scripts as template to create other test suites for
jobs in BcmGnssConfig.xml. See UserManual\index.html for more details.

4.3 Script File Descriptions - All files are required to run as admin
4.3.1 Batch files under %OS%\Tests. These are for testing the GNSS engine while
the location driver is disabled. See UserManual\index.html for systematic test 
descriptions.
    Check_Position_Report.bat       - Inspect logs if position is computed
    Check_Signal_Reception.bat      - Inspect logs for signal reception
    Cold_Starts.bat                 - Cold starts systematic performance
    CollectAlmanac.bat              - Prerequisite for systematic tests! ~15 min
    CollectEphemeris.bat            - Quick position test, ~2 minutes
    Delete_STO.bat                  - Delete cache data NVRAM, see 4.2.2
    Factory_GLONASS_CW_Test.bat     - As the name states
    Factory_GNSS_Track_Test.bat     - As the name states
    Factory_GPS_CW_Test.bat         - As the name states
    Factory_GPS_Track_Test.bat      - As the name states
    Factory_High_SNR.bat            - As the name states
    Factory_High_SNR_Long.bat       - As the name states
    Factory_Low_SNR.bat             - As the name states
    Far_Starts.bat                  - Far starts systematic performance
    Hot_Starts.bat                  - Hot starts systematic performance
    Log_Path.bat                    - Shows the log path
    Lost_Starts.bat                 - Lost starts systematic performance
    OS_Type.bat                     - Shows the OS type (x86, x64 or ARM)
    Serial_Stress_Need_Satellites.bat   - See 4.2.1.2.1
    Serial_Stress_No_Satellites.bat     - See 4.2.1.2.2
    Serial_Validate.bat <optional_path> - See 4.2.1
    Serial_Validate_Endless.bat <path>  - See 4.2.1.2.1.2
    Serial_Validate_Offline.bat <path>  - See 4.2.1.4
    Simulator_Cold_Starts.bat       - Cold starts systematic on simulator
    Warm_Starts.bat                 - Warm starts systematic performance
    
4.3.1.1 Batch files under %OS%\Tests\Sensor. These are repeated sensor driver 
stress tests. The file names describe what they do. Close console to terminate.
Note that SensorDiagnosticTool.exe must be copied to ..\Tools\ where devcon.exe
is located.
    Enable_Driver_Open_Close_Client_Disable_Driver.bat
    No_Client_Disable_Enable_Driver.bat
    Open_Client_Enable_Disable_Driver.bat
    Open_Close_Client.bat
    
4.3.1.2 Batch files under %OS%\Tests\Trace, provided for debugging.
tracelog.exe, tracefmt.exe and tracepdb.exe must be present at C:\Windows\.  
The trace binaries are distributed with the Windows WDK.  After installing 
the WDK they can be found under %ProgramFiles%\WindowsKits\8.X\bin\[Platform]
    TraceBegin.bat  - Restart location driver and begin trace session by calling
                    TracePdb.bat. Do this before issue is reproduced.
    TraceEnd.bat    - End trace session and calls TraceOut.bat. Do this after
                    issue is reproduced.
    TraceFlush.bat  - Flush trace session and calls TraceOut.bat. Do this while
                    issue is in progress. This step is optional.
    TraceOut.bat    - Capture trace entries into file Location-YYYY-MM-DD_hh-mm-ss.msec.log
                    This is called by TraceEnd.bat or TraceFlush.bat.
    TracePdb.bat    - Configure trace session on modules listed in TraceGuid.txt

4.3.1.3 Batch files under %OS%\Tests\Utilities, provided for convenience.
    AppverifOff.bat                 - Disable application verifier
    AppverifOn.bat                  - Enable application verifier with Basic
    KernelDebugNet.bat              - Configure for WinDbg over Network Card
    KernelDebugOn.bat               - Enable kernel debugging
    KernelDebugOff.bat              - Disable kernel debugging
    KernelDebugSettings.bat         - Display kernel debug settings
    KernelDebugUsb.bat              - Configure for WinDbg over USB
    PrepareDriverInstallation.bat   - Automates section 3.1
    Reboot.bat                      - Soft reboot
    Shutdown.bat                    - Hard shutdown
    Takeown.bat                     - Remove readonly attribute of driver files, 
                                      such as %SystemRoot%\System32\Drivers\UMDF\BcmGnssConfig.xml
    
4.3.2 Configuration Registry File Descriptions
4.3.2.1 Import one or more of these, then go to Device Manager and restart 
    "Sensors\Broadcom GNSS Geolocation Sensor"
    AidingFullOn.reg            - Enable all supported aiding features
    AidingOff.reg               - Disable aiding features
    AidingOn.reg                - Enable selected aiding features (default)
    BCM2076.reg                 - GNSS engine for BCM2076 (evaluation only)
    BCM4750.reg                 - GNSS engine for BCM4750 (evaluation only)
    BCM4751.reg                 - GNSS engine for BCM4751
    BCM47511.reg                - GNSS engine for BCM47511
    BCM4752.reg                 - GNSS engine for BCM4752 (default)
    BCMBASS.reg                 - GNSS engine for BASS evaluation kit
    CollectEphemerisOff.reg     - Periodically collect ephemeris off (default)
    CollectEphemerisOn.reg      - Periodically collect ephemeris on
    Debug_HAL.reg               - Debug HAL specifics
    Delete_NVRAM.reg            - Delete NVRAM in registry
    GlobalIgnoreOff.reg         - Do not ignore aiding inputs (default)
    GlobalIgnoreOn.reg          - Ignore aiding inputs
    LogOff.reg                  - Disable logging (default)
    LogOn.reg                   - Enable logging to trace and file
    LogTrace.reg                - Enable logging to trace but not log file
    LogRawByteStreamOff.reg     - Disable logging byte on BcmGnssBus.sys
    LogRawByteStreamOn.reg      - Enable logging byte on BcmGnssBus.sys
    LOG_All.reg                 - Enable all log facilities for GNSS engine
    LOG_DEBUG.reg               - Enable log priority to DEBUG for GNSS engine
    LOG_Default.reg             - Default log settings for for GNSS engine
    LOG_NMEA.reg                - Log NMEA only
    NetworkIoOff.reg            - Disable NMEA output on UDP port 18723 (default)
    NetworkIoOn.reg             - Enable NMEA output on UDP port 18723
    NvmemWriteOff.reg           - Disable writing NVRAM
    NvmemWriteOn.reg            - Enable writing NVRAM (default)
    SslDebugOff.reg             - Disable SSL debug (default)
    SslDebugOn.reg              - Enable SSL debug
    SUPL_ATT.reg                - SUPL server ATT (default)
    SUPL_IOT.reg                - SUPL server IOT
    SUPL_Off.reg                - Disable SUPL 
    SUPL_ULTS.reg               - SUPL server ULTS

4.4 Debugging 
******************************* Recommendations ********************************
    It is highly recommended to create a CSP case in support.broadcom.com to
    expedite the issue resolution.
******************************* Recommendations ********************************
4.4.1 Driver behavior issues: BcmGnssAtRil.dll, BcmGnssBus.sys and BcmGnssLocationSensor.dll
4.4.1.1 Run %Release%\Test\Trace\Trace*.bat, see section 4.3.1.2, to collect 
trace entries while issue is reproduced and upload to CSP for analysis.
4.4.2 GPS performance issues: BcmGnss.dll
4.4.2.1 Import LogOn.reg and additional Log*.reg to collect log files and upload
to CSP support.broadcom.com for analysis.

5.  WHCK Testing Notes
5.1  Radio Manager System tests
5.1.1  There are known issues with the "Verify Radio State" and "Verify 
SetRadioState" WHCK system tests.  You must apply a Microsoft provided workaround 
before running the tests.  The workaround details can be downloaded from:
https://connect.microsoft.com/site1094/Downloads/DownloadDetails.aspx?DownloadID=45859
5.1.2  When running the tests, enter the following information when prompted:
5.1.2.1  RadioMgrSignature: {46F92918-07DE-4466-8FBA-61D3AA195B49}
5.1.2.2  RadioInstanceID: BrcmGnssRadio
 
================================= End of File ==================================
