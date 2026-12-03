from tabula_lancador import session


def test_is_live(tmp_path):
    cmdline = tmp_path / "cmdline"
    cmdline.write_text("BOOT_IMAGE=/live/vmlinuz boot=live components quiet splash\n")
    assert session.is_live(cmdline)


def test_is_not_live(tmp_path):
    cmdline = tmp_path / "cmdline"
    cmdline.write_text("BOOT_IMAGE=/boot/vmlinuz root=UUID=1234 ro quiet\n")
    assert not session.is_live(cmdline)


def test_is_not_live_when_unreadable(tmp_path):
    assert not session.is_live(tmp_path / "missing")
