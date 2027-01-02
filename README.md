# [WIP] A.R.C.H.I.E.

> **Work in progress.** This is an early alpha for testers. Expect bugs, and keep your own saves.
> **Spoilers:** the source files and the German manual contain his whole story and parts of the game's.

**Download:** `ARCHIE-Setup.zip` under [Releases](../../releases). Take that file, not the green "Code" button.

An AI companion for Cyberpunk 2077. A.R.C.H.I.E. talks with you, reads shards aloud, comments on fights and jobs, and slowly recovers his memories as your story moves on. He assists and comments, he does not change gameplay values.

He understands English and German and always answers in English. He runs on your CPU, so your graphics card stays free for the game.

German manual with all settings: [core/ANLEITUNG.md](core/ANLEITUNG.md)

## You need

- Cyberpunk 2077, patch 2.51 or 2.5. The setup recognises which one you have. (2.51 is new and has not been tested much yet.)
- Windows 10 or 11, 64-bit, and an internet connection
- 3 GB of free disk space: about 1.2 GB in A.R.C.H.I.E.'s folder, plus about 1 GB for his voice and speech recognition in `.cache\huggingface` in your user folder
- About 1.2 GB of free memory (RAM) for the speech recognition while you play
- A free Google account for your own Gemini key
- A microphone to talk to him

Mods, each from its author's page on Nexus Mods (free account needed). The setup shows you what is missing and opens the right page:

