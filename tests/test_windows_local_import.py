"""Windows-only local import does not depend on subprocess startup."""
import errno
import sys
from pathlib import Path
from unittest.mock import patch

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / folder) for folder in ('engine', 'vendor', 'tests')]
import app
import windows_import_case as fixture
from poc import dt_local_saves


@pytest.fixture
def packaged(tmp_path, monkeypatch):
    for name, value in dict(DATA=tmp_path, FROZEN=True, STATE={}, JOB={}, run_tool=fixture.unexpected_child,
                            encrypt_slot=fixture.unexpected_child, need_room=lambda *args: None).items():
        monkeypatch.setattr(app, name, value)
    monkeypatch.setattr(sys, 'platform', 'win32')
    return tmp_path


@pytest.mark.parametrize('recovery', [False, True])
def test_local_import_and_restore(packaged, recovery):
    fixture.exercise(packaged / 'Édits with spaces', recovery)


@pytest.mark.parametrize('problem,code', [(errno.ENOSPC, 'disk_full'), (errno.EACCES, 'data_folder_denied')])
def test_failed_import_is_pending_and_retryable(packaged, monkeypatch, problem, code):
    sess, slot, live, meta = fixture.session(packaged, True)
    image = sess / 'enc' / slot['file']
    image.write_bytes(b'new')
    monkeypatch.setattr(app, 'encrypt_slot', lambda *a, **kw: dict(path=image, reused=True))
    with patch.object(dt_local_saves, 'import_save', side_effect=OSError(problem, 'failed', str(image))):
        with pytest.raises(app.Fail) as error:
            app.job_send_prep()
    assert error.value.code == code
    assert app.pending_encrypts(sess) == [slot] and app.JOB['stage'] != 'send_ready'
    assert (live / image.name).read_bytes() == (sess / 'orig' / image.name).read_bytes()
    app.job_send_prep()
    assert app.JOB['stage'] == 'send_ready' and not app.pending_encrypts(sess)


def test_invalid_image_is_rejected_before_replacing_the_original(packaged):
    sess, slot, live, meta = fixture.session(packaged, False)
    image = sess / 'enc' / slot['file']
    image.touch()
    with pytest.raises(app.Fail) as error:
        app.import_transfer_image(sess / 'lib', app.STATE['entryId'], image.name, image)
    assert error.value.code == 'tool_failed'
    assert (live / image.name).read_bytes() == (sess / 'orig' / image.name).read_bytes()
