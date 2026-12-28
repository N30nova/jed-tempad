# Jed TemPad

Jed TemPad turns a phone or an old tablet into a smart display for your room. It puts the things you check every day in one place, so you do not need many apps or websites.

**Open it:** https://n30nova.github.io/jed-tempad/

**Android app:** [Download the APK](https://n30nova.github.io/jed-tempad/Jed-TemPad.apk) (Android 7 or newer, about 2 MB). Steps and a QR code: https://n30nova.github.io/jed-tempad/#app

iPhone and iPad cannot use the APK. Open the website there, tap Share, then Add to Home Screen.

Current version: 64 (28 December 2026)

## What it does

- **At a glance:** clock, weather for any place you pin, rain alerts, haze and news
- **Travel:** bus times, MRT trip planner with a get-off alarm, live traffic, road cameras, planes and satellites, and a finder for toilets and shelters
- **Daily:** tasks with reminders and pictures, a timer with a sand clock, bubble tea and other pictures, calendar, notes, birthdays, sleep tracker
- **Wardrobe:** photos of your clothes, outfits that suit the weather, a week planner and laundry
- **News:** headlines you can listen to, disasters in a tab of their own, markets, events, courses, deals, robotics and anime
- **Games:** Night Racer, Power Grid, Bug Squash, Bomb timer, Sudoku, Picture Algebra, Easy Chess and Right Train (real stations in Singapore and Japan). All of them work without the internet
- **Tools:** calculator, live translation, big text and hand signs, packing list, network test, radio and more
- **Off-grid chat:** text messages from phone to phone by Bluetooth and local Wi-Fi, without the internet (Android app)
- **AI chat:** a small AI that runs on your own device after one download
- **Learn:** word of the day, and a survival manual with 12 guides, also as [a PDF](https://n30nova.github.io/jed-tempad/survival.pdf)
- **Safety:** Singapore emergency numbers and world alerts

It has 6 themes (Control room, Portal lab, Field guide, Bunker terminal, Smooth and Fantasy) and 11 languages.

## New in version 64

- Right Train now has Singapore: 14 MRT stations with their real platform letters, the full Circle Line loop, and trips with a change. In Japan you can choose English or Japanese signs
- Off-grid chat, with private groups that only people with the code can read
- AI chat on the device. Injuries and emergencies show the app's own checked guides instead of an AI answer
- Survival manual: 12 guides with moving pictures, a quiz, a PDF, and a video you can save
- Word of the day, with a quiz
- A page to download the Android app

Version 63 added Easy Chess, Right Train, the coloured World alert map, the Disasters tab, the timer pictures and new animals. Version 62 redrew the Fantasy theme and added the calculator to Picture Algebra. Version 61 added the wardrobe, Sudoku, Picture Algebra, better games, weather places you can pin, the matte Smooth theme and the menu in 6 groups.

## How it works

- `index.html` is the whole app in one file.
- `Jed-TemPad.apk` is the Android app, and `survival.pdf` the survival manual.
- `sw.js` keeps the newest page, so the site also opens without the internet.
- GitHub Actions collect prices, events, translated headlines, dengue clusters and anime events on a timer. GitHub sometimes runs these late.
- Your tasks, notes, cards and wardrobe photos stay on your own device.

Some functions, such as the card reader, the infrared remote and rain alerts while the app is closed, need the Android app.

Country outlines: Natural Earth (public domain).

## Please note

It is made for Singapore, and many parts work worldwide. Live information can be late or wrong, so check official sources for anything important.

## Credits

Letters, all under the [SIL Open Font License 1.1](https://openfontlicense.org), cut down to the characters the app needs:

- Almendra, Copyright (c) 2011-2012, Ana Sanfelippo
- Cinzel, Copyright 2020 The Cinzel Project Authors
- VT323, Copyright 2011, The VT323 Project Authors
- Jersey 15, Copyright 2023 The Soft Type Project Authors

The AI runs with [wllama](https://github.com/ngxson/wllama) (MIT). The models are downloaded from Hugging Face when you ask for them: Qwen3.5 (Apache 2.0) and LFM2.5 (LFM Open License).

© 2026 Jed Tan. A personal project.
