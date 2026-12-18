"""Test shipped packages with small generated model fixtures during a controlled local proxy failure."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'tests'))
from test_car_models import pack

build = ROOT/'build_out/fork'
with tempfile.TemporaryDirectory(prefix='Existing pack Å ',dir=build) as temp:
    archive=Path(temp)/'fixture.zip'
    pack(archive)
    if sys.platform=='darwin':
        from build import MAC_STAGE
        exe=MAC_STAGE/'dist/Garage Development Build.app/Contents/MacOS/GarageDevBuild'
    else:
        exe=build/'dist/GarageDevBuild'/('GarageEngine.exe' if os.name=='nt' else 'GarageDevBuild')
    def check(binary,form):
        subprocess.run(['node',ROOT/'fork/desktop/existing-model-import.cjs',ROOT,binary,
                        archive,'1','6',build/('existing-model-'+form+'.json')],check=True)
    check(exe,'portable')
    if os.name=='nt':
        installers=list((build/'release').glob('*-setup.exe'))
        assert len(installers)==1
        installed=Path(temp)/'Installed Studio Å'
        subprocess.run([installers[0],'/VERYSILENT','/SUPPRESSMSGBOXES','/NORESTART','/SP-', '/DIR='+str(installed)],check=True)
        try:
            check(installed/'GarageEngine.exe','installed')
        finally:
            subprocess.run([installed/'unins000.exe','/VERYSILENT','/SUPPRESSMSGBOXES','/NORESTART'],check=True)
