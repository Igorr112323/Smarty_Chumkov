"""P18 synthetic-only CPU provenance and resource smoke; never load protected rows."""
import hashlib,json,os,time,resource
from pathlib import Path
from huggingface_hub import HfApi,hf_hub_download
from llama_cpp import Llama
REPO='Qwen/Qwen2.5-0.5B-Instruct-GGUF'
FILENAME='qwen2.5-0.5b-instruct-q4_k_m.gguf'

def run():
 assert os.environ.get('GITHUB_ACTIONS')=='true' and os.environ.get('GITHUB_EVENT_NAME')=='workflow_dispatch'
 info=HfApi().model_info(REPO,files_metadata=True);rev=info.sha;assert len(rev)==40
 card=info.card_data.to_dict() if info.card_data else {};assert card.get('license')=='apache-2.0'
 path=Path(hf_hub_download(REPO,FILENAME,revision=rev));sha=hashlib.sha256(path.read_bytes()).hexdigest()
 start=time.monotonic();model=Llama(model_path=str(path),n_ctx=2048,n_threads=2,n_batch=256,verbose=False,seed=0);load=time.monotonic()-start
 message='Документ: Ночь длится восемь часов. Ответ: Ночь длится шесть часов. Выпиши только точные неподтверждённые подстроки ответа.'
 start=time.monotonic();out=model.create_chat_completion(messages=[{'role':'user','content':message}],temperature=0,max_tokens=64,seed=0);short=time.monotonic()-start
 long='Документ: '+('Тестовая фраза с нейтральным содержанием. '*80)+' Ответ: Ночь длится шесть часов. Выпиши только точные неподтверждённые подстроки ответа.'
 start=time.monotonic();out2=model.create_chat_completion(messages=[{'role':'user','content':long}],temperature=0,max_tokens=64,seed=0);longtime=time.monotonic()-start
 result={'scope':'synthetic only; no real input, no T, no inference API','repo':REPO,'revision':rev,'license':card['license'],'filename':FILENAME,'bytes':path.stat().st_size,'sha256':sha,'load_seconds':load,'short_seconds':short,'long_seconds':longtime,'short_usage':out.get('usage'),'long_usage':out2.get('usage'),'max_rss_kib':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,'max_tokens':64,'n_ctx':2048,'threads':2,'optimistic_551_long_seconds':551*longtime,'output_not_published':True,'run_id':os.environ['GITHUB_RUN_ID']}
 Path('out').mkdir(exist_ok=True);Path('out/p18-smoke.json').write_text(json.dumps(result,sort_keys=True,separators=(',',':')))

if __name__=='__main__':
 try:run()
 except Exception as exc:
  Path('out').mkdir(exist_ok=True);Path('out/p18-smoke.json').write_text(json.dumps({'failure_type':type(exc).__name__,'failure_message':str(exc)[:500]},ensure_ascii=True));raise
