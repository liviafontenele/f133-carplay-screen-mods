# Notices

## Trademarks

This project is independent. It is not affiliated with, endorsed or sponsored
by Apple Inc., Allwinner Technology, XMC, or any manufacturer, brand or seller
of portable CarPlay screens. CarPlay and iPhone are trademarks of Apple Inc.,
registered in the U.S. and other countries. Other names are trademarks of their
respective owners and are used only to describe compatibility.

## Not included on purpose

- Vendor firmware, flash dumps and card images built from them.
- Wallpapers that ship with any phone operating system.
- Photos of people, products or places.

The tools regenerate the modified files from a dump of the reader's own device.

## Third-party code and assets

| Item | Where | License |
|---|---|---|
| `uidata.py` from [skyfortress/ekiy-melis-re](https://github.com/skyfortress/ekiy-melis-re) | `tools/python/third_party/` (vendored, unmodified apart from a header line) | MIT, see `LICENSE-ekiy-melis-re` |
| Allwinner brandy-2.0 SPL (boot0), as published in [Gamadril/hz-b500-linux](https://github.com/Gamadril/hz-b500-linux) | `tools/sdcard/spl-ra303.patch` is a patch against it | GPL-2.0+; the patch is GPL-2.0+ too |
| [Lucide](https://lucide.dev) icons | downloaded by the user, rendered into the theme | ISC |
| [Inter](https://github.com/rsms/inter) font | downloaded by the user, used for digits and the UI font | SIL Open Font License 1.1 |

If you redistribute a firmware image that contains glyphs rendered from Inter
or icons from Lucide, keep their license texts with it.

## Prior work that made this possible

- [Gamadril/d1s-melis-tools](https://github.com/Gamadril/d1s-melis-tools): Melis image, MinFS and UI data tools for D1s/F133 head units.
- [Gamadril/hz-b500-linux](https://github.com/Gamadril/hz-b500-linux): SD-booting boot0 and SDK for a sibling F133 head unit.
- [skyfortress/ekiy-melis-re](https://github.com/skyfortress/ekiy-melis-re): UI data format notes and reader/writer.
- [Fabioic/hz-b500-mb-melis-mod](https://github.com/Fabioic/hz-b500-mb-melis-mod), [maioance/8369hd-headunit-mod](https://github.com/maioance/8369hd-headunit-mod), [DavidClawson/headunit-toolkit](https://github.com/DavidClawson/headunit-toolkit): other Melis head-unit modding projects used as references.
