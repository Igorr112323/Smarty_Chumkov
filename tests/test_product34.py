"""Public, authored cases for the shipped compact inference path."""
import json
import threading
from http.client import HTTPConnection
from http.server import ThreadingHTTPServer

import pytest

from spanver.api import Handler, serve
from spanver.product import verify
from spanver.evidence34 import shape


def test_exact_numeric_bounds_and_order():
    answer = "🚊 Отправление в 18 часов.\r\nЦена билета 240 рублей."
    source = "🚊 Отправление в 16 часов.\r\nЦена билета 200 рублей."
    result = verify(answer,source)
    assert [answer[s['start']:s['end']+1] for s in result['spans']] == ['18','240']
    assert result['meta']['answer_len']==len(answer)
    assert all(s['type']=='number' for s in result['spans'])
    assert verify("Вес посылки составляет 18 кг.","Посылка весит 18 кг.")['spans']==[]
    from spanver.evidence34 import same_quantity
    assert not same_quantity("Масса коробки 3 кг.","Коробка весит до 3 кг.")
    assert not same_quantity("Цена заказа 15 долларов.","Заказ стоит 15 рублей.")


def test_parity_and_clean_result():
    text = "Передали текст без изменений."
    result = verify(text,text)
    assert result['answer_risk']==result['ai_share']==0 and result['spans']==[]


def test_polarity():
    assert verify("Завод не работает.","Завод работает.")['spans'][0]['type']=='contradiction'


def test_feature_geometry():
    x, units = shape("Всё готово. Вход свободный.","Вход свободный.")
    y, _ = shape("Одно предложение.","Новый текст.")
    assert len(x) == len(y) and units
    assert len({len(v) for a,b,v in units})==1


def test_invalid_inputs():
    for value in ('',None,[],123,'\ud800','\x00'):
        with pytest.raises(ValueError):
            verify(value,"Текст")
    with pytest.raises(OverflowError):
        verify('a'*2_000_001,'Текст')


def test_loopback_only():
    with pytest.raises(ValueError):
        serve(0,'0.0.0.0')


def test_http_robustness():
    with ThreadingHTTPServer(('127.0.0.1',0),Handler) as server:
        thread=threading.Thread(target=server.serve_forever,daemon=True)
        thread.start()
        try:
            for raw, code in [(b'[]',400),(b'null',400),(b'\xff',400),(b'{"answer":24}',400),
                              (b'{"document":"x","answer":"a"}',200)]:
                client=HTTPConnection('127.0.0.1',server.server_port,timeout=8)
                client.request('POST','/verify',raw,{'Content-Type':'application/json'})
                response=client.getresponse()
                assert response.status==code
                assert response.getheader("Cache-Control")=="no-store"
                assert isinstance(json.loads(response.read()),dict)
                client.close()
        finally:
            server.shutdown()
            thread.join()


def test_long_document_and_last_character():
    answer='Площадь составила 27'
    doc=('Условия договора. '*120000)[:1_999_980]+'Площадь составила 20'
    result=verify(answer,doc)
    assert result['spans'][-1]['end']==len(answer)-1
    assert result['meta']['method']=='stream'
    decimal='Площадь составила 27.35 метра.'
    mismatch=verify(decimal,doc)
    assert [decimal[s['start']:s['end']+1] for s in mismatch['spans']]==['27.35']
