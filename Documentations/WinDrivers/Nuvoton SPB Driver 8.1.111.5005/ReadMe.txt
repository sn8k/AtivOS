-----------------------------------------------------------------------
Nuvoton Technology Corporation - Confidential
Nuvoton SPB User Mode Driver Package 
Release Letter
Copyright (c) 2012 Nuvoton Technology Corporation. All Rights Reserved.
-----------------------------------------------------------------------

Nuvoton SPB User Mode Driver Package for Windows 8
Release Letter
Version:  8.1.111.5005
Date:     September 2012


PACKAGE CONTENTS
----------------
   This zip file contains the following files and subdirectories:

   * InstallDriver.exe                      - User Mode Driver Installer
   * DriverFiles\dpinstx32.exe              - 32 bit Command-line utility for 
                                              drivers installation.
   * DriverFiles\nuvotonspb.cat             - Catalog file.
   * DriverFiles\NuvotonSpb.inf             - Information file for the driver 
                                              installation.
   * DriverFiles\nuvoton.cer                - Nuvoton certificate.
   * DriverFiles\i386\NuvotonSpb.dll        - Nuvoton SPB 32 bit User Mode Driver. 	
   * DriverFiles\i386\WUDFUpdate_01011.dll  - CoInstaller for the 32 bit driver
                                              installation.    
   * Nuvoton_EndUserLicenseAgreement.txt    - End User License Agreement.
   * ReadMe.txt                             - This Release letter

  
DESCRIPTION
-----------
   This product is the Nuvoton SPB driver package for Windows 8.
   This package contains the following driver:

   Nuvoton SPB Windows 8-Based 32-bit User Mode Driver
       Version:          8.1.111.5005
       BIOS PnP ID:      NTN1050
      
   The driver implements SPB functionality.
   The driver controls a peripheral device that is connected to a 
   simple peripheral bus (SPB). 


REQUIREMENTS
------------
   * Operating System:
         32-bit Windows 8
    
   * Hardware:
        A platform containing a Nuvoton EC device with appropriate firmware.
        The EC firmware should support I2C functionality.

   * BIOS:
        The BIOS should report the PnP ID NTN1050.


INSTALLATION PROCEDURE
----------------------
   To install, extract the zip file to a directory of your choice on a system
   with an on-board Nuvoton EC device.

   You must have administrator privileges to install the driver.

   Run: InstallDriver.exe


ENHANCEMENTS
------------
   N/A


FIXED ISSUES
------------
* OnQueryStop - Disallow device stop request.

   
KNOWN ISSUES
------------
   N/A

     
HISTORY
-------

8.1.111.5001:
=============
* Removed requirement to declare GPIO resource in ASL.

8.1.111.5003:
=============
* Support silent installation.

8.1.111.5004:
=============
* Fix INF file to comply with Microsoft requirements:
  * Added Nuvoton Copyright.
  * Modify Class and ClassGuid fields to "system".
  * Removed ClassInstall32 field, irrelevant for system-defined device 
    setup classes.
  * Fixed DriverVer field duplication.


-----------------------------------------------------------
For contact information see "Contact Us" at www.nuvoton.com
-----------------------------------------------------------