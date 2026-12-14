- [ ] modeling
  - [x] Raspberry Pi HQ Cam Sensor
  - [x] RPi 3B
  - [x] DC-DC boost converter
  - [x] 3000 mAh 1S lipo
  - [x] USB-C battery charger
  - [x] shutter button
  - [x] back push button
  - [x] power button
  - [x] design body
    - [x] make screw pegs thicker

- [ ] make wrench for C-CS adapter (not needed, exposed can twist by hand)

- [ ] software
  - [ ] basic software
    - [ ] splash screen
    - [ ] home view
      - [ ] lists images
    - [ ] shutter engages camera passthrough
    - [ ] back out to menu
  - [ ] black and white software filter
  - [ ] add specs to splash screen eg. Pi 3B 1GB, software version with github link
  - [ ] battery profiler
  - [ ] bluetooth or WP to transfer files to phone


- [ ] DB for battery
- [ ] DB also track files incrementally

### 12/13/2026

10:23 PM

Alright so this is pretty funny I thought I was taking good black and white pictures but I'm not

I have been enjoying using this camera outside though, met another photographer in the streets was funny

For example I like this picture

<img src="./devlog-images/JDC35_0118_ig.jpg"/>

But apparently it's flat

Which I can see that, if "good" black and white photography is supposed to be about high contrast, big groups of color you know then yeah shrubs and powerlines aren't really it

But it's good feedback, I'll have Claude modify the UI to have a histogram for on the fly adjustment and making stuff darker too, I don't really see a deep black in most of the photos I've taken.

Color is off and on... I'm still using auto and I haven't calibrated each lens kind of thing.

I thought this was pretty picture the green color

<img src="./devlog-images/JDC35_0050.jpg"/>

But that's all automatic settings

---

### 12/03/2026

1:00 AM

I'm just screwing around with claude code here
My shit code's performance is noticeable so I had to reach out to AI senpai

1:27 AM

Holy F I'm just letting it cook lmao I'm so mentally burnt right now but I'm still on/awake

1:30 AM

Yo wtf... this is cool as hell lmao

I did this a long time ago for a start up I was part of, using fake video stream for automated E2E testing of a document signing/video conferencing web app.

1:48 AM

Alright f it I'm just gonna vibe code this to a functional menu and then make it pretty over time

I don't like that the code structure isn't entirely decided by me but I also learned some new shit

1:57 AM

Yo wtf... it just built out the menus so they're touch screennn

FAHHHHHHH I know I'm late to the game but I don't want to give up my autonomy you know... I don't want to be a passenger

2:01 AM

Bro... f me man... let's goooooo damn it, I'm just like "hey why don't you add this thing"... done fahhhhhhh

Ahhh I will embrace it

---

### 12/02/2026

7:13 PM

I'm feeling sad right now but we'll power through the pain

S H I P P P P P I T T T T T T !!!

I got the playlist from programmergrind lol, let's go

7:16 PM

This tiny ass display of the x220 is pissing me off lol

I must adapt

Actually I used to listen to this kind of music Kangluester for example

8:03 PM

Alright still going, so far we have a boot splash screen, 3 second wait, then next menu scene

Need a basic menu differentiation, I haven't come up with a menu design yet for when the camera is not active

I want to see the camera pass through from the shutter

8:06 PM

I had an idea where the character can pop up on any page

You'd have icons for the menu, character can flip around/look at the icon pressed kind of thing

8:11 PM

Okay I'll start with something simple:

- home screen
- camera pass through

After that adding icons

8:50 PM

Dealing with an issue with RPi.GPIO works globally but not with venv

8:58 PM

Alright now I have to get the homescreen and passthrough working

9:28 PM

Oh shiiiii he does have a Klanguestler song in here, Kick Some Ass PRAKAS

This is nasty but I want to get something done, in Pelicam that is the most recent camera code I put together

It's running on the JDC34 camera (blue green)

9:44 PM

The state handling is mixed which is not great, it needs work this is rushed but I've got a working passthrough

9:57 PM

Stopping here for now

---

### 12/01/2026

11:41 PM

I went to my new apartment today, I walked around. I felt alive you know... it's in a "city" but not as busy as like NYC.

I just saw a bunch of people walking around and yeah. I'm excited to do photography again.

