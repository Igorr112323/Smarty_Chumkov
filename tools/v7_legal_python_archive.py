# SPDX-License-Identifier: MIT
"""Alternative Python unpacking of the SAME approved five source volumes.

No URLs, source choice, XML logic, rights decision or resource limit changes.
7z streams use py7zr. Split ZIP streams use Python zipfile with explicit disk
coordinates: py7zr is a 7z reader, not a ZIP reader. No guessed concatenation
of relative ZIP offsets and no mutated archive/source bytes. Unrecognized or
unsupported metadata fails closed with exact private diagnostics.
"""
from bisect import bisect_right
from hashlib import sha256 as sha
import io
import os
from pathlib import Path
import stat
import struct
import zipfile

from tools import v7_legal_transport as original, v7_legal_prepare as p
from tools.protocol_common import sha256, write_json

MAX_DIRECTORY = 160 * 1024 * 1024
_ORIGINAL_JOB = original.source_job
CD = struct.Struct('<4s6H3I5H2I')
END = struct.Struct('<4s4H2IH')


class Volumes(io.RawIOBase):
    def __init__(self, paths):
        super().__init__()
        self.paths = [p.regular(Path(path)) for path in paths]
        self.starts, self.handles, self.size, self.position = [], [], 0, 0
        for path in self.paths:
            self.starts.append(self.size)
            self.size += path.stat().st_size
            self.handles.append(path.open('rb'))
        if not self.size or self.size > original.MAX_VOLUMES_BYTES:
            self.close(); raise ValueError('complete bounded original volume set required')

    def readable(self): return True
    def seekable(self): return True
    def tell(self): return self.position

    def seek(self, offset, whence=0):
        value = offset + (self.position if whence == 1 else self.size if whence == 2 else 0)
        if whence not in (0, 1, 2) or value < 0:
            raise ValueError('valid archive seek required')
        self.position = value
        return value

    def read(self, size=-1):
        size = max(0, self.size-self.position) if size is None or size < 0 else size
        # Metadata reads are bounded; member decompression requests chunks.
        if size > MAX_DIRECTORY:
            raise ValueError('unbounded in-memory archive read forbidden')
        left, chunks = min(size, max(0, self.size-self.position)), []
        while left:
            disk = bisect_right(self.starts, self.position)-1
            until = self.starts[disk+1] if disk+1 < len(self.starts) else self.size
            self.handles[disk].seek(self.position-self.starts[disk])
            block = self.handles[disk].read(min(left, until-self.position))
            if not block: raise ValueError('original archive volume truncated')
            chunks.append(block); self.position += len(block); left -= len(block)
        return b''.join(chunks)

    def close(self):
        for handle in getattr(self, 'handles', []): handle.close()
        super().close()

    def absolute(self, disk, offset):
        if type(disk) is not int or not 0 <= disk < len(self.starts) or type(offset) is not int or offset < 0:
            raise ValueError('explicit existing original ZIP disk coordinate required')
        end = self.starts[disk+1] if disk+1 < len(self.starts) else self.size
        if self.starts[disk]+offset >= end:
            raise ValueError('ZIP offset outside original volume')
        return self.starts[disk]+offset


def extra_zip64(raw, size, compressed, offset, disk):
    values, seen = {}, set()
    while raw:
        if len(raw) < 4: raise ValueError('truncated ZIP extra metadata')
        kind, n = struct.unpack('<HH', raw[:4]); value, raw = raw[4:4+n], raw[4+n:]
        if len(value) != n: raise ValueError('truncated ZIP extra metadata')
        if kind in seen: raise ValueError('ambiguous ZIP extra metadata')
        seen.add(kind)
        if kind == 1:
            for key, sentinel, fmt, current in [('size', 0xffffffff, '<Q', size), ('compressed', 0xffffffff, '<Q', compressed),
                ('offset', 0xffffffff, '<Q', offset), ('disk', 0xffff, '<I', disk)]:
                if current == sentinel:
                    width = struct.calcsize(fmt)
                    if len(value) < width: raise ValueError('truncated ZIP64 disk metadata')
                    values[key], value = struct.unpack(fmt, value[:width])[0], value[width:]
            if value: raise ValueError('unexpected ZIP64 metadata layout')
    return tuple(values.get(k, v) for k, v in [('size', size), ('compressed', compressed), ('offset', offset), ('disk', disk)])


