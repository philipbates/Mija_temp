#Overview

I have some mija thermometers and I'm trying to get them to communicate over bluetooth and show me a 2D temperature map, and historical temperature graphs. 

I've managed to extract the bluetooth keys/tokens using Xiaomi Cloud Tokens Extractor by Piotr Machowski

I will try to flash one of the thermometers to know which ones work correctly

I need to properly set up an environment.

Clearly I tried before, bit messy, looking back I have no idea what I did. Let's start again

https://github.com/atc1441/atc_MiThermometer - this is the good site for the firmware update
In fact, he even has a web tool for flashing
https://github.com/pvvx/ATC_MiThermometer - this is a different firmware version that seems to have better power management or something 

I want to find what the actual model/version is to get clear instructions. 

Here is one output from the token extractor. 
   ---------
   NAME:     Temperature & humidity sensor
   ID:       blt.4.1ltovc365gk00
   BLE KEY:  xxxxxxx
   MAC:      A4:C1:38:69:01:81
   TOKEN:    xxxxxxxx
   MODEL:    miaomiaoce.sensor_ht.t2
   ---------

Not sure that defines which firmware version I have. 

Trying the following:
go here: https://pvvx.github.io/ATC_MiThermometer/TelinkMiFlasher.html
Status: 'LYWSD03MMC HW:B1.6' connected, you can now Do the Activation to either get the Token or flash a new Firmware
If you wait a bit, you get the temp data and can see if it is the right one (for instance, by putting one in your pocket so it goes to 25+ degrees on a cold day). Otherwise just pull the battery on the others. 


I need the id and the key. 
Found by trial and error after extraction using the other tool. - 2nd one in the list

Flashed straight to v59 - hope this is ok. So far the screen is still on. 

After flash, screen stays on (but is frozen)
After maybe 1min it goes to all black LCDs
Leaving it 1min extra to see if it is ok 

Battery out/in - immediate reboot
Still on original firmware

Statement that some BL1.6 versions have problems, try ATC_48 or _55 first. Ok

Re-tried. Unsuccessful. 

Tried flashing with https://github.com/atc1441/ATC_MiThermometer/releases release 86

FLashed - LCD remains on, no blink. Wait 1min, pull battery, no LCD
Search for bluetooth devices - will be there as an ATC.... named device
Reconnect - the telink will tell you to go to another page to flash again
Download ATC_59 and then flash to that. 
Works!

Advertising type: PVVX (Custom) (or ATC1441) with encrypted beacon unchecked — transmits temperature, humidity, battery %, and battery mV in unencrypted 0x181A service data packets. 
Advertising interval: 3000 ms — ensures your ESP32 catches packets reliably while keeping average current draw low.   
Measure interval: 5 (15 s, since each step is 3 seconds) — indoor room temperatures change slowly, so sampling every ~15 seconds saves battery without losing resolution.   

RF TX Power: 0 dB (or +3 dB only if a sensor sits behind thick walls far from the ESP32).   


Leave Recording averaging measurements to flash memory set to 0 (disabled)—unless you specifically need the sensor itself to store an offline historical log that you manually download over Bluetooth later - for the planned ESP32 online setup this is not needed.

Save settings in flash: Click Save current settings in flash (or confirm Send Config writes to flash) so the configuration persists across battery changes.





   
