"""The volume keys' wpctl calls, without a sound server: a fake wpctl on PATH."""

import os
import stat

import pytest
from tabula_lancador import volume
from tabula_lancador.volume import Level


@pytest.mark.parametrize(
    "output, level",
    [
        ("Volume: 0.45\n", Level(45, False)),
        ("Volume: 0.50 [MUTED]\n", Level(50, True)),
        ("Volume: 1.00\n", Level(100, False)),
        ("Volume: 0.00\n", Level(0, False)),
        ("Volume: 1.30\n", Level(130, False)),
        ("Volume: 0.33\n", Level(33, False)),
        ("", None),
        ("Node '9999' not found\n", None),
        ("Translate ID error: '@DEFAULT_AUDIO_SINK@' is not a valid ID\n", None),
    ],
)
def test_parse(output, level):
    assert volume.parse(output) == level


def test_commands_never_go_above_100_percent():
    for action in ("up", "down"):
        volume_calls = [c for c in volume.commands(action) if c[1] == "set-volume"]
        assert volume_calls and all(c[2:4] == ["-l", "1.0"] for c in volume_calls)
    assert volume.commands("up")[-1][-1] == "5%+"
    assert volume.commands("down")[-1][-1] == "5%-"


def test_up_turns_the_sound_back_on_first():
    assert volume.commands("up")[0] == ["wpctl", "set-mute", "@DEFAULT_AUDIO_SINK@", "0"]
    assert volume.commands("mute") == [["wpctl", "set-mute", "@DEFAULT_AUDIO_SINK@", "toggle"]]
    with pytest.raises(ValueError):
        volume.commands("louder")


@pytest.fixture
def fake_wpctl(tmp_path, monkeypatch):
    """A wpctl that logs its arguments and prints the volume in $tmp/volume."""
    log = tmp_path / "log"
    state = tmp_path / "volume"
    state.write_text("Volume: 0.45\n")
    script = tmp_path / "wpctl"
    script.write_text(
        "#!/bin/sh\n"
        f'echo "$*" >> {log}\n'
        f"[ -e {tmp_path}/falhar ] && exit 1\n"
        f'[ "$1" = get-volume ] && cat {state}\n'
        "exit 0\n"
    )
    script.chmod(script.stat().st_mode | stat.S_IXUSR)
    monkeypatch.setenv("PATH", f"{tmp_path}{os.pathsep}{os.environ['PATH']}")
    return tmp_path


def test_change_runs_wpctl_and_reads_the_level(fake_wpctl):
    assert volume.available()
    assert volume.change("down") == Level(45, False)
    assert (fake_wpctl / "log").read_text().splitlines() == [
        "set-volume -l 1.0 @DEFAULT_AUDIO_SINK@ 5%-",
        "get-volume @DEFAULT_AUDIO_SINK@",
    ]
    (fake_wpctl / "volume").write_text("Volume: 0.45 [MUTED]\n")
    assert volume.change("mute") == Level(45, True)


def test_change_without_a_sound_server(fake_wpctl):
    (fake_wpctl / "falhar").touch()
    assert volume.change("up") is None


def test_change_without_wpctl(monkeypatch, tmp_path):
    monkeypatch.setenv("PATH", str(tmp_path))
    assert not volume.available()
    assert volume.change("up") is None


@pytest.mark.parametrize(
    "level, icon",
    [
        (Level(45, True), "audio-volume-muted"),
        (Level(0, False), "audio-volume-muted"),
        (Level(10, False), "audio-volume-low"),
        (Level(50, False), "audio-volume-medium"),
        (Level(100, False), "audio-volume-high"),
    ],
)
def test_icon(level, icon):
    assert volume.icon_name(level) == icon
