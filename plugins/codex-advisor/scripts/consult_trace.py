"""Read native inference requests from file-based and sharded rollout traces."""

import ctypes as c
from ctypes.util import find_library
from functools import cache, lru_cache
import json
import os
from pathlib import Path
import shutil
from struct import Struct

from consult_context import Failure, require


RECORD_HEADER = Struct('<HQ')
WINDOW_LOG = 23  # Codex trace shards use an 8 MiB compression window.
ZSTD_WINDOW_LOG_MAX = 100  # ZSTD_d_windowLogMax


class Buffer(c.Structure):
    _fields_ = [('data', c.c_void_p), ('size', c.c_size_t), ('position', c.c_size_t)]


def zstd_path():
    if os.name != 'nt':
        return find_library('zstd')
    shell = shutil.which('sh.exe')
    if shell is not None:
        directory = Path(shell).resolve().parent
        for root in (directory.parent, directory.parent.parent):
            for platform in ('mingw64', 'clangarm64', 'mingw32'):
                library = root / platform / 'bin/libzstd.dll'
                if library.is_file():
                    return str(library)
    return None


@cache
def zstd():
    path = zstd_path()
    require(path is not None, 'trace', 'Zstandard is unavailable for native inference request verification.')
    try:
        library = c.CDLL(path)
        library.ZSTD_createDStream.argtypes = []
        library.ZSTD_createDStream.restype = c.c_void_p
        library.ZSTD_freeDStream.argtypes = [c.c_void_p]
        library.ZSTD_freeDStream.restype = c.c_size_t
        library.ZSTD_DCtx_setParameter.argtypes = [c.c_void_p, c.c_int, c.c_int]
        library.ZSTD_DCtx_setParameter.restype = c.c_size_t
        library.ZSTD_decompressStream.argtypes = [c.c_void_p, c.POINTER(Buffer), c.POINTER(Buffer)]
        library.ZSTD_decompressStream.restype = c.c_size_t
        library.ZSTD_isError.argtypes = [c.c_size_t]
        library.ZSTD_isError.restype = c.c_uint
    except (AttributeError, OSError):
        raise Failure('trace', 'Zstandard is unavailable for native inference request verification.') from None
    return library


def decompress_shard(compressed):
    library = zstd()
    decoder = library.ZSTD_createDStream()
    require(decoder, 'trace', 'Could not initialize native trace decompression.')
    try:
        status = library.ZSTD_DCtx_setParameter(decoder, ZSTD_WINDOW_LOG_MAX, WINDOW_LOG)
        require(not library.ZSTD_isError(status), 'trace', 'Could not set the native trace compression window.')
        source = c.c_char_p(compressed)
        target = c.create_string_buffer(128 * 1024)
        input_buffer = Buffer(c.cast(source, c.c_void_p), len(compressed), 0)
        data = bytearray()
        while True:
            output = Buffer(c.addressof(target), len(target), 0)
            status = library.ZSTD_decompressStream(decoder, c.byref(output), c.byref(input_buffer))
            require(not library.ZSTD_isError(status), 'trace', 'Invalid compressed native trace shard.')
            data.extend(target[:output.position])
            if status == 0:
                require(input_buffer.position == input_buffer.size, 'trace', 'Unexpected data after native trace shard.')
                return data, True
            if input_buffer.position == input_buffer.size and output.position < output.size:
                # Native server cleanup can leave the frame open after flushing complete records.
                return data, False
    finally:
        library.ZSTD_freeDStream(decoder)


def payload_file(root, path):
    path = path.resolve()
    require(path.is_relative_to(root.resolve()) and path.is_file(),
            'trace', 'Actual inference request payload is unavailable.')
    return path


def read_shard(root, directory, number):
    path = payload_file(root, directory / 'payloads' / f'{number:06}.zst')
    data, sealed = decompress_shard(path.read_bytes())
    records = {}
    offset = 0
    while offset + RECORD_HEADER.size <= len(data):
        id_size, body_size = RECORD_HEADER.unpack_from(data, offset)
        begin = offset + RECORD_HEADER.size
        body = begin + id_size
        end = body + body_size
        if end > len(data):
            break
        record_id = data[begin:body].decode('utf-8')
        require(record_id and record_id not in records, 'trace', 'Invalid record ID in native trace shard.')
        records[record_id] = (body, end)
        offset = end
    require(not sealed or offset == len(data), 'trace', 'Incomplete record in sealed native trace shard.')
    return data, records


def sharded_body(shards, directory, reference):
    require(isinstance(reference, dict), 'trace', 'Invalid native trace payload reference.')
    require(reference.get('capture', {'status': 'complete'}) == {'status': 'complete'},
            'trace', 'Actual inference request capture is incomplete.')
    number, record_id = reference.get('shard'), reference.get('raw_payload_id')
    require(type(number) is int and 0 < number < 2**64 and isinstance(record_id, str) and record_id,
            'trace', 'Invalid native trace payload reference.')
    data, records = shards(directory, number)
    require(record_id in records, 'trace', 'Actual inference request record is unavailable in native trace shard.')
    begin, end = records[record_id]
    body = data[begin:end]
    parts = reference.get('parts', [])
    require(isinstance(parts, list), 'trace', 'Invalid native trace payload parts.')
    if not parts:
        return body
    fragments = json.loads(body.decode('utf-8'))
    require(isinstance(fragments, list) and len(fragments) == len(parts) + 1
            and all(isinstance(fragment, str) for fragment in fragments),
            'trace', 'Invalid native trace payload fragments.')
    assembled = bytearray(fragments[0].encode('utf-8'))
    for part, suffix in zip(parts, fragments[1:]):
        assembled.extend(sharded_body(shards, directory, part))
        assembled.extend(suffix.encode('utf-8'))
    return assembled


class RequestReader:
    def __init__(self, root):
        self.root = root

        @lru_cache(maxsize=2)
        def shards(directory, number):
            return read_shard(root, directory, number)

        self.shards = shards

    def read(self, directory, reference):
        require(isinstance(reference, dict), 'trace', 'Invalid native inference request reference.')
        try:
            if 'shard' in reference or 'capture' in reference or 'parts' in reference:
                require('path' not in reference and reference.get('kind') == {'type': 'inference_request'},
                        'trace', 'Invalid sharded native inference request reference.')
                body = sharded_body(self.shards, directory, reference)
            else:
                relative = reference.get('path')
                require(isinstance(relative, str), 'trace', 'Actual inference request path is missing.')
                path = payload_file(self.root, directory / relative)
                body = path.read_bytes()
            request = json.loads(body.decode('utf-8'))
        except (OSError, ValueError, RecursionError):
            raise Failure('trace', 'Actual inference request payload could not be read.') from None
        require(isinstance(request, dict), 'trace', 'Actual inference request payload is not a JSON object.')
        return request
