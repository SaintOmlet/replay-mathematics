"""Loopback-only account preview using the same WSGI app as public hosting."""
import argparse
from pathlib import Path
from socketserver import ThreadingMixIn
import webbrowser
from wsgiref.simple_server import make_server,WSGIServer,WSGIRequestHandler

from .storage import StudyStore
from .wsgi import ReplayApplication

ROOT=Path(__file__).resolve().parents[1]


class PreviewServer(ThreadingMixIn,WSGIServer):
    daemon_threads=True


class QuietHandler(WSGIRequestHandler):
    def log_message(self,*args):pass


def create_server(port,directory):
    directory=Path(directory).resolve()
    if directory==ROOT/'data':raise ValueError('Use a separate pilot data directory')
    server=make_server('127.0.0.1',port,None,server_class=PreviewServer,handler_class=QuietHandler)
    try:
        origin='http://127.0.0.1:'+str(server.server_port)
        app=ReplayApplication(StudyStore(directory,max_bytes=128*1024*1024),origin,allow_http_loopback=True)
        server.set_app(app)
        return server
    except Exception:
        server.server_close();raise


def main():
    parser=argparse.ArgumentParser(description='Preview Replay accounts on this computer')
    parser.add_argument('--port',type=int,default=8766)
    parser.add_argument('--data-dir',type=Path,default=ROOT/'data'/'pilot')
    parser.add_argument('--open-browser',action='store_true')
    args=parser.parse_args()
    if not 0<=args.port<=65535:parser.error('Invalid port')
    with create_server(args.port,args.data_dir) as server:
        url='http://127.0.0.1:'+str(server.server_port)
        print('Replay pilot: '+url,flush=True)
        if args.open_browser:webbrowser.open(url)
        try:server.serve_forever()
        except KeyboardInterrupt:pass


if __name__=='__main__':main()
