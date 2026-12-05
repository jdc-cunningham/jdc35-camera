# Electronics

<img src="./3A-boost-converter-swapped-in.JPG"/>

You can see the grip has a lot of space and I actually use a folded paper towel to take up the remaining space to keep the battery snug. I was in a hurry to build this camera so I didn't really do a lot of internal design other than the screw mounting points.

# Parts list

I wanted a simpler camera so that's why this camera doesn't have an IMU or secondary display, other physical buttons except the power and shutter.

These prices are pre-scalping prices and prices I bought them at granted I may have purchased these parts several years ago.

The downside of cheap parts like the charger is they get really hot, be aware of that for assembly as it will re-melt hot glue.

## Unit cost ~$155.00

Doesn't include 3D printing material, screws (M1.7*6, M1.4*5)

M1.7*6 used for mounting hardware eg. RPi body or RPi HQ cam

Smaller screws for putting two halves together and side grips to body

Rest of the camera is assembled with hot glue like the power switch, display, switch, USB-C charger

Super glue for the tripod nut

| Part Name                              | Cost                       |
| -------------------------------------- | -------------------------- |
| Raspberry Pi 3B                        | $35.00                     |
| Raspberry Pi HQ cam                    | $50.00                     |
| Waveshare 2.8" DSI touchscreen display | $55.00                     |
| USB-C 5V charger 1A                    | $00.80                     |
| DC-DC boost converter 3A               | $05.00                     |
| Shutter button 12mm 12V 2A             | $01.60                     |
| 1S 3000 mAh lipo                       | $07.25                     |
| Push locking switch                    | $00.14                     |
| Tripod 1/4-20 hex nut                  | $00.15                     |

# Voltage warning

The Pi 3B needs 2.5 A ideally at 5V.

I am using an `mEZD41503AA` 3A boost converter these are pricier than those cheap blue MT3608 DC-DC 2A boost converters.

# Wiring

<img src="./wiring.JPG"/>

Look at the resistor between the switch and the pi GPIO this is important I used a 5K ohm resistor.

Notice in this video that the switch is between the lipo and the BMS, you can argue that could go between the BMS/charger and the boost converter. Since if you leave it as shown above it means the parasitic draw of the BMS doesn't run when the switch is off, but you have to remember to turn it off. Which utlimately right now I don't think it matters. In this camera I added the switch after the BMS.

This is the cliche wiring where the charger/bms is connected to the lipo then the output of the BMS is connected to a boost converter to get 5V out then there is a switch between this and the Pi 3B which is powered through the 5V rails.

See this [video](https://youtu.be/i0W8CyrpKEc?si=RWZvbMhvMDWHU_B_&t=715) I did for more info.
