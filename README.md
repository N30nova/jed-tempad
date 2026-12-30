# Jed TemPad

Jed TemPad turns a phone or an old tablet into a smart display for your room. It puts the things you check every day in one place, so you do not need many apps or websites.

**Open it:** https://n30nova.github.io/jed-tempad/

**Android app:** [Download the APK](https://n30nova.github.io/jed-tempad/Jed-TemPad.apk) (Android 7 or newer, about 2 MB). Steps and a QR code: https://n30nova.github.io/jed-tempad/#app

iPhone and iPad cannot use the APK. Open the website there, tap Share, then Add to Home Screen.

Current version: 69 (28 December 2026)

## What it does

- **At a glance:** clock, weather for any place you pin, rain alerts, haze and news
- **Travel:** bus times, MRT trip planner with a get-off alarm, live traffic, road cameras, planes and satellites, and a finder for toilets and shelters
- **Daily:** tasks with reminders and pictures, a timer with a sand clock, bubble tea and other pictures, calendar, notes, birthdays, sleep tracker
- **Wardrobe:** photos of your clothes, outfits that suit the weather, a week planner and laundry
- **News:** headlines you can listen to, disasters in a tab of their own, markets, events, courses, deals, robotics and anime
- **My flight:** when to leave, a warning before the gate closes, the plane on a map, and what to do if you missed it
- **My devices:** battery, storage and memory of your own phones and PCs, with a message, a sound to find them, and lock for a PC
- **NFC and RFID (Android app):** read, write, erase and lock tags, tasks on a tag, profiles with folders and backup, the phone as an NFC tag, and a plug-in reader page for 125 kHz and UHF. It leaves bank, travel, identity and secured door cards alone
- **TOTO and 4D:** official results, patterns with an honest test, and a notebook with a spending limit. Draws are random: it cannot predict them
- **Games:** Time Loop (a time travel puzzle), Night Racer, Power Grid, Bug Squash, Bomb timer, Sudoku, Picture Algebra, Easy Chess and Right Train (real stations in Singapore and Japan). All of them work without the internet
- **Tools:** calculator, live translation, big text and hand signs, packing list, network test, radio and more
- **Off-grid chat:** text messages from phone to phone by Bluetooth and local Wi-Fi, without the internet (Android app)
- **AI chat:** a small AI that runs on your own device after one download
- **Learn:** word of the day, and a survival manual with 30 guides and offline maps, also as [a PDF](https://n30nova.github.io/jed-tempad/survival.pdf)
- **Safety:** Singapore emergency numbers and world alerts

It has 6 themes (Control room, Portal lab, Field guide, Bunker terminal, Smooth and Fantasy) and 11 languages.

## New in version 69

- Films: out now, coming, news, events and deals, own lists (want to watch, watching, watched, pinned), and one search for everything about a film
- Missing animals in Singapore: posts by people, a poster maker, news and what to do first
- Space events: eclipses, shooting stars and planets for your own place, with pictures, and on the sky behind the clock
- Train maps in Right Train: Singapore, Tokyo and the bullet trains
- Shared tags: name the Apple Find My and Google links that others share with you
- The menu shows what works offline, what needs the internet, and what only the Android app can do
- The Android app says when a newer version is ready

## For the owner

- **Missing animals:** each post opens an issue here. Open its link to look at the post. Add the label `show` to show it in the app, or close the issue to refuse it or take it down.
- **Film posters and Singapore dates (optional):** get a free API key at themoviedb.org. In this repository open Settings, Secrets and variables, Actions, and add a secret with the name `TMDB_KEY`.

## It runs by itself

Nobody has to be online for this app to keep working, and no AI service is part of it.

- The phone or browser reads weather, buses, trains, haze and news straight from their public sources
- GitHub Actions refresh the shared files (prices, events, headlines, anime, films, space news, missing animals, dengue, TOTO and 4D). They use only GitHub's own token and switch themselves back on
- `index.html` is the whole website in one file. To change it, edit that file and commit. To move it, copy the files to any web host
- To build the Android app, open the Android project in Android Studio. Keep the signing key safe: updates install only with the same key
- If a job shows a red cross under Actions, open it, read the last line and choose Re-run jobs. The app keeps the last good file until then

Version 68 added 18 survival guides, offline maps and emergency numbers. Version 67 added haze by region, backup sources, the backup file and crash protection. Version 66 added the NFC and RFID toolkit and the new Control room look. Version 65 added My flight, My devices, the animal translator, TOTO and 4D, and Time Loop. Version 64 added Right Train in Singapore, off-grid chat, AI on the device, the survival manual, the word of the day and the Android app page. Version 63 added Easy Chess, Right Train, the coloured World alert map, the Disasters tab, the timer pictures and new animals. Version 62 redrew the Fantasy theme and added the calculator to Picture Algebra. Version 61 added the wardrobe, Sudoku, Picture Algebra, better games, weather places you can pin, the matte Smooth theme and the menu in 6 groups.

## How it works

- `index.html` is the whole app in one file.
- `Jed-TemPad.apk` is the Android app, and `survival.pdf` the survival manual.
- `sw.js` keeps the newest page, so the site also opens without the internet.
- GitHub Actions collect prices, events, translated headlines, dengue clusters, anime events and draw results on a timer. GitHub sometimes runs these late.
- Your tasks, notes, cards and wardrobe photos stay on your own device.

Some functions, such as the card reader, the infrared remote and rain alerts while the app is closed, need the Android app.

Country outlines: Natural Earth (public domain).

## Please note

It is made for Singapore, and many parts work worldwide. Live information can be late or wrong, so check official sources for anything important.

## Credits

Letters, all under the [SIL Open Font License 1.1](https://openfontlicense.org), cut down to the characters the app needs:

- Barlow Condensed, Copyright 2017 The Barlow Project Authors
- Almendra, Copyright (c) 2011-2012, Ana Sanfelippo
- Cinzel, Copyright 2020 The Cinzel Project Authors
- VT323, Copyright 2011, The VT323 Project Authors
- Jersey 15, Copyright 2023 The Soft Type Project Authors

The Control room theme is drawn for this app in the spirit of [evangelion-ui](https://www.ff.bio/ui/evangelion) by Soham Waychal (MIT).

Plate boundaries come from [PB2002](https://github.com/fraxen/tectonicplates) by Peter Bird, converted by Hugo Ahlenius, Nordpil ([ODC-By](https://opendatacommons.org/licenses/by/)). Emergency numbers come from [Wikipedia](https://en.wikipedia.org/wiki/List_of_emergency_telephone_numbers) ([CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)).

Films, station positions and names come from [Wikidata](https://www.wikidata.org/) (CC0), film descriptions from Wikipedia (CC BY-SA 4.0), cinemas from OpenStreetMap (ODbL). Space events are worked out with [Astronomy Engine](https://github.com/cosinekitty/astronomy) by Don Cross (MIT). With a key, film posters come from TMDB. This product uses the TMDB API but is not endorsed or certified by TMDB.

The AI runs with [wllama](https://github.com/ngxson/wllama) (MIT). The models are downloaded from Hugging Face when you ask for them: Qwen3.5 (Apache 2.0) and LFM2.5 (LFM Open License).

© 2026 Jed Tan. A personal project.
