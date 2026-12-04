# Building the mod

Starting point: a verified 16 MB dump of your own screen (`dump.bin`, see
[03](03-sd-card-dumper-flasher.md)) and the boot0 binaries.

## One command

```bash
pip install -r tools/python/requirements.txt
npm pack lucide-static && tar xzf lucide-static-*.tgz      # gives package/icons/
python3 tools/python/wallpaper.py my_wall_a.png wall_a.jpg
python3 tools/python/wallpaper.py my_wall_b.png wall_b.jpg

tools/build_mod.sh dump.bin build package/icons Inter-SemiBold.otf wall_a.jpg wall_b.jpg [my_cover.png]
python3 tools/sdcard/mkcard.py flash boot0_flash.bin build/NEW.BIN flash_card.img
```

`build_mod.sh` runs the steps below and stops at the first error. The last
step refuses to save if the original MinFS data region would change.

Use wallpapers you made or have the right to use. The ones shipped with phone
operating systems are copyrighted.

## Step by step

### 1. Volume buttons on the CarPlay screen

```bash
for f in Link CarPlay; do
  python3 tools/python/add_volume_buttons.py --target out/apps/Data/$f.data \
     --systembar out/apps/Data/SystemBar.data --plus 26,67 --minus 26,353 --out $f.data
done
```

Patch both files. We did not isolate which one draws the overlay in each
connection mode, and patching both is cheap. Positions are the top-left corner of a 52x50
button; `26,67` and `26,353` centre both buttons at x = 52 inside CarPlay's
left sidebar at 1280x480. Test with your phone's layout (with navigation apps
and the camera open) before settling.

![CarPlay overlay buttons (mockup)](../mockups/png/carplay-buttons.png)

### 2. Home screen and pull-down panel

```bash
python3 tools/python/theme_glass.py --main out/apps/Data/Main.data \
   --systembar out/apps/Data/SystemBar.data --lucide package/icons \
   --inter Inter-SemiBold.otf --cover my_cover.png --out theme/
```

Colours are in the `THEME` dictionary at the top of the script. The PNGs of
every generated asset are written next to the `.data` files so you can review
them before flashing.

![Pull-down panel (mockup)](../mockups/png/pulldown-after.png)

### 3. Labels (optional)

See [05-ui-resources.md](05-ui-resources.md#appslanguagetxt-strings).

### 4. Font

```bash
python3 tools/python/build_font.py --orig out/apps/Font30_2Bit.vft --ttf Inter-SemiBold.otf --out Font30_2Bit.vft
```

### 5. Pack

```bash
python3 tools/python/patch_rootfs.py dump.bin -o NEW.BIN \
  --put /apps/Data/Link.data=Link.data --put /apps/Data/CarPlay.data=CarPlay.data \
  --put /apps/Data/Main.data=theme/Main.data --put /apps/Data/SystemBar.data=theme/SystemBar.data \
  --put /apps/WallPaper/0.jpg=wall_a.jpg --put /apps/WallPaper/1.JPG=wall_b.jpg \
  --alias /apps/WallPaper/2.jpg=/apps/WallPaper/0.jpg \
  --alias /apps/WallPaper/3.jpg=/apps/WallPaper/1.JPG \
  --alias /apps/WallPaper/4.jpg=/apps/WallPaper/0.jpg \
  --put /apps/Font30_2Bit.vft=Font30_2Bit.vft
```

## Flash in small steps

Do not flash everything at once the first time. A good order:

1. Only the volume buttons. Check CarPlay.
2. Add the theme. Check the home screen and the pull-down.
3. Add wallpapers. Check the settings wallpaper picker.
4. Add the font. Check every screen you use for clipped text.

Keep every `NEW.BIN` that worked. If a step fails to boot, flash the previous
one: the flasher card does not need a working firmware.

## Checklist before each flash

- [ ] The phone's Bluetooth is **off** (see [07](07-lessons-learned.md)).
- [ ] `patch_rootfs.py` printed `saved` (no "refusing to save").
- [ ] Only ROOTFS differs: `cmp -l dump.bin NEW.BIN | awk '{print $1}'` shows offsets between 2031617 and 16646144 only.
- [ ] You still have the factory dump and the last working image.