I've been slow, beat lately... also have to focus at work.

I'm going to start working on the software for this camera now... a lot of it will be borrowed from past cameras

It will be different in that it is touchscreen driven so there has to be a back button always that you can click

I also want a splash screen with the camera specs kind of like neofetch/fastfetch although I don't have a logo in mind

I'm going to make the UI yellow to stick to the camera body like how the Windows Phone tiles matched the color of the phone

I'm not doing anything serious right now, just going to start laying out files using class-based hierarchy

---

### 11/30/2026

12:31 AM

I'm rendering the video now, it sucks the wifi isn't connecting

I'll have to take it apart again... but I have to anyway because of course... the cheap charger gets hot AF and melts the hot glue... have a risk of it sinking into the body/not being able to connect to it again to charge so I'll fix that.

1:19 AM

Alright I added the wifi-watchdog service all AI code

I just do not want to take this camera part again it's 14 screws

---

### 11/29/2026

4:12 PM

The back plate is almost done printing so I can do assembly while I print the side handles in grey.

I got lucky nothing major really happened with the print, a couple of close calls. I did have to make adjustments to the nut holder for the tripod mount.

5:23 PM

I'm assembling the camera and wiring it up at this point

6:34 PM

Got it fully assembled/wired, waiting for the right grey grip

Going to update the design I have to move the two top screws since they run into the RPi

10:10 PM

Fahhh one of the downsides of not having ports exposed like this camera and JDC34, if the wifi won't auto connect on startup you're just f'd if you need to update the software or get files off of it.

I need an auto connect to wifi script if it doesn't do it normally eg. the nmtui without user input

---

### 11/28/2026

3:43 AM

Staying up to print also my sleep pattern has shifted forward

I've only eaten my first meal so far

I'm thinking about the menu system

The main thing is how there isn't a dedicated back button and I don't have smooth scrolling. I pretty much just have a mouse through the touch screen with my current code.

<img src="./devlog-images/menu-idea.JPG"/>

So I'm borrowing ideas I've seen before like an up/down pagination thing with the pages in between

5:38 PM

Damn the print failed 8 hours in

It was a dumb idea on my part to print it that way anyway I need the seems to be perfect which means they can't be on the printer bed, mine sags/is irregular

7:22 PM

I didn't really sleep well as I didn't fall asleep until sometime around 9 AM.

Woke up near 4 PM

I'm trying to stay up till tomorrow night so that's at least  24 hours straight

I'm mentally burnt so I'm just chilling right now

I'm going to start working on the software though, I've written a few menu systems before and I generally have a process I use now

Until I have the physical hardware built I'm not as driven to work on it

But I want to test this Thinkpad x220's battery life so I just unplugged it at 99% will see how long it lasts while I work on some code

7:45 PM

Going to work out of the pi itself via remote ssh extension on vs code

---

### 11/27/2026

2:50 PM

Man... my sleep pattern is f'd just woke up recently

Been falling asleep around 5 AM which gave me an idea... I should start a print at like 8 AM then it can print all day and when I wake up it's there

I am going to print the shells front-face down which will result in a nastier finish but it will be hours faster than printing it seam down due to the overhang support

What I don't like about the HQ cam sensor is the square thing with a screw going through it to allow you to adjust the flange, it's something that has to be accessible somehow...

So I will have to design this twist on/off ring so I can adjust the flange for specific lenses but then you don't immediately see it and think "oh that's a raspberry pi camera"

It'll be a basic ring locking thing and also I'll design a wrench for the CS adapter thing as that thing sucks to hold onto with your fingers

So yeah I'm gonna have to start over from the shells, work from the top-view horizontal cross section, extrude them, rotate the top/bottom to make it rounded then use scaling to squeeze it into a shape that looks ergonomic.

2:57 PM

Still trying to get going just got my caffeine just drinking an unflavored black tea Lipton you know, Lip my stockings Lip them

3:21 PM

Ugh... SketchUp pisses me off so much, it's because I'm using it for what it's not meant to do... it just takes time to learn Fusion and I want to get this done this weekend

3:51 PM

Alright I just manually made the shell myself it's easy enough of a geometry

Yeah this is looking good

<img src="./devlog-images/shell-design.JPG"/>

4:14 PM