class SplitZip(zipfile.ZipFile):
    """Unchanged stdlib local-header, decompressor and CRC reader; explicit CD IO."""
    def _RealGetContents(self):
        fp = self.fp
        fp.seek(max(0, fp.size-65557)); tail = fp.read(min(fp.size, 65557))
        found = tail.rfind(b'PK\x05\x06')
        if found < 0 or len(tail)-found < END.size: raise ValueError('original ZIP end directory missing')
        signature, disk, cd_disk, on_disk, count, size, offset, comment = END.unpack(tail[found:found+END.size])
        end_position = fp.size-len(tail)+found
        if found+END.size+comment != len(tail): raise ValueError('unambiguous original ZIP ending required')
        self._comment = tail[found+END.size:]
        fp.seek(max(0, end_position-20)); locator = fp.read(20)
        if locator[:4] == b'PK\x06\x07':
            _, end_disk, end_offset, disks = struct.unpack('<4sIQI', locator)
            if disks != len(fp.paths): raise ValueError('all original ZIP64 disks required')
            pos = fp.absolute(end_disk, end_offset); fp.seek(pos); record = fp.read(56)
            if len(record) != 56: raise ValueError('truncated original ZIP64 end record')
            magic, length, made, needed, disk, cd_disk, on_disk, count, size, offset = struct.unpack('<4sQ2H2I4Q', record)
            if magic != b'PK\x06\x06' or length != 44 or pos+56 != end_position-20:
                raise ValueError('unsupported ZIP64 end-record extension or coordinate')
            end_position = pos
        elif 0xffff in (disk, cd_disk, count) or 0xffffffff in (size, offset):
            raise ValueError('ZIP64 sentinels require the original locator')
        if disk != len(fp.paths)-1 or not 0 < count <= p.MAX_XML_FILES+10000 or not 0 < size <= MAX_DIRECTORY:
            raise ValueError('complete bounded original ZIP central directory required')
        self.start_dir = fp.absolute(cd_disk, offset)
        if self.start_dir+size != end_position: raise ValueError('original split ZIP directory coordinate mismatch')
        fp.seek(self.start_dir); raw = io.BytesIO(fp.read(size))
        for _ in range(count):
            block = raw.read(CD.size)
            if len(block) != CD.size: raise ValueError('truncated original ZIP central member')
            magic, made, needed, flags, method, tm, date, crc, compressed, nbytes, nname, nextra, ncomment, disk, ia, ea, offset = CD.unpack(block)
            if magic != b'PK\x01\x02' or needed > 63: raise ValueError('unsupported original ZIP member metadata')
            name_raw, extra, comment_raw = raw.read(nname), raw.read(nextra), raw.read(ncomment)
            if len(name_raw) != nname or len(extra) != nextra or len(comment_raw) != ncomment:
                raise ValueError('truncated ZIP member name/extra/comment')
            name = name_raw.decode('utf-8' if flags & 0x800 else 'cp437')
            if not name or '\x00' in name: raise ValueError('explicit original ZIP member name required')
            directory = name.endswith('/')
            p.policy.safe_path(name[:-1] if directory else name)
            nbytes, compressed, offset, disk = extra_zip64(extra, nbytes, compressed, offset, disk)
            info = zipfile.ZipInfo(name)
            info.create_version, info.create_system = made & 255, made >> 8
            info.extract_version, info.reserved = needed & 255, needed >> 8
            info.flag_bits, info.compress_type, info._raw_time = flags, method, tm
            info.CRC, info.compress_size, info.file_size = crc, compressed, nbytes
            info.volume, info.internal_attr, info.external_attr = disk, ia, ea
            info.extra, info.comment = extra, comment_raw
            info.header_offset = fp.absolute(disk, offset)
            info.date_time = ((date >> 9)+1980, (date >> 5)&15, date&31, tm >> 11, (tm >> 5)&63, (tm&31)*2)
            if info.header_offset >= self.start_dir: raise ValueError('original local header overlaps source directory')
            self.filelist.append(info); self.NameToInfo[name] = info
        if raw.tell() != size: raise ValueError('all exact original central directory bytes accounted required')
        end = self.start_dir
        for info in sorted(self.filelist, key=lambda x: x.header_offset, reverse=True):
            if info.header_offset >= end: raise ValueError('overlapping original ZIP member local headers')
            info._end_offset, end = end, info.header_offset


