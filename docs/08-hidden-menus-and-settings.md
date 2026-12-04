# Hidden menus and settings

Tested on the firmware listed in [02-requirements.md](02-requirements.md).
Codes are typed in the keypad that opens from the settings screen (the
"factory settings" / password entry).

| Code | Result |
|---|---|
| `779822` | Factory menu: export and import `Config.ini`, touch-key learning, touch calibration, feature switches |
| `112345` | Debug menu: touch coordinate log, USB mode, screenshot |
| `230762`, `001106` | No effect on this firmware |

`Config.ini` also contains a `logoPassword` value. It uses letters and the
keypad has only digits, so it could not be entered.

## `Config.ini`

Export it from the factory menu to a card or USB stick. On the device it is
stored in the UDISK partition together with `config_checksum.bin`, a 4-byte
little-endian sum of all bytes of `Config.ini` (verified on the factory
file). If a checksum file is needed next to an edited `Config.ini`, compute it
like this:

```bash
python3 -c "import struct,sys; d=open('Config.ini','rb').read(); open('config_checksum.bin','wb').write(struct.pack('<I', sum(d)))"
```

Keys that were tried:

| Key | Effect seen |
|---|---|
| `uiType`, `uiID`, `bToastAsTip`, `bUseUi1Config` | No visible change of the home layout |
| `carplayVideoWidth` | Phone renders narrower, screen stretches it back. Not useful |
| `SCREENKEY` entries | Virtual touch keys. The factory ones sit off screen (negative X). New ones in screen corners did not act as volume keys on top of CarPlay |

The real fix for volume during CarPlay was the firmware overlay in
[06-building-the-mod.md](06-building-the-mod.md).

Always keep the original exported `Config.ini` and import it back after
experiments.
