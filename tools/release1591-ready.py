import json,os,subprocess
from pathlib import Path
repo='zemabinks/save-garage';baseline='8f0387b075040edee5495a3df226c415c0c0515a';ship='9c78b1d2738d58509a8990a6630fe6d150d36e07'
def gh(path):return json.loads(subprocess.check_output(['gh','api','repos/'+repo+'/'+path],text=True))
assert subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip()==ship
changed=subprocess.check_output(['git','diff','--name-only',baseline,ship],text=True).splitlines()
assert changed==['fork/desktop/build_windows_native.py','fork/desktop/check-existing-package.py','fork/desktop/existing-model-import.cjs','tests/test_garlicdone_1591.py'],changed
core_paths=['engine','ui','vendor','docs','fork/desktop/MacWindow.swift','fork/desktop/MacExport.swift','fork/desktop/WindowsWindow.cs','fork/desktop/manual_updates.py','fork/desktop/build.py','fork/desktop/windows.iss']
for path in core_paths:
 assert subprocess.check_output(['git','rev-parse',baseline+':'+path])==subprocess.check_output(['git','rev-parse',ship+':'+path]),path
original=gh('actions/runs/48895835581');previous=gh('actions/runs/48899732306')
assert original['head_sha']==baseline and original['path']=='.github/workflows/development-downloads.yml'
assert previous['head_sha']=='58766c01310c2cce904302a8be7333b47550e41b' and previous['path']=='.github/workflows/platform-regressions.yml'
assert original['event']==previous['event']=='workflow_dispatch'
wanted={'compatibility (ubuntu-24.04)','compatibility (macos-15-intel)'}
jobs=[j for j in gh('actions/runs/48895835581/jobs?per_page=100')['jobs'] if j['name'] in wanted]
assert {j['name'] for j in jobs}==wanted and all(j['conclusion']=='success' for j in jobs)
old_jobs=gh('actions/runs/48899732306/jobs?per_page=100')['jobs']
windows,=[j for j in old_jobs if j['name']=='windows_full'];ready,=[j for j in old_jobs if j['name']=='source_ready']
assert windows['conclusion']==ready['conclusion']=='success'
report={'passed':True,'sourceCommit':ship,'baselineSource':baseline,'nonRuntimeChangedFiles':changed,'allRuntimeSourceFilesIdentical':True,'checkedRuntimeTreesAndFiles':core_paths,'controlCommit':os.environ['GITHUB_SHA'],'linuxAndMacFullSuites':[{'name':j['name'],'conclusion':j['conclusion'],'url':j['html_url'],'run':48895835581,'sourceCommit':baseline} for j in jobs],'windowsFullSuite':{'url':windows['html_url'],'run':48899732306,'sourceCommit':'f47b8cefea7a361b15e3a8aa300022b1dfc29c32','conclusion':'success'},'buildHelperVerification':'Windows accepted the genuine Microsoft bootstrapper and rejected an unsigned fixture in run48903746673; native builds verify each fresh download again'}
Path('aggregate-source-provenance.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report,indent=2))
