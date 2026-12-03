from tabula_lancador.apps import App
from tabula_lancador.runner import AppRunner


def make_app(desktop_id, program):
    return App(desktop_id, desktop_id.upper(), None, [program, "--flag"])


def test_running_pid_matches_same_tile_or_same_program():
    runner = AppRunner(on_exit=lambda _id: None)
    runner._running["gcompris.desktop"] = (1234, "/usr/libexec/tabula-infantil/gcompris")

    assert runner.running_pid(make_app("gcompris.desktop", "/other")) == 1234
    assert runner.running_pid(make_app("programar.desktop", "/usr/libexec/tabula-infantil/gcompris")) == 1234
    assert runner.running_pid(make_app("tuxpaint.desktop", "/usr/libexec/tabula-infantil/tuxpaint")) is None