Alright at this point I've got some shells to work with

The back thumb/palm rest not sure if it's big enough but I guess shouldn't be a huge bump either since you have to move your thumb around

Looks like this

<img src="./devlog-images/shells.JPG"/>

Ehh whatever makes it weird, I do like the litte raised portion for the display

Now I have to place all the electronics inside, design mounting holes and what not and the seam where the two halves come together, after that I have the grey grips and the ring locking thing around the RPi HQ cam sensor

4:40 PM

😭

It's ugly as hell

<img src="./devlog-images/ugly.JPG"/>

The side grips are supposed to be inset/counter sunk into the body and these look thick but if they're not thick the plastic will break

I feel like this shit might be annoying to hold

The sharp edges and also collects dirt from your hand

4:42 PM

I have to keep going I'm fighting sadness right now

Need to make progress still a lot of work to do

I don't really want to do this but I need to so when I'm at my new apt I can start taking photos again immediately

4:45 PM

I'm skipping the twist lock thing, will just have a hole for a flat head screw driver to go through

I'm designing with M1.7*6 screws in mind

5:05 PM

Screw hole diameter is 0.05"

Screw goes in 0.048" into front plate, I don't like this but need to with the clamp thing being exposed for flange adjustement (CS adapter rotation)

5:15 PM
 
I'm actually happy with how this ring thing turned out around the sensor, with the flathead screw hole it gives it character

<img src="./devlog-images/camera-sensor-shroud.JPG"/>

Let me put it back together briefly with the grey handles see how it looks with this front accent piece

5:22 PM

Ehh... idk I feel like I achieved the aspect ratio

<img src="./devlog-images/aspect-ratio.JPG"/>

6:30 PM

This actually is looking nice

<img src="./devlog-images/shadow.JPG"/>

Apply smoothening and shadow

The side handles are probably still too thick but it is not easy to inset that and I don't want to deal with it ha.

This will be another one off camera

6:48 PM

Alright did a quick coffee break

I still have a ways to go... I have to reposition the charger so the wrist strap has a place to go.

Fuck SketchUp is lagging already damn it

The lag is bad too like 5 second wait kind of bad

Damn I lost some parts from quitting SketchUp but they're already modeled

Anyway I have to:

- reposition charger
- add wrist strap
- add mounting holes for RPi
- add battery holder
- add holder for charger
- back button in
- power button in
- seam design
- screw design for seam
- screw design for grey side grips

Yeah let's get to it

7:15 PM

21.5 deg

7:32 PM

Making progress, need to find a washer for the push button menu back button

7:49 PM

Damn this is brutal but I have to finish this design today

8:09 PM

This is what it's looking like

<img src="./devlog-images/pan-gif.gif"/>

The buttons were positioned that way primarily due to the physical properties of the button eg. the back part overlapping inside with nearby components

Still I think it looks good, has symmetry

I might make the handles black idk... ehh I'll keep it gray for now at least that's not a huge piece to reprint if I want to change colors

8:16 PM

Alright keep it going at this point just need to do screws

8:25 PM

I am a being aware of this decision... the battery is kind of just floating

Which in theory allows a user to use whatever battery they can fit in there

But also it's just a PITA to design a battery holder with the irregular slope handle

Mesh wise I don't want to screw this up

The reason I'm thinking about it is I don't want this camera to rattle with a loose battery

I'll make a basic U shape thing at least

8:40 PM

Ehh no that f's up the mesh

8:51 PM

FAHHHHHHHH

Alright I might be done with electronic component mounting to the shells

I'm working on the seam now with the screw holes and screw holders for that

9:10 PM

FUHHHHH the back button is too long, it runs into the ethernet/USB ports of the RPi

9:20 PM

Alright so initially I just extended the body to accomodate the button

But actually it seems it'll hurt to push these buttons

So actually I guess I'll just go pure touch screen

Put the power button somewhere else

I guess the power button can stay where it is

9:32 PM

Damn it I don't like that button being there lol

But idk where else to put it...

<img src="./devlog-images/power-button.JPG"/>

Since it's right there it's like in a spot wehre you can't easily push it

It seems to have a purpose being there, I've thought about putting it on the sides/top

Maybe on the left side of the display but close to the left-hand grip...

