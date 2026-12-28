# Jed TemPad

Jed TemPad turns a phone or an old tablet into a smart display for your room. It puts the things you check every day in one place, so you do not need many apps or websites.

**Open it:** https://n30nova.github.io/jed-tempad/

Current version: 63 (28 December 2026)

## What it does

- **At a glance:** clock, weather for any place you pin, rain alerts, haze and news
- **Travel:** bus times, MRT trip planner with a get-off alarm, live traffic, road cameras, planes and satellites, and a finder for toilets and shelters
- **Daily:** tasks with reminders and pictures, a timer with a sand clock, bubble tea and other pictures, calendar, notes, birthdays, sleep tracker
- **Wardrobe:** photos of your clothes, outfits that suit the weather, a week planner and laundry
- **News:** headlines you can listen to, disasters in a tab of their own, markets, events, courses, deals, robotics and anime
- **Games:** Night Racer, Power Grid, Bug Squash, Bomb timer, Sudoku, Picture Algebra, Easy Chess and Right Train (Japanese station signs). All of them work without the internet
- **Tools:** calculator, live translation, big text and hand signs, packing list, network test, radio and more
- **Safety:** Singapore emergency numbers and world alerts

It has 6 themes (Control room, Portal lab, Field guide, Bunker terminal, Smooth and Fantasy) and 11 languages.

## New in version 63

- Fixed: the opening animation in Smooth and Fantasy jumped to a corner on sharp phone screens. Both themes have a new, lighter opening
- Easy Chess: 12 short lessons, three board sizes, five levels, two players
- Right Train: read real Japanese station signs, pick the platform and the train
- World alert map: every country has a colour, marks are bigger and join together, pinch to zoom, tap a country
- News has a Disasters tab, sorted by danger
- Timer page with five pictures and a choice of sounds, or your own sound
- New hand-drawn animals, and a dark outline round the clock digits

Version 62 redrew the Fantasy theme and added the calculator to Picture Algebra. Version 61 added the wardrobe, Sudoku, Picture Algebra, better games, weather places you can pin, the matte Smooth theme and the menu in 6 groups.

## How it works

- `index.html` is the whole app in one file.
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

© 2026 Jed Tan. A personal project.
