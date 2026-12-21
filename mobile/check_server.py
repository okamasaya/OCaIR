import threading
from http.client import HTTPConnection
from serve import Studio, ThreadingHTTPServer, route, html
with ThreadingHTTPServer(('127.0.0.1',0),Studio) as server:
    threading.Thread(target=server.serve_forever,daemon=True).start()
    for method,path,status in [('GET',route,200),('GET','/',404),('POST',route,501)]:
        c=HTTPConnection(*server.server_address)
        c.request(method,path)
        r=c.getresponse()
        assert r.status==status
        if status==200:
            assert r.read()==html
        c.close()
    server.shutdown()
print('PASS')
