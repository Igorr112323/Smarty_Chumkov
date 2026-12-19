"""Synthetic-only Qwen 3B/7B CPU test; no research payloads."""
import hashlib,json,os,resource,time,gc
from pathlib import Path
from huggingface_hub import HfApi,hf_hub_download
from llama_cpp import Llama

PHASE='initial';results=[]
def run():
 global PHASE
 assert os.environ.get('GITHUB_ACTIONS')=='true' and os.environ.get('GITHUB_EVENT_NAME')=='workflow_dispatch'
 for size in ('7B',):
  PHASE='metadata_'+size;repo='Qwen/Qwen2.5-'+size+'-Instruct-GGUF';filename='qwen2.5-'+size.lower()+'-instruct-q4_k_m.gguf';info=HfApi().model_info(repo,files_metadata=True);rev=info.sha;assert len(rev)==40 and info.card_data.to_dict().get('license')=='apache-2.0'; options=[x.rfilename for x in info.siblings if 'q4' in x.rfilename.lower() and x.rfilename.lower().endswith('.gguf')];assert options, 'no Q4 gguf'; filename=sorted(options,key=lambda x:('q4_k_m' not in x.lower(),x))[0]; shards=sorted(x for x in options if x.startswith(filename.split('-00001-of-')[0]+'-') and '-of-' in x) if '-00001-of-' in filename else [filename]
  PHASE='download_'+size;paths=[Path(hf_hub_download(repo,x,revision=rev)) for x in shards];path=paths[0]; hashes=[]
  for item in paths:
   d=hashlib.sha256()
   with item.open('rb') as handle:
    for data in iter(lambda:handle.read(1024*1024),b''):d.update(data)
   hashes.append({'name':item.name,'bytes':item.stat().st_size,'sha256':d.hexdigest()})
  sha=hashes[0]['sha256']
  PHASE='load_'+size;start=time.monotonic();model=Llama(model_path=str(path),n_ctx=2048,n_threads=2,n_batch=256,verbose=False,seed=0);load=time.monotonic()-start
  message='Документ: '+('Тестовая фраза с нейтральным содержанием. '*80)+' Ответ: Ночь длится шесть часов. Кандидат: шесть часов. Ответь только ДА или НЕТ.'
  PHASE='infer_'+size;start=time.monotonic();out=model.create_chat_completion(messages=[{'role':'user','content':message}],temperature=0,max_tokens=8,seed=0);elapsed=time.monotonic()-start
  results.append({'size':size,'repo':repo,'revision':rev,'license':'apache-2.0','filename':filename,'bytes':path.stat().st_size,'sha256':sha,'shards':hashes,'load_seconds':load,'inference_seconds':elapsed,'usage':out.get('usage'),'rss_max_kib':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,'threads':2,'scope':'synthetic only','estimate_P19_5_candidates_per_fold_seconds':elapsed*5*111,'estimate_P20_one_chunk_per_fold_seconds':elapsed*111});del model;gc.collect()
  Path('out/p19-p20-smoke.json').write_text(json.dumps({'results':results,'phase':'completed_'+size,'run_id':os.environ['GITHUB_RUN_ID']},sort_keys=True))
 Path('out/p19-p20-smoke.json').write_text(json.dumps({'results':results,'phase':'complete','run_id':os.environ['GITHUB_RUN_ID']},sort_keys=True))

if __name__=='__main__':
 Path('out').mkdir(exist_ok=True)
 try:run()
 except Exception as exc:
  Path('out/p19-p20-smoke.json').write_text(json.dumps({'results':results,'phase':PHASE,'failure_type':type(exc).__name__,'failure_message':str(exc)[:300]},ensure_ascii=True));raise