def volume_paths(archive):
    archive = Path(archive)
    return [archive.with_suffix('.z0'+str(i)) for i in range(1, 5)] + [archive]


def listing(archive):
    paths = volume_paths(archive)
    with Volumes(paths) as stream:
        stream.seek(0); magic = stream.read(6); stream.seek(0)
        write_json(Path(archive).parent.parent / 'alternative-reader-observation.json', {
            'schema': 'v7-legal-alternative-format-observation-before-parse-v1',
            'first_six_archive_bytes_hex': magic.hex(), 'original_volume_order': [path.name for path in paths],
            'observed_original_volume_sha256': {path.name: sha256(path) for path in paths},
            'XML_parsed': False, 'source_bytes_mutated': False, 'CLI_7z_called': False})
        if magic == b'7z\xbc\xaf\x27\x1c':
            import py7zr
            with py7zr.SevenZipFile(stream, mode='r') as packet:
                entries = []
                for info in packet.files:
                    if (info.is_symlink or info.is_junction or info.is_socket
                            or info.st_fmt not in (None, 0, stat.S_IFREG, stat.S_IFDIR) or packet.needs_password()):
                        raise ValueError('linked/device/encrypted original 7z member forbidden')
                    name = info.filename.rstrip('/')
                    p.policy.safe_path(name)
                    entries.append((name, info.uncompressed, info.is_directory))
                kind = 'py7zr_1_0_0_original_7z'
        else:
            with SplitZip(stream, mode='r') as packet:
                entries = []
                for info in packet.infolist():
                    mode = stat.S_IFMT(info.external_attr >> 16)
                    if info.flag_bits & (1 | 64) or mode not in (0, stat.S_IFREG, stat.S_IFDIR):
                        raise ValueError('linked/device/encrypted original ZIP member forbidden')
                    entries.append((info.filename.rstrip('/'), info.file_size, info.is_dir()))
                kind = 'python_stdlib_explicit_split_ZIP_disk_coordinates'
    text = '\n\n'.join(f'Path = {name}\nSize = {size}\nFolder = {"+" if directory else "-"}\nEncrypted = -'
                       for name, size, directory in entries)
    # SAME old resource/path/encryption allowlist, before any XML extraction.
    original.archive_members(text)
    write_json(Path(archive).parent.parent / 'alternative-reader.json', {'schema': 'v7-legal-python-alternative-reader-v1',
        'reader': kind, 'observed_original_volume_sha256': {path.name: sha256(path) for path in paths},
        'source_bytes_mutated': False, 'XML_parsed': False, 'CLI_7z_called': False,
        'upstream_MD5_is_NOT_authentication': True, 'observed_SHA_is_NOT_upstream_signature': True})
    return text


