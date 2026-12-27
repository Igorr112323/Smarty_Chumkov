"""Deterministic, artificial text files. No dataset or predictions needed."""
import hashlib
def total_text(n):
    piece='🚋 Вчера бригада привезла 83 ящика с деталями. '
    return (piece*(n//len(piece)+1))[:n]
def trials():
    source='Сводка 🚏. Дежурные поступили на смену в полдень.'
    d='В марте на станцию Сосны поступило 17 вагонов. Сводку утвердил начальник станции.'
    a='В марте на станцию Сосны поступило 48 вагонов.'
    squad='🪧 У́тром проспект свободен.\rДождь не ожидается.\r\n'
    out=[
        ('unicode',squad+a,squad+d,True,False),
        ('literal',source,source,False,True),
        ('repeat','\n'.join([a]*8192),d,False,False),
        ('alternating','\n'.join([f'Заявка {i}. Строители прекратили погрузку новых бетонных панелей. Жители посёлка организовали лыжную эстафету. Строители доставили {i+73} поддонов.' if i%2 else f'Сектор {i}. Инженеры восстановили диспетчерскую связь. В архив управления сданы {i+125} старинных рукописей. Сменный мастер подписал ведомость.' for i in range(4608)]),
             'Вечером музей закрывается. В шесть часов диспетчер встречает бригаду. Со склада отгрузили восемь ящиков.',True,True),
        ('maxbytes','🚋'*9,'🚋'*2000000,False,True),
        ('maxboth',total_text(2000000),total_text(2000000),True,False)]
    return out
def reject():
    return dict(malformed=b'\xd0(\xd0',nul='окно\x00расписание'.encode(),
                toomany=('Я'*2000001).encode(),toobig=('🚋'*2000001).encode())
def normalize(a):return a.replace('\r\n','\n').replace('\r','\n')
def encode(a,sig):return a.encode('utf-8-sig' if sig else 'utf-8')
def sha(b):return hashlib.sha256(b).hexdigest()
def descriptors():
    good=[]
    for label,a,d,ba,bd in trials():
        rec=dict(label=label)
        for key,s,b in [('answer',a,ba),('document',d,bd)]:
            payload=encode(s,b)
            n=normalize(s)
            rec[key]=dict(bytes=len(payload),bom=b,source=sha(payload),points=len(s),input=sha(n.encode()),length=len(n))
        good.append(rec)
    bad={k:dict(bytes=len(b),sha=sha(b)) for k,b in reject().items()}
    return dict(valid=good,invalid=bad)