ughh... it's in a good spot it's out of the way of the thumb

I thought about using a square button for a back button but they're so ugly... it made my green JDC34 camera look terrible having it on there

<img src="./devlog-images/ugly-button.JPG"/>

Ugh... yeah the issue is the dark part is almost the same height as the silver part... so you have to have the entire visible unless you come up with some kind of extension thing... that could be an option

I did like the symmetry of the matching the power button

Ugh... no I don't want to deal with another part to design, I also am still thinking the grip forces your palm to curl around the camera and having to bend your thumb inwards that much to push the back button often could be annoying/painful over time

10:27 PM

Omg... I'm kind of regretting these external grip things... they need so many screws to attach fahhhhh

They could just be glued in but then it'll suck if you want to take the camera apart

11:27 PM

I see the light, damn I haven't eaten yet

My hand hurts too from holding the mouse/modeling

11:35 PM

Alright I need a break but the parts are all modeled and screws aligned

11:49 PM

Alright at this point I am able to print, I'm not sure how long I'll be up but I'll definitely start printing before I go to sleep

Damn yeah the front plate takes 15 hrs 26 minutes

Back plate is 11 hrs 13 minutes

---

### 11/26/2026

1:49 PM

Alright so I actually just went ahead and binged Blade Runner 2099 lol, it was good

I have four days in a row to make this camera, I can sleep in as long as I want to

I just need to do it, I have nothing else to do, good for content for the YT channel

I still need to do my workout

First thing I have to do is design the Pi 3B which is just a basic volume type measurement

Then place the parts and design the shell

What's funny is I'm still using Google Sketchup and I know this shit is gonna start lagging at some point

3:01 PM

Alright I did my work out, have a new cup of coffee

I will say I'm not really feeling psyched to do this

It feels like a chore, but I want to have a physical camera to use/work on software wise

The other cameras still exist (two I gave away)

At least this camera is pretty simple in terms of components and body, it doesn't have like a hinge mechanism for example

<img src="./devlog-images/jdc35-camera-parts.JPG"/>

3:02 PM

Alright starting to model the Pi 3B let's see how long it takes me, I know I could get a model from somewhere online

3:31 PM

Alright very basic Pi 3B modeled, mostly concerned about outer-most dimensions

3:33 PM

Now to design the shell

3:37 PM

Good thing I checked I had the right HQ cam model, it was the Arducam IMX477 model which has different mounting hole distance dimensions

4:36 PM

Still working on the general shape, figuring out where parts are

The full sized Pi is pretty damn big... which unfortunately messes up the original aspect ratio of the camera (better fit for Pi Zero) the other thing is SketchUp is really limiting of a program for organic design (curves) this is also one of those cases where you might even bust out some clay and shape it by hand, 3D scan it into a program but again goes back to complex curves

I need to actually learn a real 3D modeling program like Fusion

Ultimately for this camera and time I'll just settle on something

In the end I end up liking it anyway but yeah

5:12 PM

Faaahhhhhhh

Yeah I'm stuck right now, I can't extrude this thing

<img src="./devlog-images/shell.JPG"/>

5:18 PM

It looks like I can export the shells as an OBJ and add thickness to it via Fusion/Blender

Let me try that

OMG my sketchup is lagging already f me and it's an i9 50gb of ram situation

5:25 PM

God damn it Fusion isn't working something about not being able to go online

I'll have to uninstall reinstall it

5:42 PM

Got side tracked having to uninstall/reinstall Fusion, I need to do this though so I can do that shell extrusion.

5:51 PM

I opened up JDC34 Camera's assembly to steal the tripod nut from it and man I felt proud/happy to see this thing I made.

<img src="./devlog-images/jdc34.JPG"/>

That was more complicated than this yellow camera

6:46 PM

I did succeed in using Fusion to create a shell but the cost fahhhhh

<img src="./devlog-images/topology-gore.JPG"/>

I've seen these in memes these topology gore, now here I am

It's gonna be brutal cutting holes through that and trying to keep the mesh solid

6:52 Pm

I'm probably going to regret going down this route (using this terrible topology shell)

6:59 PM

This is not gonna work... the back plate is even worse...

I'll just redo it damn, it'll take too long for me to learn Fusion right now

I'll start again tomorrow... maybe I'll continue idk

