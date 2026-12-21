#!/usr/bin/env python3
"""Append a 'tokenizer/chat_template.jinja' section (no-pit v9) to a .basalt pack.

Usage:
    python3 v9/patch-basalt-template.py --pack /path/to/Qwen3.8-FN-NVFP4-DQ8.basalt
    python3 v9/patch-basalt-template.py --pack <pack> --template <other.jinja>

Layout: 64 KiB header (magic BASALTMF, version, n_sections, file_bytes), then
SectionEntry[128] (name[64], offset, bytes, sha256[32], reserved[16]); data
starts at 2 MiB-aligned offsets. ModelFile builds sections as a dict, so a
LATER duplicate name wins. Only the header is rewritten and the template
(~32 KB) is appended; the weights are untouched.

Backups: <pack>.hdr-bak and <pack>.size-bak. If they already exist they are
kept (they stay the pre-first-patch originals), so rollback always returns to
the untouched pack.
"""
import argparse
import hashlib
import os
import struct
import sys

ALIGN = 2 << 20
HEADER_BYTES = 64 << 10
MAGIC = b'BASALTMF'
SECTION_NAME = b'tokenizer/chat_template.jinja'


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--pack', required=True, help='path to the .basalt pack')
    ap.add_argument('--template', default=os.path.join(here, 'chat_template.jinja'),
                    help='Jinja template to embed (default: v9/chat_template.jinja)')
    args = ap.parse_args()

    pack = os.path.abspath(args.pack)
    template = os.path.abspath(args.template)
    if not os.path.isfile(pack):
        sys.exit('ERROR: pack not found: %s' % pack)
    if not os.path.isfile(template):
        sys.exit('ERROR: template not found: %s' % template)

    tpl = open(template, 'rb').read()
    first_line = tpl.splitlines()[0].decode('utf-8', 'replace') if tpl else ''
    if 'strict-v9' not in first_line:
        print('WARNING: template watermark is not strict-v9: %r' % first_line[:100], file=sys.stderr)

    size0 = os.path.getsize(pack)
    with open(pack, 'r+b') as f:
        head = bytearray(f.read(HEADER_BYTES))
        if len(head) != HEADER_BYTES:
            sys.exit('ERROR: pack shorter than 64 KiB header: %s' % pack)
        magic, version, n, file_bytes = struct.unpack_from('<8sIIQ', head, 0)
        if magic != MAGIC:
            sys.exit('ERROR: not a .basalt pack (magic=%r)' % magic)
        if version != 2:
            sys.exit('ERROR: unsupported pack header version %d' % version)
        if file_bytes != size0:
            sys.exit('ERROR: header file_bytes=%d but file size=%d (truncated or modified pack?)' % (file_bytes, size0))
        if 64 + (n + 1) * 128 > HEADER_BYTES:
            sys.exit('ERROR: no room for another section entry (n=%d)' % n)

        # Keep the first-run originals; never overwrite an existing rollback pair.
        bak = pack + '.hdr-bak'
        size_bak = pack + '.size-bak'
        if not (os.path.exists(bak) and os.path.exists(size_bak)):
            open(bak, 'wb').write(bytes(head))
            open(size_bak, 'w').write(str(size0))
        else:
            print('NOTE: keeping existing %s and %s' % (os.path.basename(bak), os.path.basename(size_bak)))

        old = None
        for i in range(n):
            name, off, sz, _dig = struct.unpack_from('<64sQQ32s', head, 64 + i * 128)
            if name.rstrip(b'\0') == SECTION_NAME:
                old = (off, sz)
        new_off = (max(size0, ALIGN - 1) // ALIGN + 1) * ALIGN
        digest = hashlib.sha256(tpl).digest()

        f.seek(new_off)
        f.write(tpl)
        new_size = max(size0, new_off + len(tpl))
        f.truncate(new_size)

        struct.pack_into('<64sQQ32s', head, 64 + n * 128,
                         SECTION_NAME.ljust(64, b'\0'), new_off, len(tpl), digest)
        struct.pack_into('<8sIIQ', head, 0, MAGIC, 2, n + 1, new_size)
        f.seek(0)
        f.write(head)

    print('PATCH_OK old=%s new_off=%d bytes=%d total=%d' % (old, new_off, len(tpl), new_size))


if __name__ == '__main__':
    main()
