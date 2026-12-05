# Views

<img src="./front-iso.JPG"/>

<img src="./back-iso.JPG"/>

<img src="./exploded.JPG"/>

# Dimensions and specs

- width: 5.8"
- height: 2.7"
- thickness: 3.6"
- weight: 10 oz assembled without lens

# Modeling and printing

Google SketchUp is the software used to model the electronic components and design the body.

STL files are used for 3D printing. I use Cura as my slicer. All the parts are printed with PLA.

Units are in inches.

# Print times

- front plate: 15 hrs 49 mins
- back plate: 11 hrs 13 mins
- left grip: 53 mins
- right grip: 2 hrs 36 mins

# Design flaws

The biggest one is the charger, it gets very hot so you need to use a heat-resistant glue or if you are using hot glue you need to use the wires to anchor the charging board down so it doesn't move when the charger gets hot and re-heat the glue. You can see my fix here which is not really a fix just a lot of glue/tape... relying on the USB-C port itself not getting hot and putting hot glue around that to the plastic body.

<img src="./charger-nastiness.JPG"/>

# Screws

Use M1.7*6 screws when you need a big screw head like for the HQ cam sensor or the Pi itself.

M1.4*5 is used elsewhere like the front/back plate seem joining or side grips (grey).

# Electronics

The Pi 3B with a single cell lipo and 2A boost converter has undervoltage problems. If possible should use a 3A boost converter. I'm investigating having the potentiometer put out 5.2V with the 2A boost converter.
