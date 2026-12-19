"""Bounded local public-code secret screening, no secret values in output."""
import json,re,subprocess
from pathlib import Path
names=subprocess.check_output(['git','ls-files','-z']).decode('utf8').split('\0')
patterns={'private_key':re.compile(rb'-----BEGIN (?:RSA |EC |OPENSSH |DSA )?PRIVATE KEY-----'),'github_token':re.compile(rb'gh[pousr]_[A-Za-z0-9]{30,255}|github_pat_[A-Za-z0-9_]{70,255}'),'aws_access_id':re.compile(rb'AKIA[A-Z0-9]{16}')}
excluded_roots=('Dataset/','artifacts/','models/','weights/');excluded_ext=('.zip','.gz','.zlib','.png','.jpg','.jpeg','.gif','.pdf','.csv','.jsonl','.parquet','.bin','.safetensors')
checked=0;skipped=0;hits=[]
for name in names:
 if not name:continue
 if name.startswith(excluded_roots) or name.lower().endswith(excluded_ext):skipped+=1;continue
 p=Path(name)
 if not p.is_file() or p.is_symlink():skipped+=1;continue
 data=p.read_bytes()
 if b'\x00' in data:skipped+=1;continue
 checked+=1
 for kind,regex in patterns.items():
  if regex.search(data):hits.append({'path':name,'category':kind})
result={'scope':'tracked text files excluding protected corpus/data/artifacts/models/weights and binary formats; current checkout only, not full history','checked_files':checked,'excluded_files':skipped,'high_confidence_secret_matches':hits,'personal_data_review':'not certified by regex; data archives and protected corpora excluded without opening','limitations':['no exhaustive secret or personal-data guarantee','no Git-history scan','no VAL or held access'],'VAL_opened':False,'held_opened':False}
Path('out/p28-public-scan.json').write_text(json.dumps(result,indent=2,ensure_ascii=False)+'\n');print(json.dumps({'checked':checked,'excluded':skipped,'high_confidence_matches':len(hits)}))
