"""Run fixed synthetic production-backend timing workloads in isolated processes."""
import json,os,platform,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent

def main():
 scenarios=[(1000,1000,.03),(50000,50000,1.),(1000,2000000,60.),(2000000,2000000,60.)];rows=[]
 for answer,doc,limit in scenarios:
  cmd=[sys.executable,'tools/benchmark_protocol.py','--worker','--backend','lexical','--answer-chars',str(answer),'--document-chars',str(doc)]
  try:
   result=subprocess.run(cmd,cwd=ROOT,capture_output=True,text=True,timeout=125);assert result.returncode==0
   out=json.loads(result.stdout.splitlines()[-1]);row={'answer_chars':answer,'document_chars':doc,'limit_seconds':limit,**out,'status':'measured','cold_within_limit':out['cold_seconds']<=limit,'all_warm_within_limit':out['max_seconds']<=limit}
  except subprocess.TimeoutExpired:row={'answer_chars':answer,'document_chars':doc,'limit_seconds':limit,'status':'timeout','timeout_seconds':125,'cold_within_limit':False,'all_warm_within_limit':False}
  rows.append(row);print(json.dumps(row),flush=True)
 report={'backend':'existing lexical default, not frozen TV0/e6','workload':'fixed repetitive Russian synthetic fixture from tools/benchmark_protocol.py; separate process; cold initialization and warmed runs; timing includes verify only','platform':platform.platform(),'python':platform.python_version(),'cpu_count':os.cpu_count(),'rows':rows,'held_opened':False,'VAL_opened':False};(ROOT/'out/p28-performance.json').write_text(json.dumps(report,indent=2)+'\n')
if __name__=='__main__':main()