| Mod | Game 2.51 | Game 2.5 | |
|---|---|---|---|
| [RED4ext](https://www.nexusmods.com/cyberpunk2077/mods/2380) | 1.32.3 | 1.31.1 | required |
| [redscript](https://www.nexusmods.com/cyberpunk2077/mods/1511) | 0.5.32 | 0.5.32 | required |
| [Cyber Engine Tweaks](https://www.nexusmods.com/cyberpunk2077/mods/107) | 1.40.0 (at least 1.39.2) | 1.38.1 | required |
| [DeepBide-RedSocket](https://www.nexusmods.com/cyberpunk2077/mods/39980) | 0.5.3 | 0.5.2 | required, for health, fights and districts |
| [DeepBide-Telemetry](https://www.nexusmods.com/cyberpunk2077/mods/39990) | 2.0.0 | 1.2.0 | required, for health, fights and districts |
| [ArchiveXL](https://www.nexusmods.com/cyberpunk2077/mods/4198) | 1.29.5 | 1.28.13 | recommended, for his own quests and phone messages. Without it he simply wakes up after "Playing for Time" |
| [Mod Settings](https://www.nexusmods.com/cyberpunk2077/mods/4885) | 0.2.39 | 0.2.38 | recommended, for keys, volume and comments in the game's menu |

**REDmod**, the free DLC, is not needed. If it is off, leave it off. If it is on, you can leave it on: according to redscript's mod page the two get along once RED4ext is installed. A.R.C.H.I.E. together with REDmod has not been tested yet.

If you like these mods, their pages are also the place to support their authors.

## Install

You need no experience with mods, and no administrator rights. Only if Microsoft's Visual C++ is missing on your PC, Windows asks for your permission when you install it.

1. Extract the download anywhere and double-click `SETUP.bat`. If Python is missing, it offers to install it. Then a window opens.
2. **Step 1:** choose all of A.R.C.H.I.E. or only the route for completionists. The setup finds your game by itself and suggests a permanent folder, `C:\Games\ARCHIE`.
3. **Step 2:** a checklist shows which mods are missing. For each one: "Open page", "Manual download", then put the ZIP file into the folder "Mod-Downloads" (there is a button for it). Do not extract it. The list updates by itself, and what you already have is ticked off.
4. **Step 3:** click "Get a key" and paste your free Gemini key (not needed for the route), pick your microphone, then click "Install". The setup puts the mods into the game, downloads his voice, and A.R.C.H.I.E. greets you. Now you can delete the download.
5. Start the game. A.R.C.H.I.E. starts and ends with it.

**With Vortex or Mod Organizer 2** the setup only checks and installs no mods. It just switches DeepBide-Telemetry on, which is off by default. Install what is missing with your mod manager, also his own mod `Archie_v0.81a.zip` ("Show file" marks it for you). If your mod manager still lists an older one, such as `ARCHIE_CYBERVISION_MO2`, remove it there.

**Only for completionists:** no Gemini key and no AI service. The game's menu then shows nothing but the keys, the volume and the checklist. To switch, run `SETUP.bat` again. For a save in which his quests have already begun, better keep the full version and set the route to "Only the route" in Mod Settings.

**Keep the folder you installed to.** A.R.C.H.I.E. runs from it. If you delete it, he is gone, along with his diary and your settings.

You can run `SETUP.bat` again at any time, it keeps what already works.

**Update:** run `SETUP.bat` from the new download and click "Update". Your settings and his diary stay. Files you changed yourself, such as his memories, are saved in the `backup` folder first.

**Moved the folder later?** Run `SETUP.bat` once in the new place. Your settings stay, and the game finds him again.

**Uninstall:** run `SETUP.bat` in A.R.C.H.I.E.'s folder and click "Uninstall". You choose whether to keep his diary and your settings. The other mods stay unless you tick them. With a mod manager, remove his mod there. It is not tested yet whether a save with his quests loads properly without him, so keep a save from before.

## His quests

With ArchiveXL, A.R.C.H.I.E. comes with 14 quests of his own, one for each of his memories.

- **The Sound of Silence** starts at the landfill with an error on screen. Then something unknown writes to your phone. Answer it, help it along, and sleep after the last message. Only then does he have a voice. Until then he stays silent.
- **The other 13** follow one at a time. Each one completes when you finish the main job that brings that memory back, and the next one opens. If a later memory comes back first, its quest completes right away and is skipped when its turn comes.
- **Besides these** he has a small wish of his own. It turns up somewhere in Night City, unlocks nothing and waits for you as long as you like.
- **Saves past "Playing for Time":** he is awake as before and "The Sound of Silence" is left out. Memories you already have are ticked off without a message.

Without ArchiveXL he wakes up after the main job "Playing for Time". To have him awake earlier, see "Unlock from the start". The quests are kept in your save. What happens to a save when you remove the mod in the middle of a quest is not tested, so keep an older save.

## Keys

| Key | What it does |
|---|---|
| Hold Numpad 0 | Talk |
| Numpad decimal key | Stop the answer |
| Pause | Pause or continue |
| Numpad - | The last shard you opened: a summary in his own words. Press again and he reads all of it aloud. The stop key ends it. If he has just offered you his thoughts on a talk with Johnny, this key lets him tell them |
| Numpad + | Next step for completionists (only if switched on, see below) |
| Numpad * | Checklist in the browser (only if switched on, see below) |

The setup does not ask about keys. To change them, use one of these:

- **In the game**, with the optional mod Mod Settings: Mod Settings > A.R.C.H.I.E. > Keys. There it is one key per action, without combinations. Gamepad buttons do not work.
- **Without that mod**, or for combinations: double-click `KEYS.bat` in A.R.C.H.I.E.'s folder and press the keys you want. Mouse buttons work too. The change applies at once, even while the game is running.

The most recent change counts. The menu does not show what you chose with `KEYS.bat`.

## Subtitles

What he says appears in the game's own subtitles, in time with his voice. They follow the game's settings: if you play with subtitles for dialogue, you see his too, in the same size and with the same background. There is no extra switch.

**German:** set Settings > Language > Subtitles to Deutsch and he still speaks English, but his subtitles are German. His quests, phone messages and journal entries follow Settings > Language > Interface. With any other language they are English. His free answers are translated by Gemini in the same request, so this costs no extra quota. His page in Mod Settings follows Interface too. Not translated: the wording of shards he reads aloud.

## Volume and comments

He talks too much, or not enough? With the optional mod Mod Settings, open Mod Settings > A.R.C.H.I.E. in the game:

- **Voice:** volume from 0 to 150 %
- **Comments:** all comments on or off, the pause between them, and how often he speaks up: Off, Rarely, Normal or Always for the health warning, fights, jobs, and special finds. Districts and vehicles are simply on or off. The game shows what each level means beside the row. Seconds for every single kind can be set in `reactions.json`

While you follow a main or side job he keeps to the essentials, so that the story can speak for itself: no remarks on fights and the end of the job. Gigs, cyberpsychos and scanner jobs are not affected. To hear everything, set `"quiet_story_jobs": false` in `reactions.json`.

He never talks about a shard on his own, except about the evidence of a scanner job you just finished. Ask for it with the key, or by voice: "Summarise the last shard" or "Read that shard to me". Open another shard while he is still talking about one, and he adds it at the end. A summary takes one Gemini request, reading aloud takes none.

He tells you about each of the large districts (Watson, Heywood, Pacifica and so on) and each vehicle of your own only once, the first time, and never again in that playthrough. For everything else just ask, wherever you are: "What can you tell me about Kabuki?" or "What do you know about this car?"

He reports on a fight only if there were six opponents or more. To change that, set `report_min_down` in `reactions.json`.

Changes apply after a few seconds, without a restart. Without Mod Settings, edit `volume` in `config.json` and the values in `reactions.json`. The menu does not show changes made in those files.

He makes no remarks between the end of "The Beast in Me: The Big Race" and the end of "The Beast in Me", so that he does not talk over the scenes. He still answers you. This works with English and German job names; to switch it off, set `"quiet_scenes": false` in `reactions.json`.

In Johnny's memories ("Never Fade Away") he is not there at all: no remarks, no health warning, no answers.

After you load a save he greets you, once per start, unless you land in the middle of a scene, a talk, a call or a fight. That is also your sign that he works. To switch it off, set `"welcome_back": false` in `reactions.json`.

## For completionists

Off by default, because it contains spoilers. In Mod Settings > A.R.C.H.I.E. > Completionist > "Route for completionists" you choose:

- **Off**
- **Together with A.R.C.H.I.E.**
- **Only the route:** nothing else about A.R.C.H.I.E. exists, so no comments, quests, memories or answers, and no requests to Gemini. It works from the start of the game. You can switch back at any time.

It works from the first minute of a new game, long before A.R.C.H.I.E. himself awakens. Then one key does what fits the moment, by default Numpad +. You can also hold the talk key and say "Completionist".

- **Out in the city** it recommends the next step of a route that keeps you from locking yourself out of jobs. In between it leaves you free to do gigs, NCPD scanners and side jobs, and names the open jobs you had better leave alone for now. Press again within 20 seconds for another suggestion.
- **In a conversation** it tells you which answer to choose or to avoid. It covers the conversations in about 30 jobs in which an answer can cost you a later job or a reward. For all others it says that it does not know. The answers are recognised by their text, so the game's texts have to be in English or German for this.

It stays silent in a fight and in Johnny's memories. The route and the answers are in `completionist.json`.

### The checklist in your browser

A page with every job, gig, cyberpsycho and vehicle, what is done and what is still to do, and a small counter for the NCPD scanners. A.R.C.H.I.E. reads it from your newest save, so each time the game saves, the page updates by itself after a few seconds. It is off by default, because it contains spoilers. Mod Settings > A.R.C.H.I.E. > Completionist > "Checklist" > "With the key". Then Numpad * opens it in your browser.

It works without the route, without a Gemini key and from the start of the game. Gigs are sorted by fixer. For jobs you are on it shows hints, for example before you can lock yourself out of something. The page is only reachable from your own PC (`http://127.0.0.1:8765/`), needs no internet, and your saves are only read, never changed. It reads saves of game version 2.5 and 2.51. Its language follows the game's subtitles, the names of jobs are always English. Without Mod Settings, set `"checklist"` in `config.json` to `"key"`.

**If you miss something:** with the checklist switched on, every new save is checked. If you have locked yourself out of a job, the page shows a red box with the last save from before it, and A.R.C.H.I.E. says so once in a quiet moment. If a job you are on leads straight into one that closes another, a box "Do it now" and a spoken line come while you can still turn back. A yellow box means "worth checking": a job that should have followed has not turned up, or the guides disagree. The game overwrites its autosaves, so he keeps copies of the saves that matter in his own folder `save-copies` (about 2 MB each, old ones are removed). To use one, put its whole folder into `Saved Games\CD Projekt Red\Cyberpunk 2077` and load it. The rules come from guides and do not cover every choice in the game, so keep saves of your own at big decisions.

If the game runs in exclusive fullscreen, opening the browser may minimise it. Borderless window avoids that.

## Unlock from the start

Normally he grows with your story. To enjoy him in full right away, or just to try him out, open Mod Settings > A.R.C.H.I.E. > Unlock from the start. All three switches are off by default:

- **Story Progress:** he is awake from the very beginning instead of after "Playing for Time"
- **Tech Progress:** all his functions at once, whatever the tier of your operating system
- **Memories:** he remembers his whole past at once (contains spoilers)

They work independently, but before "Playing for Time" the other two only show once Story Progress is on. Switch one off again and that part follows your progress as before. They apply to every save you load. Without Mod Settings, set `activation` to `manual`, `tier_source` to `fixed` and `memory_source` to `all` in `progression.json`.

## Privacy

- Your questions, as text, and some game state (for example location, health, current job) go to Google Gemini. Once he can hear Johnny (from the job "Tapeworm" on) this includes the subtitles of V's longer conversations with Johnny (switch: Mod Settings > A.R.C.H.I.E. > Comments > "Thoughts on Johnny"). Depending on your region and plan, Google may use them to improve its products, see the terms of the Gemini API.
- Speech recognition and his voice run on your PC. Recordings of your voice are not sent anywhere.
- Your key is stored in `config.json`. Never share that file.

## If something does not work

- Run `SETUP.bat` again and read what it reports. Details are in `%LOCALAPPDATA%\ARCHIE\setup.log`.
- The setup window does not open: use `SETUP_CONSOLE.bat` in the folder `files`. It asks the same questions as text.
- He does not start with the game: see `%LOCALAPPDATA%\ARCHIE\launcher.log`.
- Everything else: see the newest file in `logs`.

## Uninstall

Remove the mod in your mod manager, then delete A.R.C.H.I.E.'s folder and `%LOCALAPPDATA%\ARCHIE`. His voice and speech recognition are in `%USERPROFILE%\.cache\huggingface\hub`, in the folders with `pocket-tts`, `parakeet-tdt` and `faster-whisper-base` in their names. Delete them too if no other program uses them. Python can be removed in the Windows settings if nothing else uses it.

## Source

- `core/`: the program that runs beside the game (Python), his story, voice and the setup
- `mod/`: what goes into the game
- `quests/`: the texts and the builder of his quests (`mod/archive/pc/mod/*.archive` are built from it with WolvenKit)
- `tools/build.py`: makes `ARCHIE-Setup.zip` from `core/` and `mod/`

The source of `ArchieLauncher.dll`, which starts him with the game, is `core/launcher-quelltext/ArchieLauncher.c`.

## Credits

- Narrative and technical development supported by AI tools.
- A.R.C.H.I.E.'s voice and his replies in the game are AI-generated.
- Voice output: Pocket TTS by Kyutai (CC BY 4.0). Speech recognition: Parakeet TDT 0.6B v3 by NVIDIA (CC BY 4.0), ONNX version by istupakov, faster-whisper as a fallback. Answers: Google Gemini.
- A.R.C.H.I.E.'s voice was designed with VoiceStudio.
- The lettering "NIGHT CITY" in the checklist was drawn by m4mF.
- His mod talks to the game through the mods listed under "You need". None of them is included here, please get them from their authors.

This is an unofficial fan work and is not approved/endorsed by CD PROJEKT RED. It is free and not for commercial use.

There is no licence yet: you are welcome to download it, play it and read the source, but please do not reuse it or pass on changed versions.

## A personal note from the creator

I'm not a software developer. I'm a CNC programmer with a passion for science fiction, storytelling, and the world CD Projekt Red created.

A.R.C.H.I.E. started with a simple idea: What if V had a personal AI companion that genuinely belonged in Night City?

I didn't have the scripting knowledge to build that vision on my own. AI-assisted development gave me the opportunity to turn it into reality.

But making something work and making something feel right are two very different things.

Countless hours have gone into designing, testing, refining and sometimes completely rebuilding mechanics, dialogue, sound design, narrative progression and the way A.R.C.H.I.E. interacts with the world.

Every feature is measured against one principle:

Enhance the experience, not the player.

My ambition was never to showcase artificial intelligence. It was to create a believable character who enriches the experience of playing Cyberpunk 2077.

The source code will also be made publicly available on GitHub for transparency.

I hope you'll give A.R.C.H.I.E. a chance and judge him by the experience he provides.

See you in Night City.
