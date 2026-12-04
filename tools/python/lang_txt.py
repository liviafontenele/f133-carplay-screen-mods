#!/usr/bin/env python3
"""Show or edit UI strings in apps/Language/*.txt.

Format: UTF-16 LE with BOM, CRLF line endings, one string per line:
  {<TAB>key<TAB>col2<TAB>col3 ...<TAB>}
The first line ("//...") names the columns in Chinese. Column 1 is the key
(original Chinese string), column 2 English; there are about 30 language
columns. Which column the device uses depends on the language selected in its
settings; run --header to list them.

Examples
  lang_txt.py Main.txt --header
  lang_txt.py Main.txt --find "Setup"
  lang_txt.py Main.txt -o Main.new.txt --set 设置 2 "Settings"      # by key, one column
  lang_txt.py Main.txt -o Main.new.txt --replace 2 "Sound " "Audio"  # substring, whole column
"""
import argparse


def load(path):
    t = open(path, 'rb').read().decode('utf-16')
    return t.split('\r\n')


def save(path, lines):
    open(path, 'wb').write('\r\n'.join(lines).encode('utf-16'))  # Python writes the LE BOM


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('file')
    ap.add_argument('-o', '--out')
    ap.add_argument('--header', action='store_true')
    ap.add_argument('--find')
    ap.add_argument('--set', nargs=3, action='append', default=[], metavar=('KEY', 'COL', 'TEXT'))
    ap.add_argument('--replace', nargs=3, action='append', default=[], metavar=('COL', 'OLD', 'NEW'))
    a = ap.parse_args()
    lines = load(a.file)

    if a.header:
        for i, name in enumerate(lines[0].split('\t')):
            print(i, name)
    if a.find:
        for n, l in enumerate(lines):
            if a.find in l:
                print(n, l.split('\t')[1:3], '...')
    changed = 0
    for key, col, text in a.set:
        for n, l in enumerate(lines):
            f = l.split('\t')
            if len(f) > 2 and f[1] == key:
                f[int(col)] = text
                lines[n] = '\t'.join(f)
                changed += 1
    for col, old, new in a.replace:
        for n, l in enumerate(lines[1:], 1):
            f = l.split('\t')
            if len(f) > int(col) and old in f[int(col)]:
                f[int(col)] = f[int(col)].replace(old, new)
                lines[n] = '\t'.join(f)
                changed += 1
    if a.set or a.replace:
        assert a.out, '--out is required when editing'
        save(a.out, lines)
        print(f'{changed} line(s) changed -> {a.out}')


if __name__ == '__main__':
    main()
