# P19–P21: admission / текущая инфраструктура

P19/P20 synthetic smoke 49886018667 / job 153734093660 / check 153735612596 остановился на metadata 3B до загрузки и любых данных. Qwen2.5-3B имеет Qwen Research License, а не Apache-2.0: [primary LICENSE](https://huggingface.co/Qwen/Qwen2.5-3B-Instruct/blob/main/LICENSE); исследование не выдаёт его за совместимую коммерческую модель и не использует. Повторить синтетический тест с Qwen2.5-7B (Apache-2.0), подходящим обоим предложенным вариантам. 7B provenance/ресурсы подтверждать по точному revision и SHA до доступа к данным. Пользователь принял долг старых P4–P10 коллекторов; в новых волнах эти collect paths не вызываются.

Smoke 49886617099 / job 153736178329 / check 153737544988: 7B metadata Apache-2.0, но ожидаемого filename `q4_k_m` нет (404) до каких-либо данных. Следующий smoke выбирает фактическое Q4 имя из metadata того же pinned model repo; имя и SHA будут явно записаны.
