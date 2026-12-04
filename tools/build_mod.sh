#!/usr/bin/env bash
# Rebuild the full modification from YOUR OWN 16 MB dump.
#
#   tools/build_mod.sh DUMP.BIN OUT_DIR LUCIDE_ICONS_DIR INTER_SEMIBOLD.otf WALL_A.jpg WALL_B.jpg [COVER.png]
#
# Produces OUT_DIR/NEW.BIN (16 MB). Turn it into a flasher card with
#   python3 tools/sdcard/mkcard.py flash boot0_flash.bin OUT_DIR/NEW.BIN flash_card.img
set -euo pipefail
DUMP=$1; OUT=$2; LUCIDE=$3; INTER=$4; WA=$5; WB=$6; COVER=${7:-}
T="$(cd "$(dirname "$0")" && pwd)/python"
mkdir -p "$OUT/orig" "$OUT/new"
python3 "$T/patch_rootfs.py" "$DUMP" --extract "$OUT/orig" > /dev/null
O="$OUT/orig/apps"; N="$OUT/new"

# 1. volume buttons over CarPlay
for f in Link CarPlay; do
  python3 "$T/add_volume_buttons.py" --target "$O/Data/$f.data" --systembar "$O/Data/SystemBar.data" \
    --plus 26,67 --minus 26,353 --out "$N/$f.data"
done
# 2. glass theme (home screen + pull-down panel)
python3 "$T/theme_glass.py" --main "$O/Data/Main.data" --systembar "$O/Data/SystemBar.data" \
  --lucide "$LUCIDE" --inter "$INTER" ${COVER:+--cover "$COVER"} --out "$N/theme"
# 3. (optional) shorten UI labels: see docs/05-ui-resources.md, e.g.
#    python3 "$T/lang_txt.py" "$O/Language/Main.txt" -o "$N/Main.txt" --set 设置 2 Settings
#    and add --put /apps/Language/Main.txt="$N/Main.txt" below.
# 4. UI font
python3 "$T/build_font.py" --orig "$O/Font30_2Bit.vft" --ttf "$INTER" --out "$N/Font30_2Bit.vft"
# 5. pack everything into the free area of ROOTFS
python3 "$T/patch_rootfs.py" "$DUMP" -o "$OUT/NEW.BIN" \
  --put /apps/Data/Link.data="$N/Link.data" \
  --put /apps/Data/CarPlay.data="$N/CarPlay.data" \
  --put /apps/Data/Main.data="$N/theme/Main.data" \
  --put /apps/Data/SystemBar.data="$N/theme/SystemBar.data" \
  --put /apps/WallPaper/0.jpg="$WA" \
  --put /apps/WallPaper/1.JPG="$WB" \
  --alias /apps/WallPaper/2.jpg=/apps/WallPaper/0.jpg \
  --alias /apps/WallPaper/3.jpg=/apps/WallPaper/1.JPG \
  --alias /apps/WallPaper/4.jpg=/apps/WallPaper/0.jpg \
  --put /apps/Font30_2Bit.vft="$N/Font30_2Bit.vft"
