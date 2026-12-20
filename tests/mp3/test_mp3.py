import os
import unittest
import deprecation

from io import BytesIO
from .. import DATA_D

import eyed3


def testvalidHeader():
    from eyed3.mp3.headers import isValidHeader

    # False sync, the layer is invalid
    assert not isValidHeader(0xffe00000)
    # False sync, bitrate is invalid
    assert not isValidHeader(0xffe20000)
    assert not isValidHeader(0xffe20001)
    assert not isValidHeader(0xffe2000f)
    # False sync, sample rate is invalid
    assert not isValidHeader(0xffe21c34)
    assert not isValidHeader(0xffe21c54)
    # False sync, version is invalid
    assert not isValidHeader(0xffea0000)
    assert not isValidHeader(0xffea0001)
    assert not isValidHeader(0xffeb0001)
    assert not isValidHeader(0xffec0001)


    assert not isValidHeader(0)
    assert not isValidHeader(0xffffffff)
    assert not isValidHeader(0xffe0ffff)
    assert not isValidHeader(0xffe00000)
    assert not isValidHeader(0xfffb0000)

    assert isValidHeader(0xfffb9064)
    assert isValidHeader(0xfffb9074)
    assert isValidHeader(0xfffb900c)
    assert isValidHeader(0xfffb1900)
    assert isValidHeader(0xfffbd204)
    assert isValidHeader(0xfffba040)
    assert isValidHeader(0xfffba004)
    assert isValidHeader(0xfffb83eb)
    assert isValidHeader(0xfffb7050)
    assert isValidHeader(0xfffb32c0)


def testFindHeader():
    from eyed3.mp3.headers import findHeader

    # No header
    buffer = BytesIO(b'\x00' * 1024)
    (offset, header_int, header_bytes) = findHeader(buffer, 0)
    assert header_int is None

    # Valid header
    buffer = BytesIO(b'\x11\x12\x23' * 1024 + b"\xff\xfb\x90\x64" +
                     b"\x00" * 1024)
    (offset, header_int, header_bytes) = findHeader(buffer, 0)
    assert header_int == 0xfffb9064

    # Same thing with a false sync in the mix
    buffer = BytesIO(b'\x11\x12\x23' * 1024 +
                     b"\x11" * 100 +
                     b"\xff\xea\x00\x00" + # false sync
                     b"\x22" * 100 +
                     b"\xff\xe2\x1c\x34" + # false sync
                     b"\xee" * 100 +
                     b"\xff\xfb\x90\x64" +
                     b"\x00" * 1024)
    (offset, header_int, header_bytes) = findHeader(buffer, 0)
    assert header_int == 0xfffb9064


def testVbriHeader(tmp_path):
    import struct

    # MPEG 1 Layer III, 128 kb/s, 44.1 kHz: 417 byte frames
    header = b"\xff\xfb\x90\x00"
    # VBRI starts 32 bytes after the frame header: version 1, 1000 frames
    vbri = (b"VBRI" + struct.pack(">HHH", 1, 0, 75) +
            struct.pack(">II", 417 * 1000, 1000))
    first_frame = (header + b"\x00" * 32 + vbri).ljust(417, b"\x00")
    mp3_file = tmp_path / "vbri.mp3"
    mp3_file.write_bytes(first_frame + (header + b"\x00" * 413) * 9)

    audio_file = eyed3.load(mp3_file)
    assert audio_file.info.vbri_header is not None
    assert audio_file.info.vbri_header.num_frames == 1000
    assert round(audio_file.info.time_secs, 2) == round(1000 * 1152 / 44100, 2)


@unittest.skipIf(not os.path.exists(DATA_D), "test requires data files")
def testBasicVbrMp3():
    audio_file = eyed3.load(os.path.join(DATA_D, "notag-vbr.mp3"))
    assert isinstance(audio_file, eyed3.mp3.Mp3AudioFile)

    assert audio_file.info is not None
    assert round(audio_file.info.time_secs) == 262
    assert audio_file.info.size_bytes == 6272220
    # Variable bit rate, ~191
    assert audio_file.info.bit_rate[0] == True
    assert audio_file.info.bit_rate[1] == 191
    assert audio_file.info.bit_rate_str == "~191 kb/s"

    assert audio_file.info.mode == "Joint stereo"
    assert audio_file.info.sample_freq == 44100

    assert audio_file.info.mp3_header is not None
    assert audio_file.info.mp3_header.version == 1.0
    assert audio_file.info.mp3_header.layer == 3

    assert audio_file.info.xing_header is not None
    assert audio_file.info.lame_tag is not None
    assert audio_file.info.vbri_header is None
    assert audio_file.tag is None


def testHeaderWithCopyrightFlag():
    from eyed3.mp3.headers import headerWithCopyrightFlag

    header = 0xfffb9064
    assert (header >> 3) & 0x1 == 0
    set_header = headerWithCopyrightFlag(header, True)
    assert (set_header >> 3) & 0x1 == 1
    # Only the copyright bit changed.
    assert set_header == (header | 0x08)
    assert headerWithCopyrightFlag(set_header, False) == header


def testSetFirstFrameCopyrightFlag():
    from eyed3.mp3.headers import setFirstFrameCopyrightFlag

    buffer = BytesIO(b"\x11\x12\x23" + b"\xff\xfb\x90\x64" + b"\x00" * 16)
    assert setFirstFrameCopyrightFlag(buffer, True)
    buffer.seek(0)
    data = buffer.read()
    assert data[6] == 0x6c  # 0x64 | 0x08

    assert setFirstFrameCopyrightFlag(buffer, False, start_pos=3)
    buffer.seek(0)
    assert buffer.read()[6] == 0x64

    # No valid header: nothing patched.
    buffer = BytesIO(b"\x00" * 1024)
    assert not setFirstFrameCopyrightFlag(buffer, True)


@deprecation.fail_if_not_removed
def test_compute_time_from_frame_deprecation():
    from eyed3.mp3.headers import compute_time_per_frame

    compute_time_per_frame(None)

