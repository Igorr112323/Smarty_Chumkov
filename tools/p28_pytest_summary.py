"""Publish aggregate test status, not pytest stdout or fixture content."""
import json,os,sys,xml.etree.ElementTree as ET
from pathlib import Path
xml=Path('out/p28-pytest.xml');data={'run_id':os.environ.get('GITHUB_RUN_ID'),'command':'python -m pytest -q tests/test_api.py tests/test_package.py --tb=no -o junit_logging=no','exit_code':int(sys.argv[1]),'all_current_files_collected':False,'historical_source_tests_may_need_own_environments':True,'VAL_opened':False,'held_opened':False}
if xml.exists():
 root=ET.parse(xml).getroot();cases=list(root.iter('testcase'));data.update(tests=len(cases),failed=sum(c.find('failure') is not None for c in cases),errors=sum(c.find('error') is not None for c in cases),skipped=sum(c.find('skipped') is not None for c in cases));data['passed']=data['tests']-data['failed']-data['errors']-data['skipped'];data['failure_nodes']=[c.get('classname','')+'.'+c.get('name','') for c in cases if c.find('failure') is not None or c.find('error') is not None][:100]
else:data['junit_present']=False
Path('out/p28-pytest-summary.json').write_text(json.dumps(data,indent=2)+'\n');print(json.dumps(data))