def extract(archive, directory, entries, *, listing_file):
    paths, directory = volume_paths(archive), Path(directory)
    report_path = Path(archive).parent.parent / 'alternative-reader.json'
    report = p.read(report_path)
    if report['observed_original_volume_sha256'] != {path.name: sha256(path) for path in paths}:
        raise ValueError('same original volume SHA required across alternative listing and extraction')
    if directory.exists() or directory.is_symlink() or any(x.is_symlink() for x in directory.parents):
        raise ValueError('fresh regular alternative XML destination required')
    directory.mkdir(parents=True, exist_ok=False)
    Path(listing_file).write_text(''.join(e['path']+'\n' for e in entries), encoding='utf-8')
    hashes = {}
    with Volumes(paths) as stream:
        if report['reader'] == 'py7zr_1_0_0_original_7z':
            import py7zr
            from py7zr.io import Py7zIO, WriterFactory
            limits = {e['path']: e['bytes'] for e in entries}
            class Writer(Py7zIO):
                def __init__(self, target, limit):
                    target.parent.mkdir(parents=True, exist_ok=True)
                    self.handle, self.limit, self.written, self.hash = target.open('x+b'), limit, 0, sha()
                    os.chmod(target, 0o600)
                def write(self, block):
                    if self.handle.tell() != self.written or self.written+len(block) > self.limit:
                        raise ValueError('7z member rewrite or declared-size overflow forbidden')
                    n = self.handle.write(block); self.hash.update(block[:n]); self.written += n
                    return n
                def read(self, size=None):
                    return self.handle.read(-1 if size is None else size)
                def seek(self, offset, whence=0): return self.handle.seek(offset, whence)
                def flush(self): self.handle.flush(); os.fsync(self.handle.fileno())
                def size(self): return self.written
            class Factory(WriterFactory):
                def __init__(self): self.products = {}
                def create(self, filename):
                    rel = Path(filename).relative_to(directory.absolute()).as_posix()
                    if rel not in limits or rel in self.products:
                        raise ValueError('only exact prevalidated original 7z XML targets permitted')
                    product = Writer(directory / rel, limits[rel]); self.products[rel] = product
                    return product
            factory = Factory()
            try:
                with py7zr.SevenZipFile(stream, mode='r') as packet:
                    packet.extract(path=directory, targets=list(limits), recursive=False, factory=factory)
                if set(factory.products) != set(limits): raise ValueError('all original 7z XML members required')
                for name, product in factory.products.items():
                    product.flush()
                    if product.written != limits[name]: raise ValueError('7z member truncated')
                    hashes[name] = product.hash.hexdigest()
            finally:
                for product in factory.products.values(): product.handle.close()
        else:
            with SplitZip(stream, mode='r') as packet:
                for entry in entries:
                    target = directory / entry['path']; target.parent.mkdir(parents=True, exist_ok=True)
                    h, size = sha(), 0
                    with packet.open(entry['path']) as source, target.open('xb') as destination:
                        os.chmod(target, 0o600)
                        while block := source.read(original.CHUNK):
                            size += len(block)
                            if size > entry['bytes']: raise ValueError('source XML exceeded original declared size')
                            h.update(block); destination.write(block)
                        destination.flush(); os.fsync(destination.fileno())
                    if size != entry['bytes']: raise ValueError('alternative source XML truncated')
                    hashes[entry['path']] = h.hexdigest()
    actual = {f.relative_to(directory).as_posix() for f in directory.rglob('*') if not f.is_dir() or f.is_symlink()}
    if actual != {e['path'] for e in entries}: raise ValueError('only original prevalidated XML files may be extracted')
    for entry in entries:
        target = p.regular(directory / entry['path'])
        if target.stat().st_size != entry['bytes'] or sha256(target) != hashes[entry['path']]:
            raise ValueError('same-content SHA failed from archive stream to original XML output')
    report.update(XML_member_content_sha256=hashes, XML_files=len(entries), all_member_output_SHA_checks_pass=True,
                  source_bytes_mutated=False, XML_parsed=False)
    write_json(report_path, report)


def source_job(**kwargs):
    """Use the old intake/metadata/manifest-last/rights machinery without edits."""
    return _ORIGINAL_JOB(**kwargs, extract=extract, list_archive=listing)
