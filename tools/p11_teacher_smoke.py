"""CI-only public synthetic smoke; no project data or inference API."""
import hashlib, json, os, resource, time
from pathlib import Path

MODEL = 'Horizon-Labs/multilingual-zeroshot-small'
REV = '414e20d3dcea7913b217342cb7913bfde65a6537'
HASHES = {'onnx/model_quantized.onnx':'0ac394942a086fb1c02beb0fde0357bf7f3bd739ca07af7fa6c9fa11c9c05512', 'tokenizer.json':'aebee76d0312011b0d73b08a255d4d11d25c83e9639324870c7b916ea102e13e', 'config.json':'3e5f7eebf8ddee141f092672ca5865b7741e64df974fbc68223c91da6cd74222'}
PAIRS = [
 ('Москва — столица России.', 'Москва является столицей России.'),
 ('Москва — столица России.', 'Столица России — Париж.'),
 ('Москва — столица России.', 'Москва основана в двенадцатом веке.'),
 ('Вода замерзает при нуле градусов Цельсия.', 'Вода замерзает при нуле градусов Цельсия.'),
 ('Мария купила три книги.', 'Мария купила пять книг.'),
 ('Поезд отправился утром.', 'Поезд отправился вечером.'),
 ('Иван живёт в городе Казани.', 'Иван живёт в Казани.'),
 ('Кот спит на диване.', 'Собака спит на диване.'),
]

def main():
 import numpy as np
 import onnxruntime as ort
 from huggingface_hub import hf_hub_download
 from tokenizers import Tokenizer
 t = time.monotonic(); paths = {}
 for name in [*HASHES, 'LICENSE', 'NOTICE']:
  paths[name] = Path(hf_hub_download(MODEL, name, revision=REV))
 for name, digest in HASHES.items():
  assert hashlib.sha256(paths[name].read_bytes()).hexdigest() == digest, name
 license_text = paths['LICENSE'].read_text()
 assert 'Apache License' in license_text and 'Version 2.0' in license_text
 config = json.loads(paths['config.json'].read_text())
 assert config['id2label'] == {'0':'not_entailment','1':'entailment'}
 downloaded = time.monotonic(); tok = Tokenizer.from_file(str(paths['tokenizer.json']))
 tok.enable_truncation(max_length=256); tok.enable_padding()
 opts = ort.SessionOptions(); opts.intra_op_num_threads=2; opts.inter_op_num_threads=1
 sess = ort.InferenceSession(str(paths['onnx/model_quantized.onnx']), sess_options=opts, providers=['CPUExecutionProvider'])
 loaded = time.monotonic(); rows=[]
 for prem,hyp in PAIRS:
  enc=tok.encode(prem,hyp); available={'input_ids':np.array([enc.ids],dtype=np.int64), 'attention_mask':np.array([enc.attention_mask],dtype=np.int64), 'token_type_ids':np.array([enc.type_ids],dtype=np.int64)}
  start=time.monotonic(); logits=sess.run(None,{i.name:available[i.name] for i in sess.get_inputs()})[0][0]; probs=np.exp(logits-np.max(logits)); probs=probs/probs.sum()
  rows.append({'premise':prem,'hypothesis':hyp,'entailment':round(float(probs[1]),6),'seconds':round(time.monotonic()-start,4)})
 report={'model':MODEL,'revision':REV,'license':'Apache-2.0 (license and NOTICE downloaded; retain on distribution)', 'file_sizes':{k:v.stat().st_size for k,v in paths.items()}, 'sha256_verified':HASHES,'download_s':round(downloaded-t,3),'session_load_s':round(loaded-downloaded,3),'inference_total_s':round(time.monotonic()-loaded,3),'max_rss_kib':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,'threads':2,'labels':config['id2label'],'pairs':rows,'limitations':'not_entailment does not distinguish neutral/contradiction; synthetic smoke is not quality validation'}
 Path('out/p11-smoke.json').parent.mkdir(parents=True, exist_ok=True); Path('out/p11-smoke.json').write_text(json.dumps(report,ensure_ascii=False,indent=2))
 print(json.dumps(report,ensure_ascii=False))
if __name__ == '__main__': main()
