"""Loopback-only UI and JSON API with a bounded UTF-8 ingress."""
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from .model_features import ModelUnavailable
from .model_score import HEAD_FILE, HeadMissing
from .product import verify, LIMIT
from .web import PAGE

LOCAL = ('127.0.0.1','localhost')
MAX_BODY = LIMIT * 3 * 12 + 4096  # three strings, escaped UTF-16 surrogate pairs


class Handler(BaseHTTPRequestHandler):
    backend = 'compact'
    weights = None
    head = HEAD_FILE
    timeout = 30

    def payload(self,answer,document,question=None):
        return verify(answer,document,backend=self.backend,weights=self.weights,
                      head=self.head,question=question)

    def reply(self,code,mime,body):
        self.send_response(code)
        self.send_header('Content-Type',mime+'; charset=utf-8')
        self.send_header('Content-Length',str(len(body)))
        self.send_header('Cache-Control','no-store')
        self.send_header('X-Content-Type-Options','nosniff')
        self.send_header('Referrer-Policy','no-referrer')
        self.send_header('Content-Security-Policy',
                         "default-src 'none'; connect-src 'self'; script-src 'unsafe-inline'; "
                         "style-src 'unsafe-inline'; img-src data:; frame-ancestors 'none'; base-uri 'none'; form-action 'none'")
        self.end_headers()
        try:
            self.wfile.write(body)
        except (ConnectionError,TimeoutError):
            pass

    def send_json(self,code,payload):
        self.reply(code,'application/json',json.dumps(payload,ensure_ascii=False,allow_nan=False).encode())

    def local(self):
        host = self.headers.get('Host','').lower()
        origin = self.headers.get('Origin')
        if host.split(':')[0] not in LOCAL or (origin and origin.lower()!='http://'+host):
            self.send_json(403,{'error':'Разрешены только локальные запросы с этого адреса.'})
            return False
        return True

    def do_GET(self):
        if not self.local():
            return
        route = self.path.partition('?')[0]
        if route=='/':
            self.reply(200,'text/html',PAGE.encode())
        elif route=='/health':
            self.send_json(200,{'status':'ok','service':'spanver','backend':self.backend})
        elif route=='/favicon.ico':
            self.reply(204,'image/x-icon',b'')
        else:
            self.send_json(404,{'error':'Маршрут не найден.'})

    def do_POST(self):
        if not self.local():
            return
        if self.path.partition('?')[0]!='/verify':
            return self.send_json(404,{'error':'Маршрут не найден.'})
        if self.headers.get_content_type()!='application/json':
            return self.send_json(415,{'error':'Ожидается application/json.'})
        lengths = self.headers.get_all('Content-Length',[])
        if self.headers.get('Transfer-Encoding') or len(lengths)!=1 or not lengths[0].isascii() or not lengths[0].isdecimal():
            return self.send_json(400,{'error':'Некорректный размер запроса.'})
        if len(lengths[0])>10 or int(lengths[0])>MAX_BODY:
            return self.send_json(413,{'error':'Запрос слишком большой.'})
        length = int(lengths[0])
        try:
            raw = self.rfile.read(length)
            if len(raw)!=length:
                raise ValueError()
            payload = json.loads(raw.decode('utf-8-sig'))
            if not isinstance(payload,dict):
                raise ValueError()
        except (ValueError,RecursionError,TimeoutError,ConnectionError):
            return self.send_json(400,{'error':'Передайте объект JSON в кодировке UTF-8.'})
        try:
            result = self.payload(payload.get('answer'),payload.get('document'),payload.get('question'))
        except OverflowError as error:
            return self.send_json(413,{'error':str(error)})
        except ValueError as error:
            return self.send_json(400,{'error':str(error)})
        except (ModelUnavailable,HeadMissing,ImportError,OSError) as error:
            return self.send_json(503,{'error':str(error)})
        except Exception:
            return self.send_json(500,{'error':'Не удалось завершить проверку.'})
        self.send_json(200,result)

    def log_message(self,format,*args):
        pass


def serve(port=8765,host='127.0.0.1',backend='compact',weights=None,head=HEAD_FILE,open_ui=False):
    if host not in LOCAL:
        raise ValueError('Разрешён только localhost или 127.0.0.1.')
    configured = type('LocalHandler',(Handler,),dict(backend=backend,weights=weights,head=head))
    with ThreadingHTTPServer(('127.0.0.1',port),configured) as server:
        url = f'http://localhost:{server.server_port}/'
        print(f'Spanver  {url}  ({backend})',flush=True)
        if open_ui:
            import webbrowser
            webbrowser.open(url)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
