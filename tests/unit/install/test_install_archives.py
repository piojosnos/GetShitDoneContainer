# --------------------------------------------------------------------------------
# Tests of the archive unpack
# --------------------------------------------------------------------------------
# The strip filter must still pass every member through the data filter, so a member
# that would leave the target is refused and nothing is written outside it.
# --------------------------------------------------------------------------------

import io
import tarfile
from pathlib import Path

import pytest

from sbx_install.archives import unpack_archive
from sbx_install.cli import InstallError


# --------------------------------------------------------------------------------

def test_a_member_that_would_leave_the_target_is_refused(tmp_path):
    target_dir1 = tmp_path / "outer1" / "target1"
    target_dir1.mkdir(parents=True)
    escape_archive1 = write_archive(tmp_path / "escape1.tar", "top1/../../escape1", tarfile.REGTYPE)
    link_archive1 = write_archive(tmp_path / "link1.tar", "top1/link1", tarfile.SYMTYPE, "/etc/passwd")

    with pytest.raises(InstallError):
        unpack_archive(escape_archive1, target_dir1, 1)

    with pytest.raises(InstallError):
        unpack_archive(link_archive1, target_dir1, 1)

    assert list(tmp_path.rglob("escape1")) == []
    assert not (target_dir1 / "link1").exists()
    assert not (target_dir1 / "link1").is_symlink()


# --------------------------------------------------------------------------------
# TDL
# --------------------------------------------------------------------------------

def write_archive(archive_file: Path, member_name: str, member_type: bytes, linkname: str = "") -> Path:
    member = tarfile.TarInfo(member_name)
    member.type = member_type
    member.linkname = linkname
    content_bytes = b"escape1\n"

    with tarfile.open(archive_file, "w") as archive:
        if member_type == tarfile.REGTYPE:
            member.size = len(content_bytes)
            archive.addfile(member, io.BytesIO(content_bytes))
        else:
            archive.addfile(member)

    return archive_file
