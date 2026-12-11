import json,os,subprocess,time
from pathlib import Path
repo='zemabinks/save-garage';baseline='8f0387b075040edee5495a3df226c415c0c0515a';ship='f47b8cefea7a361b15e3a8aa300022b1dfc29c32'
def gh(path):return json.loads(subprocess.check_output(['gh','api','repos/'+repo+'/'+path],text=True))
assert subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip()==ship
changed=subprocess.check_output(['git','diff','--name-only',baseline,ship],text=True).splitlines()
assert changed==['tests/test_garlicdone_1591.py'],changed
run=gh('actions/runs/48895835581')
assert run['head_sha']==baseline and run['path']=='.github/workflows/development-downloads.yml' and run['event']=='workflow_dispatch'
until=time.monotonic()+45*60
wanted={'compatibility (ubuntu-24.04)','compatibility (macos-15-intel)'}
while True:
 jobs=[j for j in gh('actions/runs/48895835581/jobs?per_page=100')['jobs'] if j['name'] in wanted]
 assert {j['name'] for j in jobs}==wanted
 if all(j['status']=='completed' for j in jobs):break
 assert time.monotonic()<until,'Original Mac suite is still pending'
 print('Waiting for original full Mac check on identical production source',flush=True);time.sleep(40)
assert all(j['conclusion']=='success' for j in jobs),[(j['name'],j['conclusion']) for j in jobs]
ours=gh('actions/runs/'+os.environ['GITHUB_RUN_ID']+'/jobs?per_page=100')['jobs']
windows,=[j for j in ours if j['name']=='windows_full']
assert windows['conclusion']=='success'
report={'passed':True,'sourceCommit':ship,'baselineSource':baseline,'onlyChangedFile':changed[0],'allProductionFilesIdentical':True,'controlCommit':os.environ['GITHUB_SHA'],'linuxAndMacFullSuites':[{'name':j['name'],'conclusion':j['conclusion'],'url':j['html_url'],'run':48895835581,'sourceCommit':baseline} for j in jobs],'windowsFullSuite':{'url':windows['html_url'],'run':int(os.environ['GITHUB_RUN_ID']),'sourceCommit':ship,'conclusion':'success'}}
Path('aggregate-source-provenance.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report,indent=2))
