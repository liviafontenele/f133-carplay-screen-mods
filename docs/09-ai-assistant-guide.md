# Working with an AI assistant on this

This project was done in conversations with AI chat assistants that could run
code, while the person handled the cards and the screen. What made it work was
less the model and more the brief and the habits below.

## Give the AI an environment, not only a chat

The AI needs to run Python, compile boot0 and inspect binaries. Use an
assistant that can execute code in a Linux sandbox and read/write files you
upload (or run it locally with a coding agent). You stay the one who writes
cards and plugs them into the screen.

## The brief

Paste something like this at the start and keep it updated. Replace the
values with yours.

```text
Project: modify the firmware UI of a portable CarPlay screen.
Device: <model>, SoC Allwinner F133-B, Melis RTOS, <resolution>,
firmware string <...>, SPI NOR 16 MB (<chip>).

Hard constraints:
- I will not open the device or use a clip/programmer on the flash chip.
- I will not buy hardware. I have a microSD card and a computer.
- Do not suggest contacting the seller. Give me things to test.
- Every test must be reversible. Before anything that writes the flash,
  tell me how to go back.

What exists: <link to this repository>. Read docs/ before proposing anything.
Rules from experience:
- Never modify bytes inside the original MinFS data region. Relocate files to
  the free area and repoint the directory entry.
- Over the CarPlay video, alpha is all-or-nothing.
- Phone Bluetooth off before flashing.

Working style:
- One change per test card. Tell me exactly what to look for on the screen.
- Name every card file with date and content.
- Show me a preview image of any visual change before building the card.
- Mark guesses as guesses. When a test disproves a guess, say so and drop it.
- Keep files small; ROOTFS has about 750 KB free.

Goal right now: <one concrete goal>.
```

## Habits that saved the project

- **Dump first, keep it twice.** Nothing else matters if you lose the original.
- **Report results with evidence.** Send the AI the `STATUS.TXT` content and a photo of the screen after each test. Crop out anything personal before sending (addresses, documents, faces, the car's plate).
- **Ask for bisection, not theories.** When a build failed, splitting the change into small test cards found the real cause in two flashes. The first theory was wrong.
- **Make the AI verify its own output.** Ask it to re-parse every file it writes, compare against the original, and print which flash sectors changed.
- **Push back when something does not match what you saw.** Several fixes came from the person noticing a detail (Bluetooth slower than usual, buttons not translucent, background unchanged) and insisting it be explained.
- **Keep a project folder** with the cards, the dumps, the original `Config.ini` and a short readme of what each card does. Ask the AI to maintain it.

## Things to ask the AI for

- "Parse the dump, list partitions and the MinFS files with their sizes."
- "Export every image of `<file>.data` as PNG with its index and size."
- "Mock up the new screen at 1280x480 using these exported assets, before building anything."
- "Build a flasher card that only changes `<file>`; print the sectors that differ from the last working image."
- "Write down in the project readme what this card does and how to undo it."

## Things to refuse

- Anything that writes outside ROOTFS without a very good reason.
- Flashing a build that the tools did not verify (`patch_rootfs.py` refusing to save is a stop sign).
- Uploading photos with addresses, documents or other people's data.
- Copyrighted wallpapers, logos or photos in anything you publish.
