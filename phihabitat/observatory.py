"""Loopback-only synthetic research UI. No equipment or outside integrations."""
import argparse
from functools import partial
from http.server import BaseHTTPRequestHandler,HTTPServer
import json
from pathlib import Path
import sqlite3

from .core import canonical,PROFILES
from .habitat import run,STATIONS
from .contracts import CONTRACTS
from .journal import Journal

HOST="127.0.0.1"
ROOT=Path(__file__).resolve().parents[1]
TYPES={".js":"text/javascript; charset=utf-8",".css":"text/css; charset=utf-8",".html":"text/html; charset=utf-8"}


def unique(items):
    result={}
    for k,v in items:
        if k in result: raise ValueError("Duplicate request field")
        result[k]=v
    return result


class LocalServer(HTTPServer):
    def get_request(self):
        sock,loc=super().get_request()
        sock.settimeout(4)
        return sock,loc


class API(BaseHTTPRequestHandler):
    def __init__(self,*args,path,assets,**kwargs):
        self.path_db,self.assets=path,assets
        super().__init__(*args,**kwargs)
    def log_message(self,*_): pass
    def host(self): return f"{HOST}:{self.server.server_port}"
    def answer(self,status,data,ctype="application/json; charset=utf-8"):
        raw=data if type(data) is bytes else canonical(data)
        self.send_response(status)
        self.send_header("Content-Type",ctype)
        self.send_header("Content-Length",str(len(raw)))
        self.send_header("Cache-Control","no-store")
        self.send_header("X-Content-Type-Options","nosniff")
        self.send_header("Content-Security-Policy","default-src 'none'; script-src 'self'; style-src 'self'; connect-src 'self'; img-src 'self' data:; base-uri 'none'; frame-ancestors 'none'; form-action 'self'")
        self.end_headers()
        self.wfile.write(raw)

    def do_GET(self):
        if self.headers.get("Host")!=self.host():
            return self.answer(403,{"error":"Local host required"})
        if self.path=="/api/models":
            return self.answer(200,dict(profiles=PROFILES,stations=STATIONS,contracts=CONTRACTS))
        if self.path=="/api/history":
            try:
                with Journal(self.path_db) as j:
                    return self.answer(200,{"history":j.history()})
            except (sqlite3.DatabaseError,ValueError,KeyError,TypeError):
                return self.answer(409,{"error":"Journal custody did not validate"})
        if self.path in self.assets:
            return self.answer(200,*self.assets[self.path])
        return self.answer(404,{"error":"Not found"})

    def do_POST(self):
        if self.headers.get("Host")!=self.host() or self.headers.get("Origin")!="http://"+self.host():
            return self.answer(403,{"error":"Local same-origin request required"})
        if self.path!="/api/run":return self.answer(404,{"error":"Not found"})
        lengths=self.headers.get_all("Content-Length") or []
        if (len(lengths)!=1 or not lengths[0].isascii() or not lengths[0].isdigit()
                or len(lengths[0])>4 or not 0<int(lengths[0])<=2048
                or self.headers.get("Transfer-Encoding") is not None
                or self.headers.get_content_type()!="application/json"):
            return self.answer(400,{"error":"Bounded JSON only"})
        try:
            request=json.loads(self.rfile.read(int(lengths[0])).decode("utf-8"),object_pairs_hook=unique)
            result=run(request)
            with Journal(self.path_db) as j:j.put(result)
        except (ValueError,TypeError,KeyError,RecursionError,TimeoutError,sqlite3.DatabaseError):
            return self.answer(422,{"error":"Simulation refused: invalid input, accounting, or journal constraint."})
        return self.answer(200,result)


def make_server(port,path,studio=None):
    assets={}
    if studio is not None:
        root=Path(studio)
        assets["/"]=((root/"index.html").read_bytes(),TYPES[".html"])
        for file in (root/"assets").glob("*"):
            if file.is_file() and not file.is_symlink() and file.suffix in TYPES and file.stat().st_size<=4*1024*1024:
                assets["/assets/"+file.name]=(file.read_bytes(),TYPES[file.suffix])
    return LocalServer((HOST,port),partial(API,path=path,assets=assets))


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--port",type=int,default=8768)
    p.add_argument("--journal",type=Path,default=Path.home()/".phihabitat"/"research.sqlite")
    args=p.parse_args()
    args.journal.parent.mkdir(parents=True,exist_ok=True)
    with make_server(args.port,args.journal,ROOT/"studio/dist") as srv:
        print(f"Local synthetic research: http://{HOST}:{srv.server_port}/",flush=True)
        try:srv.serve_forever()
        except KeyboardInterrupt:pass


if __name__=="__main__":main()