I need to eat

I think the simplest way to salve this is take the top down cross section, add a thickness to that and then redo the outer rounded corners

I've only been up like 5-6 hours so far so I really shouldn't stop now

9:39 PM

Well I'm spent but I'll get it designed tomorrow and printed over the weekend

---

### 11/24/2026

11:21 PM

So I'll be moved into my new apt by Dec 7 and at that point I can start walking around outside doing photography.

I want to have this camera built and programmed by then.

I want to watch the upcoming Blade Runner 2099 show which comes out this Friday.

I have a half day tomorrow and then Thu/Fri off so I'll get this camera designed and built by the weekend latest.

I need to get to printable stage before I watch any of Blade Runner

Software I can slack on, it's the hardware I need to design/print build.

The printing is going to take a while, the JDC34 camera the back half took 13 hours to print...

This one it's two halves and then it has extra side pieces in a different color.

I'll program the software with the x220.

### 11/16/2026

9:07 PM

I want to work on this... trying to get motivation

I will build this camera before Dec 1st when I move into my new apt where I can start walking around doing urban photography

Also going to use a Pi 3B for the board 1GB ram my old house server

11:35 PM

I moved some 3D parts into the assembly file, that'll be where I design the body

Still need more parts

---

### 11/04/2026

6:20 PM

I'm going to pick up work on this hopefully latest by this weekend

I want to bust out the camera design/start printing it

