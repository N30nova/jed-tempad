# Jed TemPad

**One app for your whole day.** Jed TemPad turns a phone, a computer or an old tablet into a smart display with 67 features: weather, buses, live planes on a 3D Earth, tasks, games, safety tools and more. It is made for Singapore, and many parts work worldwide.

**[Open the website](https://n30nova.github.io/jed-tempad/)** · **[Download the Android app](https://n30nova.github.io/jed-tempad/Jed-TemPad.apk)** · [Version history](CHANGELOG.md) · [Credits](CREDITS.md)

Current version: 111 (3 January 2027)

![Jed TemPad on a tablet: a 3D Earth beside the clock, weather, haze and buses](pictures/tablet.png)

| Planes on the Earth | Menu | Diplomat | Sentinel |
|---|---|---|---|
| ![3D planes that glow in the colour of their height](pictures/earth.png) | ![The Tools menu](pictures/menu.png) | ![A casual message rewritten in three professional ways](pictures/diplomat.png) | ![Cybersecurity news and service status in one page](pictures/sentinel.png) |

## Get it

| You have | What to do |
|---|---|
| Android 7 or newer | [Download the APK](https://n30nova.github.io/jed-tempad/Jed-TemPad.apk) (about 4 MB) and open it. Steps and a QR code are on the [app page](https://n30nova.github.io/jed-tempad/#app) |
| iPhone or iPad | Open the [website](https://n30nova.github.io/jed-tempad/), tap Share, then Add to Home Screen |
| Computer or Chromebook | Open the [website](https://n30nova.github.io/jed-tempad/) |

It is free, without an account and without ads. A few extras need a free key of your own, which stays on your device.

## What it does

The home screen always shows the clock, weather, rain alerts, haze and the next buses. The rest is in five groups.

### Daily

- **Weather** with rain radar, **Tasks and notes** with reminders, **Calendar** and birthdays, **Timer** and sleep tracker
- **Calculator** and BMI, **Finder** for toilets and shelters, road **Cameras**, **Class**
- **Wardrobe:** photos of your clothes, outfits that suit the weather, a week planner and laundry
- **Pins** (app): your apps and websites in one place

### Travel

- **Buses and roads:** live buses on a map, traffic, taxis and road works
- **MRT:** line map and trip planner with a get-off alarm
- **Sky:** live planes, airports and satellites
- **Flights:** a companion for your own flight, and maps of Changi, Jewel and Seletar
- **Cards and tags**, and a **Packing** list

### Media

- **Earth:** a 3D globe with glowing 3D planes, satellites, ships, earthquakes, storms, reported cyberattacks and more
- **News** you can listen to, robotics, and more than 3,000 **Aircraft** with figures and comparisons
- **Radio** and a radio globe with about 2,500 stations, **Health news**, **Anime**, **Films**, and a website dashboard

### Enjoyment

- **Games:** Time Loop, Night Racer, Sudoku, Easy Chess, Right Train and more, all without the internet
- **Drawing** and Air Writer, which paints a message in the air with your phone
- **Wordsmith:** a new word each day, a quiz, and the words of the year since 2015
- **Animals**, and **TOTO and 4D** results. Draws are random, so it cannot predict them

### Tools

- **Sentinel:** cybersecurity news, the status of 42 websites and games, and solar storms
- **Diplomat:** makes messages professional and polite, writes e-mails, translates, and explains business words
- **LocaDeNet:** family location by consent, your own devices, battery and network
- **Universal Remote:** a remote camera, and a remote for TVs, PCs and Chromebooks
- **Nexus Comms:** off-grid chat, pictures by sound (SSTV), Morse code, AI on your own device, big text and translation
- **MailVault:** spare e-mail addresses and, in the app, deleted messages
- **SurvSkills:** a survival manual with 30 guides and offline maps, also as [a PDF](https://n30nova.github.io/jed-tempad/survival.pdf)
- **Eldercare:** a big help button, check-ins, fall detection in the app, first aid and memory games. It is a helper, not a medical device
- **Screens and fonts:** a screenshot tool and letter styles

It has **7 themes** and **11 languages**: English, Chinese, Malay, Tamil, Indonesian, Filipino, Hindi, Japanese, Korean, Spanish and French.

**Only in the Android app:** the card and NFC reader, infrared remote, Bluetooth keyboard and mouse, off-grid chat, fall detection, screenshots, deleted messages, Pins, and rain alerts while the app is closed. In the menu, a label shows what needs the app and what works offline.

## What's new in version 111

- **Dead Air from the drone.** You now see through the drone's own camera. Tap Tilt to look down for the drop, or drag it for any angle. Landing on the ring unloads by itself. "Behind the drone" is still there in Settings.
- **Real city plans.** The buildings, lanes, car park, railway and shrine stand where they stand in real districts of Singapore (Toa Payoh), Seoul (Haebangchon) and Tokyo (Koenji). Plans: © OpenStreetMap contributors. Heights and looks are made up, and no names or addresses are kept.
- People now wait inside their homes, on balconies or at their corridor door. Many more zombies, on the roads, in corridors and in some homes, with moving arms and legs.
- Brick, plaster, tiles, wood, metal, asphalt and grass textures in Dead Air; hull plates, rust and deck grain in Naval Air Defence.
- **Your own controls in both games.** Settings, "Move and resize": drag every button, the radar, the map and the sticks, change the size of all or only one, or swap the sides. Kept for upright and sideways screens on their own.
- Better places from the start: buttons sit in an arc around the thumb, the radar and map are bigger, and a tap on the Dead Air map makes it large.
- Naval Air Defence: less glare, a brightness setting, clearer targets, auto fire, and aim help with a line to the point to shoot at.

Older versions are in the [version history](CHANGELOG.md).

## Your privacy

- Tasks, notes, cards, clothes and photos stay on your own device.
- Your exact place is not sent to the plane and ship services. They get a rounded one.
- Remote control, cameras and family location work only after pairing or a yes from the other person, and show that they are on.
- Your text goes to an outside AI or translator only when you choose one and tap a button.

## How it works

- `index.html` is the whole app in one file, and `Jed-TemPad.apk` is the same app for Android.
- `sw.js` keeps the newest page, so the site also opens without the internet.
- `tools` and `.github/workflows` hold the jobs that refresh the shared data.
- `pc-remote` is the program for Windows and Linux that the PC remote talks to.

## It runs by itself

Nobody has to be online for this app to keep working, and it does not depend on any AI service. The AI helpers are optional.

- The phone or browser reads weather, buses, trains, haze and news straight from their public sources
- GitHub Actions refresh the shared files (train map check, airport places, radio positions, prices, events, headlines, anime, films, space news, missing animals, dengue, TOTO and 4D). They use only GitHub's own token and switch themselves back on
- `index.html` is the whole website in one file. To change it, edit that file and commit. To move it, copy the files to any web host
- To build the Android app, open the Android project in Android Studio. Keep the signing key safe: updates install only with the same key
- If a job shows a red cross under Actions, open it, read the last line and choose Re-run jobs. The app keeps the last good file until then

## For the owner

- **Road speed and accidents (optional):** get a free key from LTA DataMall and save it as the repository secret `LTA_KEY` (Settings, Secrets and variables, Actions). The timer `road.yml` then updates them about every 10 minutes.
- **PC remote:** `PC-Remote.exe` and `PC-Remote-linux` are built from `pc-remote` with Go: `go build -trimpath -ldflags "-s -w"`. The page inside it is made from the same parts as the app.
- **Missing animals:** each post opens an issue here. Open its link to look at the post. Add the label `show` to show it in the app, or close the issue to refuse it or take it down.
- **Film posters and Singapore dates (optional):** get a free API key at themoviedb.org. In this repository open Settings, Secrets and variables, Actions, and add a secret with the name `TMDB_KEY`.

## Please note

Live information can be late or wrong, so check official sources for anything important. In an emergency in Singapore call 995 (ambulance and fire) or 999 (police).

© 2026–2027 Jed Tan. A personal project. The work of others is listed in the [credits](CREDITS.md).
