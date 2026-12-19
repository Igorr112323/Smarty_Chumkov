"""Summarize existing CI JUnit/receipts, without raw fixture output."""
import json,os,xml.etree.ElementTree as ET
from pathlib import Path
root=Path('out/p28-regression-artifacts'); reports=[]
for folder in sorted(root.iterdir()):
 if not folder.is_dir():continue
 item={'artifact':folder.name};xmls=list(folder.rglob('unit.xml'));executions=list(folder.rglob('execution.json'))
 if executions:
  x=json.loads(executions[0].read_text());item['execution']={k:x.get(k) for k in ('profile','pytest_exit_code','actual_counts','all_pass','validation_error')}
 if xmls:
  cases=list(ET.parse(xmls[0]).getroot().iter('testcase'));item['junit']={'tests':len(cases),'failed':sum(c.find('failure') is not None for c in cases),'errors':sum(c.find('error') is not None for c in cases),'skipped':sum(c.find('skipped') is not None for c in cases),'xfail':sum(c.find('skipped') is not None and c.find('skipped').get('type')=='pytest.xfail' for c in cases),'failed_nodes':[c.get('classname','')+'.'+c.get('name','') for c in cases if c.find('failure') is not None or c.find('error') is not None],'xfail_nodes':[c.get('classname','')+'.'+c.get('name','') for c in cases if c.find('skipped') is not None and c.find('skipped').get('type')=='pytest.xfail']};item['junit']['passed']=item['junit']['tests']-item['junit']['failed']-item['junit']['errors']-item['junit']['skipped']
 reports.append(item)
out={'source_run':os.environ['P28_REGRESSION_SOURCE'],'scope':'existing CI artifacts; historical profiles and Python versions overlap; do not sum as unique tests','artifacts':reports};Path('out/p28-regression-receipt.json').write_text(json.dumps(out,indent=2)+'\n')
for x in reports:
 msg=json.dumps(x,ensure_ascii=True,separators=(',',':'));print('::notice title=P28-REGRESSION::'+msg.replace('%','%25'),flush=True)
