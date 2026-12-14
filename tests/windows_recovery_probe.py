"""Verify the frozen app imports normal and recovered images with no helper, while desktop stdin stays open."""
from pathlib import Path
import os
import shutil
import subprocess
import sys
import tempfile

def check(package):
    with tempfile.TemporaryDirectory() as td:
        folder = Path(td)
        target = folder/'program'
        shutil.copytree(package, target)
        module = target/'_internal'/'vendor'/'test_import.py'
        shutil.copyfile(Path(__file__).with_name('windows_import_case.py'), module)
        (module.parent/'test_recovery_probe.py').write_text("""import sys,threading,time
from pathlib import Path
import app,test_import
assert app.FROZEN
threading.Thread(target=app.lifeline_watch,daemon=True).start()
time.sleep(.4)
for recovered in (False,True):
    test_import.exercise(Path(sys.argv[1]),recovered)
(Path(sys.argv[1])/'done').touch()
""")
        env = dict(os.environ, SAVEGARAGE_DATA=str(folder), GARAGEDEV_DATA_DIR=str(folder),
                   SAVEGARAGE_LIFELINE='stdin', SAVEGARAGE_SHELL='windows/1.0', SAVEGARAGE_DESKTOP='1')
        with subprocess.Popen([str(target/'GarageEngine.exe'),'--mod','test_recovery_probe', str(folder)],
                              env=env, cwd=folder, stdin=subprocess.PIPE, creationflags=subprocess.CREATE_NO_WINDOW) as p:
            try:
                assert p.wait(60)==0 and (folder/'done').is_file()
            except subprocess.TimeoutExpired:
                p.kill()
                raise
        print('WINDOWS PASS: native startup, local import and restore in normal and recovery sessions, no helper launched')