But I did have a thought about adding a black and white preview which is easy to do through OpenCV (unless that's only grey scale)

### 10/29/2026

12:34 AM

I'm really liking this look

<img src="./devlog-images/cam-screws.JPG"/>

Can see how the screws would work, two yellow half shells come together around the parts. Then the grey grip parts go around which are also plastic.

Could add texture to it

Was also thinking about the menu system, I want transparent like tiles matching the color of the body

<img src="./devlog-images/menu.JPG"/>

---

### 10/28/2026

5:04 PM

So I'm not really feeling a specific design

I drew this one recently... I saw this solid yellow instax mini 9 cameara which made me think I do want a "solid yellow" camera.

Although below I have added grips that would be a dark contrast.

<img src="./devlog-images/design2.JPG"/>

I guess I could put the power button in the grip. Counter sunk in/flush with the handle. Idk though that's a seem location for the two panels to join.

The shutter button I'm thinking about having it pointing forwards a little so it's naturally under your finger.

I was looking at a sketchup tutorial on designing curved surfaces.

BUt yeah as I mentioned I'm not really feeling a specific design, I'm more concerned about the hardware... I do like the design above.

The one thing to note, the grip curvature goes backwards too. So it's not like the back is just flat.

9:27 PM

I think to pull this look off for real I'll need to add panel gaps and use like a permanent marker to color them black so it pops like this.

That would make it cool and it won't be solid in certain areas like the two semi-circles surrounding the sensor mount would be a lighter incomplete black circle

I initially thought I'd put the wrist strap on the bottom of the camera but actually the top right might make more sense.

Hmm idk

<img src="./devlog-images/strap.JPG"/>

Seems like it looks worse, it does give it more features, not just a uniform yellow block thing but I like the cleaner top look

I'm liking this look though I can go with this design

10:28 PM

What's bad is I'm tempted to add a speaker with an amp and a mic to this. That way it can make sound and I can talk to it via STT and run a small model considering this Pi has 4GB of ram on it kind of a waste not to use.

I have another camera designed for this. This one is supposed to be a simple one.

Lol my right arrow key on my keyboard just peaced out.

---

### 10/14/2026

12:16 AM

Alright so I was browsing random DIY cameras trying to get motivation

I started seeing a lot of plain looking cameras you know, basic bodies

What is nice about a thing is character, charming

Anyway I had this random thought of this camera looking like this:

<img src="./devlog-images/what.JPG"/>

Which where tf did that come from... but probably x-men I guess.

I'm seeing like a yellow x in my mind

I'm not saying it will look like this but it will look like something with color and character

12:24 AM

What's bad is I can't easily design a shape like that with SketchUp I could do some janky similar thing but yeah.

The main thing is I don't want a solid color, it has to be multi-color like it has layers.

Here's a simpler one

<img src="./devlog-images/design-multi-color.JPG"/>

---

### 09/28/2026

6:40 PM

I'm still not very motivated but trying to make another camera. I'm not really able to go anywhere right now since my car got totaled. I'm also trying to get back my old passion/happiness from building stuff.

I'm still working on a desing for this camera. I know I want the display to be prominant, rising above the body with a fillet around it.

8:47 PM

I don't really have a specific design for this camera other than making it basic and the color scheme grey and yellow. Also the other main reason is I wanted to use this lens which needs to adjust the flange to focus.

<img src="./devlog-images/basic-design.JPG"/>

This will be designed to have a left and right hand mode regarding the grip and the buttons.

### 03/08/2026

7:56 PM

Still don't have the DSI display for this camera, I have modeled it but I'm not sure if Amazon will come through or if I have to buy it from Waveshare

I also have a distraction with this EEE PC I bought which I'm going to use as an agent harness client

But I got a Pi 4B with an SD card, raspbian on it, Arducam plugged in

Trying to run mjpeg server on there just to focus the camera

8:06 PM

Well... it turns out I can't focus the Som 25mm Lytar on the Arducam

It has to not have a C-CS ring and the lens has to be pretty much unthreaded to fit...

So... I'll just steal the RPi HQ cam sensor from the Modular Pi Cam since that camera is getting retired anyway with its poor display.

8:23 PM

man that lens is so good, it's sharp

I'll start designing the body even if I don't have all the physical parts

this camera is a lot simpler than JDC34 so it'll be faster to design although I have to print some new things like the snapping/angle swivel thing for the sensor mount

I'm "trying" not to spend more money, although I've got my eye on another 10mm C-mount lens... since the Som 10mm I have is not great, it's usable but the clarity is lower than the Kodak 152mm or this Som 25mm

---

### 03/04/2026

7:06 PM

Going to start some modeling work

7:23 PM

Ehh... the RPi HQ cam and Arducam IMX477 are different

Namely the plastic lens holder thing, on the Arducam the tripod mount is not detachable... that means it has a larger footprint (this is the word I was looking for one time)

Also the way it locks the adjustable flange is different, it's top-to-bottom vs. sideways like on RPi HQ cam

I was trying to design the hinge sensor thing as a square will have to see

Maybe I just make it bigger so it holds Arducam and then the RPi version fits inside that

7:48 AM

Alright that's pretty good, did some modeling, brought over existing models

---

### 03/03/2026

6:44 PM

Geting some parts in

<img src="./devlog-images/2-brothers.JPG"/>

Mmm grey in the front, yellow in the back

I also got the 3000mAh single cell lipos in damn they are fat

8:05 PM

<img src="./devlog-images/design-1.JPG"/>

<img src="./devlog-images/design-2.JPG"/>

It's funny I feel bad that these RPi's have 4GB of ram, it's a complete waste... the current code barely runs near 500 MB so going forward unless it'll run an LLM I'm trying to use the 1GB RPis.

Can see this camera looks more like a normal camera.

Except that the sensor flips out.

8:19 PM

I've been thinking about the onboard LLM, 4GB limit since 8GB is too expensive

It could look at the image and from the detected items say something on the overlay

Like a stream of thought, words sprinkled across the OSD that could be neat

Something like "I spy...." these words would be translating/rotating/moving across the scene

8:45 PM

Hmm... maybe not during the passthrough, looks like the FPS will severely drop into the single digits

In theory at least for the IMU-equipped cameras, they can do VIO

---

### 03/02/2026

6:12 PM

While I am pretty busy, 40hr week day job, trying to launch an app like a startup, I am still gonna build new cameras like this one. Today I had this thought of a camera a month but that's a little excessive. So I think I can do one every 2 months... I have at least 5 other cameras including this one, all unique in their own way/purpose.

I ordered the parts for this one so I'll have this camera built before April ends.

I ordered 3 more lenses... so I kinda spent more money there than I should have. I am using parts I already have for this camera so this one for example will use an Arducam IMX477 that I already have. It'll be overpowered with a 2GB Pi 4B, I decided it can use 1GB ram if using a DSI display.

One of the cameras will have a mic/speaker and an on-board LLM so that one will need a higher RAM board.

This particular purpose is giving the camera "life". It should have an IMU as well so it can feel itself moving.

They say you should use 8GB RAM but I'll try to use 4GB... idk, the thing is it's not doing much it's primarily for talking, I'm still unsure what it will do.

8GB for some reason seems excessive and the price is almost double the 4GB version at $75.

But... might as well commit ha.

6:48 PM

The main reason I wanted to make another camera after the blue-green one (JDC34) is the flange not being adjustable... that was kind of a fail on my part although I had a specific design/vision in mind.

So the newer cameras if using the HQ cam will have adjustable flanges (meaning the flat head screw is accessible).

JDC34 is such a neat camera though how bulky it is and the angle on the display vs. the roundess of the body

Oh yeah, I'm gonna design some kind of 3D printed rench thing that can clamp/twist the C-CS adapter without damaging it (from metal pliers)

It actually could just be a circle thing you put over the C-CS adapter

Like a magnifying glass with geared circumference

11:01 PM

This is the ratcheting sensor tilt mechanism and also neck strap rods

<img src="./devlog-images/designs.JPG"/>

---

### 02/23/2026

8:50 PM

Put the push button switch on top-left, no on back plate

back plate top-left

I'm going with the push button switches because the slide ones are cheap/break

---

### 02/22/2026

8:47 AM

I'm going to design this camera, I'm sold on the grey and yellow design (back plate is yellow)

It's going to be much simpler hardware wise

No IMU, no secondary screen, no physical buttons except the shutter

The other thing I want is a bluetooth mobile app so the photos are immeidately transferred to my phone upon being taken

That way the device is kind of disposable in a way

It's still expensive but after seeing the 640x480 resolution it's tough to go back to a SPI display. The DSI display is brighter too.

I could get by the low resolution using OSD focus hints eg. laplace variance number or that FocusFOM

I'm also thinking this sensor (and lenses) in my experience seems to be more suitable for street photography and buildings (big objects with the same color)

Where I live too, it's kind of boring nature/landscape wise so I think it will be good when I get more brave and go into towns/downtown areas

But yeah, I'm going to get Pi 4B 1GB RAM, it still seems stupid to use a full computer but it interfaces with all the parts as is

But the price will go down, if I use less/cheaper parts, like the SD card instead of 128GB I can just a 32GB one.

8:52 PM

I won't build this new camera until I finish Pelicam though

That includes both DSI display and SPI display

---

### 02/19/2026

8:31 PM

Thinking about colors

This camera physicall/externally will be really simple, one physical button that is the shutter

The display doesn't fold out but the sensor does, if you want to do a low photo of say a flower, you can flip the sensor upwards and then look down at your camera's screen

<img src="./devlog-images/colors.JPG"/>

Thinking about colors, I'm thinking of doing a split color like the pi-ro cam

This also will not use an 18650 battery, it'll use a flat cell

So the handle is purely for ergonomics/not housing an 18650 cell

---

### 02/17/2026

8:40 PM

<img src="./devlog-images/camera-design.JPG"/>

I'm hung up on this tilting sensor, mostly so you can look down at the display

I also thought of this raised/flange thing circular

---

### 02/13/2026

6:23 PM

This is kind of bad but I'm already designing new cameras...

A major "flaw" in the JDC34 camera is the sensor being inside the body...

You can't adjust the flat plate so that lenses are naturally focused (without unscrewing)

Granted every lens design varies and if I focus for one, I don't focus for the other...

The other thing I want to address is making a really simple camera hardware wise where I can fully document it

Assembly and software

This one in particular it focuses on the touchscreen display as I've realized with the JDC34 camera that it's kind of redundant

To have physical buttons aside from the shutter when you have a touch screen.

The JDC34 camera is also a lot harder to build and doesn't have the seam when joining the two halves

And as someoned point out the JDC34 camera is hard to hold, like the shape is odd

It's not hard to hold but it's not ergonomic for sure

Some doodles I've had

I'll finish the JDC34 camera software before I start this project

<img src="./devlog-images/design.JPG"/>

This one is really going on the hand-held concept

But the other piece is, the sensor is on a hinge, so while the dispay doesn't move against the body (no hinge)

The sensor does and it'll use these bump/ratchet things (plastic) to provide resistance/hold the hinge in place

It has one physical button, the shutter
