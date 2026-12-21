"""NEXUS CONTROL — local-first tablet dashboard (Python 3.10+)."""
import argparse, copy, hmac, http.server, json, os, platform, secrets, ssl
import subprocess, threading, time, urllib.parse, urllib.request, urllib.error, webbrowser
from pathlib import Path
from http.cookies import SimpleCookie
ROOT = Path(__file__).resolve().parent
OS = platform.system()
COLORS = {'violet','cyan','green','orange','pink','blue','red','neutral'}
MEDIA = {'prev','play','next','up','down','mute','mic'}
URLS = {'http','https','steam','com.epicgames.launcher','spotify','discord'}
MAX_BODY = 65536
def tile(id, name, kind, target='', color='violet', **kw):
    return dict(id=id,name=name,kind=kind,target=target,color=color,**kw)
DEFAULT = [
    tile('spotify','Spotify','url','https://open.spotify.com','green'),
    tile('prev','Zurück','media','prev','green'),tile('play','Play / Pause','media','play','green'),
    tile('next','Weiter','media','next','green'),
    tile('up','Lauter','media','up','cyan'),tile('down','Leiser','media','down','cyan'),
    tile('mute','Ton stumm','media','mute','cyan'),tile('mic','PC-Mikrofon','media','mic','cyan'),
    tile('steam','Steam','url','steam://open/games','blue'),tile('youtube','YouTube','url','https://youtube.com','red'),
    tile('twitch','Twitch','url','https://dashboard.twitch.tv','violet'),tile('discord','Discord','url','https://discord.com/app','blue'),
    tile('stream','Stream','obs','stream','red'),tile('record','Aufnahme','obs','record','orange'),
    tile('chat','Chat-Nachricht','twitch','chat','violet'),tile('title','Streamtitel','twitch','title','violet'),
]
class Problem(Exception):
    def __init__(self,msg,status=400): super().__init__(msg); self.status=status
def cmd(*args):
    try: return subprocess.run(args,check=True,timeout=10,capture_output=True,text=True).stdout.strip()
    except FileNotFoundError: raise Problem(f'Benötigtes Programm fehlt: {args[0]}')
    except subprocess.CalledProcessError: raise Problem(f'{args[0]} konnte den Befehl nicht ausführen.')
    except subprocess.TimeoutExpired: raise Problem('Zeitüberschreitung beim Programm.')
def launch(*args):
    try:
        process=subprocess.Popen(args,stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        threading.Thread(target=process.wait,daemon=True).start()
    except OSError: raise Problem(f'Programm konnte nicht gestartet werden: {args[0]}')
def open_target(value):
    scheme=urllib.parse.urlsplit(value).scheme.lower()
    if scheme not in URLS: raise Problem('URL-Protokoll nicht erlaubt.')
    if scheme in ('http','https') and not urllib.parse.urlsplit(value).hostname: raise Problem('Ungültige Webseite.')
    if OS=='Windows': os.startfile(value)
    elif OS=='Darwin': launch('open',value)
    else: launch('xdg-open',value)
def open_app(value):
    p=Path(value).expanduser()
    if not p.is_absolute() or not p.exists(): raise Problem('Absoluter Pfad auf dem PC erforderlich.')
    if OS=='Windows': os.startfile(str(p))
    elif OS=='Darwin': launch('open',str(p))
    else: launch(str(p)) if p.is_file() and os.access(p,os.X_OK) and p.suffix!='.desktop' else launch('xdg-open',str(p))
def sound(value):
    p=Path(value).expanduser()
    if not p.is_absolute() or not p.is_file(): raise Problem('Sounddatei auf dem PC nicht gefunden.')
    if OS=='Windows' and p.suffix.lower()=='.wav':
        import winsound
        winsound.PlaySound(str(p),winsound.SND_FILENAME|winsound.SND_ASYNC)
    elif OS=='Darwin': launch('afplay',str(p))
    elif OS=='Linux' and p.suffix.lower() in ('.wav','.ogg','.flac'): launch('paplay',str(p))
    else:
        try: import pygame
        except ImportError: raise Problem('Für dieses Soundformat bitte das optionale Paket pygame installieren.')
        if not pygame.mixer.get_init(): pygame.mixer.init()
        pygame.mixer.Sound(str(p)).play()
def media(action,store):
    if action not in MEDIA: raise Problem('Unbekannte Medienaktion.')
    if OS=='Windows':
        if action=='mic':
            try:
                import comtypes
                comtypes.CoInitialize()
                try:
                    from pycaw.pycaw import AudioUtilities, IAudioEndpointVolume
                    from ctypes import cast, POINTER
                    from comtypes import CLSCTX_ALL
                    dev=AudioUtilities.GetMicrophone()
                    ep=dev.EndpointVolume if hasattr(dev,'EndpointVolume') else cast(dev.Activate(IAudioEndpointVolume._iid_,CLSCTX_ALL,None),POINTER(IAudioEndpointVolume))
                    ep.SetMute(not ep.GetMute(),None)
                finally: comtypes.CoUninitialize()
            except ImportError: raise Problem('Systemmikrofon: Windows-Zusatzpaket pycaw installieren oder OBS-Mikrofon nutzen.')
        else:
            import ctypes
            k={'play':0xB3,'next':0xB0,'prev':0xB1,'up':0xAF,'down':0xAE,'mute':0xAD}[action]
            ctypes.windll.user32.keybd_event(k,0,0,0); ctypes.windll.user32.keybd_event(k,0,2,0)
    elif OS=='Darwin':
        if action in ('play','next','prev'):
            cmd('osascript','-e','tell application "Spotify" to '+{'play':'playpause','next':'next track','prev':'previous track'}[action])
        elif action=='mic':
            v=int(cmd('osascript','-e','input volume of (get volume settings)'))
            if v: store.cfg['last_mic']=v; store.save()
            cmd('osascript','-e',f"set volume input volume {0 if v else store.cfg.get('last_mic',50)}")
        else: cmd('osascript','-e',{'up':'set volume output volume ((output volume of (get volume settings)) + 5)','down':'set volume output volume ((output volume of (get volume settings)) - 5)','mute':'set volume output muted not (output muted of (get volume settings))'}[action])
    elif OS=='Linux':
        if action in ('play','next','prev'): cmd('playerctl','--player=spotify,%any',{'play':'play-pause','next':'next','prev':'previous'}[action])
        elif action=='mic': cmd('pactl','set-source-mute','@DEFAULT_SOURCE@','toggle')
        elif action=='mute': cmd('pactl','set-sink-mute','@DEFAULT_SINK@','toggle')
        else: cmd('pactl','set-sink-volume','@DEFAULT_SINK@','+5%' if action=='up' else '-5%')
    else: raise Problem('Dieses Betriebssystem wird nicht unterstützt.')
def obs(settings,action,value=''):
    try: import obsws_python
    except ImportError: raise Problem('OBS-Erweiterung fehlt. Installiere requirements.txt.')
    with obsws_python.ReqClient(host='127.0.0.1',port=settings['port'],password=settings['password'],timeout=4) as c:
        if action=='status':
            scenes=c.get_scene_list()
            return dict(scenes=[s['sceneName'] for s in scenes.scenes],active=scenes.current_program_scene_name,inputs=[s['inputName'] for s in c.get_input_list().inputs],stream=c.get_stream_status().output_active,record=c.get_record_status().output_active)
        if action=='scene': c.set_current_program_scene(value)
        elif action=='mic': c.toggle_input_mute(value)
        elif action=='stream': c.toggle_stream()
        elif action=='record': c.toggle_record()
        else: raise Problem('Unbekannte OBS-Aktion.')
def twitch_request(path,token,client='',body=None,method='GET'):
    base='https://id.twitch.tv/oauth2/' if not client else 'https://api.twitch.tv/helix/'
    headers={'Authorization':('OAuth ' if not client else 'Bearer ')+token}
    if client: headers['Client-Id']=client
    if body is not None: headers['Content-Type']='application/json'
    req=urllib.request.Request(base+path,data=json.dumps(body).encode() if body is not None else None,headers=headers,method=method)
    try:
        with urllib.request.urlopen(req,timeout=8) as r:
            raw=r.read(1000000); return json.loads(raw) if raw else {}
    except urllib.error.HTTPError as e: raise Problem(f'Twitch API: HTTP {e.code}. Token/Berechtigungen prüfen.')
    except urllib.error.URLError: raise Problem('Twitch ist aktuell nicht erreichbar.')
def twitch_validate(token):
    if not token: raise Problem('Twitch-Token fehlt.')
    r=twitch_request('validate',token)
    if not r.get('user_id') or not r.get('client_id'): raise Problem('Ein Benutzer-Access-Token ist erforderlich.')
    return r
def twitch_action(token,action,value):
    r=twitch_validate(token); uid=r['user_id']; client=r['client_id']; scopes=r.get('scopes',[])
    if action=='chat':
        if 'user:write:chat' not in scopes: raise Problem('Twitch-Berechtigung user:write:chat fehlt.')
        if not 1<=len(value)<=500: raise Problem('Chatnachricht: 1–500 Zeichen.')
        ans=twitch_request('chat/messages',token,client,dict(broadcaster_id=uid,sender_id=uid,message=value),'POST')
        if not ans.get('data') or not ans['data'][0].get('is_sent'): raise Problem('Twitch hat die Nachricht nicht gesendet.')
    elif action=='title':
        if not any(x in scopes for x in ('channel:manage:broadcast','user:edit:broadcast')): raise Problem('Twitch-Berechtigung channel:manage:broadcast fehlt.')
        if not 1<=len(value)<=140: raise Problem('Streamtitel: 1–140 Zeichen.')
        twitch_request('channels?'+urllib.parse.urlencode({'broadcaster_id':uid}),token,client,{'title':value},'PATCH')
    else: raise Problem('Unbekannte Twitch-Aktion.')
class Store:
    def __init__(self,path):
        self.path=Path(path); self.path.parent.mkdir(parents=True,exist_ok=True)
        self.lock=threading.RLock(); self.sessions={}; self.failures=[]
        if self.path.exists(): self.cfg=json.loads(self.path.read_text(encoding='utf-8'))
        else:
            self.cfg=dict(password=secrets.token_urlsafe(24),buttons=copy.deepcopy(DEFAULT),obs=dict(port=4455,password=''),twitch='',columns=6)
            self.save()
    def save(self):
        with self.lock:
            tmp=self.path.with_suffix('.tmp')
            fd=os.open(tmp,os.O_WRONLY|os.O_CREAT|os.O_TRUNC,0o600)
            with os.fdopen(fd,'w',encoding='utf-8') as fp: json.dump(self.cfg,fp,ensure_ascii=False,indent=2)
            tmp.replace(self.path)
    def login(self,password):
        with self.lock:
            now=time.time(); self.failures=[x for x in self.failures if now-x<300]
            if len(self.failures)>=8: raise Problem('Zu viele Versuche. Bitte 5 Minuten warten.',429)
            if not isinstance(password,str) or not hmac.compare_digest(password.encode(),self.cfg['password'].encode()):
                self.failures.append(now); raise Problem('Falscher Zugangscode.',401)
            self.failures=[]; self.sessions={k:v for k,v in self.sessions.items() if v[1]>now}
            key=secrets.token_urlsafe(32); csrf=secrets.token_urlsafe(24)
            self.sessions[key]=(csrf,now+86400*7); return key,csrf
    def validate_button(self,d):
        name=str(d.get('name','')).strip(); kind=d.get('kind'); target=str(d.get('target','')).strip()
        color=d.get('color','violet')
        if not 1<=len(name)<=48 or color not in COLORS or len(target)>2048: raise Problem('Name, Farbe oder Ziel ungültig.')
        if kind not in ('url','app','sound','media','obs','macro','twitch'): raise Problem('Ungültiger Typ.')
        action=str(d.get('action','')); steps=d.get('steps',[])
        if kind=='url' and urllib.parse.urlsplit(target).scheme.lower() not in URLS: raise Problem('Ungültiges URL-Protokoll.')
        if kind in ('app','sound') and not Path(target).expanduser().is_absolute(): raise Problem('Absoluter PC-Pfad erforderlich.')
        if kind=='media' and target not in MEDIA: raise Problem('Ungültige Medienaktion.')
        if kind=='obs' and target not in ('stream','record','scene','mic'): raise Problem('Ungültige OBS-Aktion.')
        if kind=='twitch' and target not in ('chat','title'): raise Problem('Ungültige Twitch-Aktion.')
        if kind=='macro':
            if not isinstance(steps,list) or not 1<=len(steps)<=8 or any(not isinstance(s,str) or s not in {b['id'] for b in self.cfg['buttons']} for s in steps): raise Problem('Makro benötigt 1–8 vorhandene Buttons.')
        else: steps=[]
        return dict(id=d.get('id') or secrets.token_hex(8),name=name,kind=kind,target=target,color=color,action=action[:500],steps=steps)
    def plan(self,ident,buttons=None):
        lookup={b['id']:b for b in (buttons if buttons is not None else self.cfg['buttons'])}; out=[]
        def visit(i,path):
            if i in path or len(path)>4: raise Problem('Makro enthält einen Zyklus oder ist zu tief verschachtelt.')
            if i not in lookup: raise Problem('Makro verweist auf einen fehlenden Button.')
            b=lookup[i]
            if b['kind']=='macro':
                for s in b['steps']: visit(s,path+[i])
            else: out.append(b)
            if len(out)>24: raise Problem('Makro hat zu viele Aktionen (max. 24).')
        visit(ident,[])
        return copy.deepcopy(out)
    def execute(self,ident,value=''):
        with self.lock:
            plan=self.plan(ident); settings=copy.deepcopy(self.cfg['obs']); token=self.cfg['twitch']
        for b in plan:
            k,t=b['kind'],b['target']; a=b.get('action','')
            if k=='url': open_target(t)
            elif k=='app': open_app(t)
            elif k=='sound': sound(t)
            elif k=='media': media(t,self)
            elif k=='obs': obs(settings,t,a)
            elif k=='twitch': twitch_action(token,t,a or value)
            time.sleep(.10)
class Server(http.server.ThreadingHTTPServer):
    daemon_threads=True
    def __init__(self,addr,store,secure=False,allowed_host=None):
        self.store=store; self.secure=secure; self.allowed_host=allowed_host; self.action_lock=threading.Lock()
        super().__init__(addr,Handler)
class Handler(http.server.BaseHTTPRequestHandler):
    def setup(self):
        super().setup(); self.connection.settimeout(20)
    def log_message(self,fmt,*args): pass
    def send(self,status,data,mime='application/json; charset=utf-8',cookie=None):
        if not isinstance(data,bytes): data=json.dumps(data,ensure_ascii=False).encode()
        self.send_response(status); self.send_header('Content-Type',mime); self.send_header('Content-Length',str(len(data)))
        self.send_header('Cache-Control','no-store'); self.send_header('X-Content-Type-Options','nosniff')
        self.send_header('X-Frame-Options','DENY'); self.send_header('Referrer-Policy','no-referrer')
        self.send_header('Content-Security-Policy',"default-src 'self'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'; form-action 'self'; style-src 'self'; script-src 'self'; img-src 'self' data:")
        if cookie: self.send_header('Set-Cookie',cookie)
        self.end_headers(); self.wfile.write(data)
    def origin_check(self):
        # Browser checks are defense-in-depth; access still needs session and CSRF.
        host=self.headers.get('Host','')
        if self.server.allowed_host:
            allowed=host==self.server.allowed_host
        else:
            hostname=urllib.parse.urlsplit('//'+host).hostname or ''
            allowed=hostname in ('localhost','127.0.0.1') or hostname.endswith('.ts.net')
        if not allowed: raise Problem('Unzulässiger Host.',403)
        # Public, inert HTML only. No account data or commands on this route.
        if (self.command == 'GET' and urllib.parse.urlsplit(self.path).path == '/'
                and self.headers.get('Sec-Fetch-Mode') == 'navigate'
                and self.headers.get('Sec-Fetch-Dest') == 'document'):
            return
        if self.headers.get('Sec-Fetch-Site') in ('cross-site','same-site'): raise Problem('Fremde Webseite blockiert.',403)
        origin=self.headers.get('Origin')
        if origin and urllib.parse.urlsplit(origin).netloc!=host: raise Problem('Fremder Ursprung blockiert.',403)
    def session(self):
        try:
            c=SimpleCookie(self.headers.get('Cookie','')); key=c['nexus'].value
        except (KeyError,ValueError): return None,None
        with self.server.store.lock:
            s=self.server.store.sessions.get(key)
            return (key,s[0]) if s and s[1]>time.time() else (None,None)
    def cookie(self,key,maxage=604800):
        return f'nexus={key}; Path=/; HttpOnly; SameSite=Strict; Max-Age={maxage}'+('; Secure' if self.server.secure or self.headers.get('X-Forwarded-Proto')=='https' else '')
    def body(self):
        if self.headers.get_content_type()!='application/json': raise Problem('JSON erforderlich.',415)
        n=int(self.headers.get('Content-Length','0'))
        if not 0<n<=MAX_BODY: raise Problem('Anfrage zu groß oder leer.',413)
        try: d=json.loads(self.rfile.read(n))
        except (UnicodeError,ValueError): raise Problem('Ungültiges JSON.')
        if not isinstance(d,dict): raise Problem('JSON-Objekt erforderlich.')
        return d
    def do_GET(self): self.handle_request(False)
    def do_POST(self): self.handle_request(True)
    def handle_request(self,post):
        try:
            self.origin_check(); path=urllib.parse.urlsplit(self.path).path; store=self.server.store
            key,csrf=self.session()
            if not post and path in ('/','/style.css','/app.js','/manifest.webmanifest','/icon.svg'):
                fname={'/':'index.html','/style.css':'style.css','/app.js':'app.js','/manifest.webmanifest':'manifest.webmanifest','/icon.svg':'icon.svg'}[path]
                mime={'html':'text/html','css':'text/css','js':'application/javascript','webmanifest':'application/manifest+json','svg':'image/svg+xml'}[fname.split('.')[-1]]
                return self.send(200,ASSETS[fname].encode('utf-8'),mime+'; charset=utf-8')
            if path=='/api/login' and post:
                k,c=store.login(self.body().get('password')); return self.send(200,{'csrf':c},cookie=self.cookie(k))
            if path=='/api/session' and not post: return self.send(200,{'authenticated':bool(key),'csrf':csrf})
            if not key: raise Problem('Bitte anmelden.',401)
            if post and not hmac.compare_digest(self.headers.get('X-Nexus-CSRF','').encode(),csrf.encode()): raise Problem('CSRF-Schutz: Seite neu laden.',403)
            if not post:
                if path=='/api/state':
                    with store.lock: result=dict(buttons=copy.deepcopy(store.cfg['buttons']),columns=store.cfg['columns'],os=OS,obsPort=store.cfg['obs']['port'],twitchConfigured=bool(store.cfg['twitch']))
                elif path=='/api/obs': result=obs(copy.deepcopy(store.cfg['obs']),'status')
                else: raise Problem('Nicht gefunden.',404)
                return self.send(200,result)
            d=self.body()
            if path=='/api/logout':
                with store.lock: store.sessions.pop(key,None)
                return self.send(200,{'ok':True},cookie=self.cookie('',0))
            if path in ('/api/execute','/api/obs-action'):
                if not self.server.action_lock.acquire(blocking=False): raise Problem('Eine Aktion läuft bereits. Bitte warten.',409)
                try:
                    if path=='/api/execute': store.execute(str(d.get('id','')),str(d.get('value',''))[:500])
                    else:
                        a=d.get('action')
                        if a not in ('scene','mic'): raise Problem('Unzulässige OBS-Aktion.')
                        obs(copy.deepcopy(store.cfg['obs']),a,str(d.get('target',''))[:500])
                finally: self.server.action_lock.release()
            elif path=='/api/twitch':
                token=str(d.get('token','')).strip()
                if len(token)>2048: raise Problem('Token zu lang.')
                info=twitch_validate(token) if token else {}
                with store.lock: store.cfg['twitch']=token; store.save()
                return self.send(200,{'ok':True,'login':info.get('login','')})
            else:
                with store.lock:
                    buttons=store.cfg['buttons']
                    if path=='/api/button':
                        b=store.validate_button(d); old=next((x for x in buttons if x['id']==b['id']),None)
                        if d.get('id') and not old: raise Problem('Button nicht gefunden.',404)
                        new=[b if x['id']==b['id'] else x for x in buttons] if old else buttons+[b]
                        if len(new)>120: raise Problem('Maximal 120 Buttons.')
                        for x in new: store.plan(x['id'],new)
                        store.cfg['buttons']=new
                    elif path=='/api/delete':
                        ident=d.get('id')
                        if any(ident in b.get('steps',[]) for b in buttons): raise Problem('Button wird noch in einem Makro verwendet.')
                        store.cfg['buttons']=[b for b in buttons if b['id']!=ident]
                    elif path=='/api/order':
                        ids=d.get('ids'); lookup={b['id']:b for b in buttons}
                        if not isinstance(ids,list) or not all(isinstance(x,str) for x in ids) or len(ids)!=len(lookup) or set(ids)!=set(lookup): raise Problem('Ungültige Reihenfolge.')
                        store.cfg['buttons']=[lookup[i] for i in ids]
                    elif path=='/api/layout':
                        n=int(d.get('columns',6))
                        if n not in (4,5,6,7,8): raise Problem('Ungültige Spaltenanzahl.')
                        store.cfg['columns']=n
                    elif path=='/api/obs-config':
                        port=int(d['port'])
                        if not 1<=port<=65535: raise Problem('Ungültiger Port.')
                        store.cfg['obs']['port']=port
                        if 'password' in d: store.cfg['obs']['password']=str(d['password'])[:512]
                    else: raise Problem('Nicht gefunden.',404)
                    store.save()
            return self.send(200,{'ok':True})
        except Problem as e: self.send(e.status,{'error':str(e)})
        except (ValueError,TypeError,KeyError): self.send(400,{'error':'Ungültige Eingabe.'})
        except Exception as e:
            print('Aktion fehlgeschlagen:',type(e).__name__,flush=True)
            self.send(502,{'error':'Aktion fehlgeschlagen. PC-Programm, Verbindung und Berechtigungen prüfen.'})
def main():
    p=argparse.ArgumentParser(description='NEXUS CONTROL')
    p.add_argument('--port',type=int,default=8765); p.add_argument('--bind',default='127.0.0.1')
    p.add_argument('--cert'); p.add_argument('--key'); p.add_argument('--host-header')
    p.add_argument('--data',default=str(Path.home()/'.nexus-control-v1'/'settings.json'))
    p.add_argument('--reset-code',action='store_true'); p.add_argument('--open',action='store_true',help='Panel beim Start im PC-Browser öffnen'); a=p.parse_args()
    if a.bind not in ('127.0.0.1','localhost') and not (a.cert and a.key and a.host_header):
        p.error('Nicht-lokale Bindung verlangt TLS-Zertifikat, Schlüssel und --host-header.')
    if bool(a.cert)!=bool(a.key): p.error('--cert und --key gemeinsam angeben.')
    store=Store(a.data)
    if a.reset_code: store.cfg['password']=secrets.token_urlsafe(24); store.save()
    server=Server((a.bind,a.port),store,bool(a.cert),a.host_header)
    if a.cert:
        context=ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER); context.minimum_version=ssl.TLSVersion.TLSv1_2
        context.load_cert_chain(a.cert,a.key); server.socket=context.wrap_socket(server.socket,server_side=True)
    print(f'NEXUS CONTROL | {"https" if a.cert else "http"}://{a.bind}:{server.server_port}\nZugangscode: {store.cfg["password"]}\nZum Beenden Strg+C',flush=True)
    print('NEXUS 1.0.4 | Tablet: private HTTPS-Adresse im Browser öffnen.',flush=True)
    if a.open or len(__import__('sys').argv)==1:
        url=f'{"https" if a.cert else "http"}://{a.bind}:{server.server_port}/'
        timer=threading.Timer(.5,webbrowser.open,args=(url,)); timer.daemon=True; timer.start()
    try: server.serve_forever()
    except KeyboardInterrupt: pass
    finally: server.server_close()
ASSETS = {
  "icon.svg": "<svg xmlns=\"http://www.w3.org/2000/svg\" width=\"192\" height=\"192\" viewBox=\"0 0 192 192\"><rect width=\"192\" height=\"192\" rx=\"40\" fill=\"#171526\"/><path d=\"M47 142V50h19l59 60V50h20v92h-20L67 82v60z\" fill=\"#a88fff\"/><path d=\"M145 50v92h-20v-30z\" fill=\"#5edbdc\"/></svg>\n",
  "style.css": ":root{color-scheme:dark;--bg:#090b13;--panel:#101420;--line:#252c40;--muted:#a1aac0;--text:#f4f4fa;--purple:#aa92ff;--cyan:#53e6dc;font-family:Inter,ui-sans-serif,system-ui,-apple-system,BlinkMacSystemFont,\"Segoe UI\",sans-serif}*{box-sizing:border-box}body{margin:0;background:radial-gradient(ellipse at 12% -10%,#251b42 0%,transparent 42%),radial-gradient(ellipse at 100% 5%,#102d39 0%,transparent 35%),var(--bg);color:var(--text);min-height:100vh}button,input,select{font:inherit;color:inherit}button{border:1px solid var(--line);border-radius:11px;background:#1a2030;min-height:44px;padding:9px 14px;cursor:pointer;font-weight:650;transition:background .15s,transform .15s,border .15s}button:hover{background:#272e43;border-color:#69718d}button:active{transform:scale(.97)}button:focus-visible,input:focus-visible,select:focus-visible{outline:2px solid var(--cyan);outline-offset:3px}button:disabled{opacity:.5;cursor:wait}input,select{width:100%;display:block;background:#0d101b;border:1px solid #343b50;border-radius:10px;padding:12px;margin:6px 0 15px;min-height:45px}label{font-size:.86rem;color:#c6cede;font-weight:600}h1,h2,h3,p{margin:0}h2{font-size:1.16rem}h3{font-size:.95rem;margin-bottom:10px}p{color:var(--muted);font-size:.88rem;line-height:1.5}.shell{max-width:1450px;padding:24px clamp(14px,3vw,42px);margin:auto}.top,.brand,.tools,.overview,.overview-right,.deck-heading,.dialog-head,.dialog-actions{display:flex;align-items:center;gap:12px}.top,.overview,.deck-heading,.dialog-head{justify-content:space-between}.brand{gap:13px}.mark{width:46px;height:46px;display:grid;place-items:center;font-size:27px;font-weight:900;color:#111020;border-radius:13px;background:linear-gradient(135deg,#d0beff,#8d6aff 60%,#5de4e4);box-shadow:0 0 25px #9f82ff42}.brand h1{font-size:clamp(16px,2.4vw,25px);letter-spacing:.07em;font-weight:850;white-space:nowrap}.brand h1 span{color:var(--purple)}.brand p{font-size:9px;letter-spacing:.14em;font-weight:650}.tools{gap:8px;flex-wrap:wrap;justify-content:flex-end}.icon{width:44px;padding:0;font-size:20px}.connection{font-size:.78rem;color:#c3cddf;display:flex;align-items:center;gap:7px;padding:7px}.connection i{display:block;width:8px;height:8px;border-radius:50%;background:#eebd66}.connection i.online{background:#48e5a5;box-shadow:0 0 10px #48e5a5}.connection i.offline{background:#ff717f}.primary{background:#9e83fb;color:#120c25;border-color:#bca9ff}.primary:hover{background:#baabff;color:#120c25}.overview{background:linear-gradient(115deg,#19172c,#111c2a);border:1px solid #36324e;border-radius:18px;padding:23px;margin:25px 0 25px;gap:20px}.overview h2{font-size:clamp(23px,3.8vw,34px);letter-spacing:-.04em;margin:4px 0}.eyebrow{font-size:10px;font-weight:800;letter-spacing:.17em;color:#baa8ff}.overview-right{gap:25px;flex-wrap:wrap}.metrics{display:grid;gap:5px;min-width:76px}.metrics span{font-size:10px;letter-spacing:.12em;color:#9da6c1;font-weight:700}.metrics strong{font-size:14px}.deck-heading{margin:0 0 13px}.deck-heading p{font-size:.78rem;margin-top:3px}.deck{display:grid;grid-template-columns:repeat(6,minmax(0,1fr));gap:11px}.deck[data-columns=\"4\"]{grid-template-columns:repeat(4,minmax(0,1fr))}.deck[data-columns=\"5\"]{grid-template-columns:repeat(5,minmax(0,1fr))}.deck[data-columns=\"7\"]{grid-template-columns:repeat(7,minmax(0,1fr))}.deck[data-columns=\"8\"]{grid-template-columns:repeat(8,minmax(0,1fr))}.tile{--accent:#ad93ff;--shade:#211b37;position:relative;display:flex;flex-direction:column;justify-content:space-between;align-items:flex-start;min-height:106px;aspect-ratio:1.43;padding:13px 12px;border:1px solid #30364b;border-radius:13px;overflow:hidden;background:linear-gradient(145deg,var(--shade),#141824 75%)}.tile:hover{background:linear-gradient(145deg,var(--shade),#262d3e);border-color:var(--accent)}.tile[data-color=\"green\"]{--accent:#5ae8a4;--shade:#17332c}.tile[data-color=\"cyan\"]{--accent:#57e2eb;--shade:#13313e}.tile[data-color=\"orange\"]{--accent:#ffc383;--shade:#392b24}.tile[data-color=\"pink\"]{--accent:#f5a1d9;--shade:#352239}.tile[data-color=\"blue\"]{--accent:#8ebdff;--shade:#202d49}.tile[data-color=\"red\"]{--accent:#ff8b93;--shade:#40232b}.tile[data-color=\"neutral\"]{--accent:#d8ddea;--shade:#29303e}.tile-symbol{font-size:29px;font-weight:500;line-height:1;color:var(--accent)}.tile-name{font-size:clamp(11px,1.3vw,15px);font-weight:750;line-height:1.15;overflow-wrap:anywhere;max-width:100%;text-align:left}.tile-type{font-size:10px;color:#a8afc2;line-height:1.2}.tile .action-area{display:flex;flex-direction:column;gap:4px;max-width:100%}.tile.editing{aspect-ratio:auto;min-height:145px;touch-action:none;cursor:grab}.tile.dragging{opacity:.45;border:2px dashed var(--accent)}.tile.drop{outline:2px solid var(--cyan)}.reorder{display:flex;gap:4px;width:100%;margin-top:5px}.reorder button{flex:1;padding:2px 3px;min-height:28px;font-size:12px}.obs-panel{background:#111522;border:1px solid var(--line);padding:17px;border-radius:16px;margin-top:22px}.obs-panel .deck-heading{margin:0}.obs-content{display:grid;grid-template-columns:1fr 1fr;gap:18px;margin-top:15px}.chips{display:flex;flex-wrap:wrap;gap:7px}.chips .active{border-color:var(--cyan);color:var(--cyan)}footer{display:flex;justify-content:space-between;align-items:center;gap:10px;margin-top:22px;padding:12px 0;border-top:1px solid var(--line);font-size:11px;color:#9ca8c1}#notice{font-size:13px;overflow-wrap:anywhere}#notice.error{color:#ff979e}#notice.success{color:#6be4ab}.login{margin:8vh auto;max-width:430px;background:#131726;border:1px solid #30364b;border-radius:20px;padding:28px}.login h2{margin:18px 0 8px;font-size:1.55rem}.login p{margin-bottom:20px}.login button{width:100%}.large{width:58px;height:58px;font-size:34px}dialog{border:1px solid #3c4561;background:#151a29;color:var(--text);border-radius:18px;width:min(95vw,490px);max-height:90vh;padding:22px;overflow:auto;box-shadow:0 18px 80px #000b}dialog::backdrop{background:#05070cbb;backdrop-filter:blur(4px)}.dialog-head{margin-bottom:20px}.dialog-actions{justify-content:flex-end;margin-top:14px}.hint{font-size:.79rem;margin:10px 0}.danger{color:#ff9da7;border-color:#6a3946}hr{border:0;border-top:1px solid var(--line);margin:18px 0}.macro-row{display:flex;gap:6px;align-items:center}.macro-row select{margin:5px 0}.macro-row button{min-width:40px;padding:4px}[hidden]{display:none!important}@media(max-width:850px){.deck,.deck[data-columns=\"7\"],.deck[data-columns=\"8\"]{grid-template-columns:repeat(5,minmax(0,1fr))}.overview-right{gap:12px}.tile{aspect-ratio:1.15}.top{flex-wrap:wrap}}@media(max-width:600px){.shell{padding:14px}.top{gap:10px}.brand p{display:none}.tools{gap:6px}.tools button span{display:none}.connection{padding:3px}.overview{padding:15px;margin:18px 0;align-items:flex-start;flex-direction:column;gap:13px}.overview-right{width:100%;justify-content:space-between}.deck,.deck[data-columns]{grid-template-columns:repeat(3,minmax(0,1fr));gap:8px}.tile{min-height:94px;padding:11px 9px;aspect-ratio:1.15}.obs-content{grid-template-columns:1fr}footer{align-items:flex-start}.tile-symbol{font-size:24px}}@media(max-width:360px){.deck,.deck[data-columns]{grid-template-columns:repeat(2,minmax(0,1fr))}}\n\n.startup-actions{display:grid;gap:10px;margin:18px 0}.startup-link{display:block;text-decoration:none;text-align:center;padding:12px;border:1px solid #bca9ff;border-radius:11px;font-weight:750}.startup-actions button{width:100%}\n",
  "app.js": "'use strict';\nconst $=id=>document.getElementById(id);\nlet csrf='',state={buttons:[],columns:6},editing=false,editId=null,promptId=null,busy=false,obsConnected=false,drag=null;\nconst kinds={url:'Webseite',app:'Programm / Spiel',media:'Audio',obs:'OBS',sound:'Soundboard',macro:'Makro',twitch:'Twitch'};\nconst choices={media:[['prev','Vorheriger Titel'],['play','Play / Pause'],['next','Nächster Titel'],['up','Lauter'],['down','Leiser'],['mute','Ton stumm'],['mic','PC-Mikrofon']],obs:[['stream','Stream umschalten'],['record','Aufnahme umschalten'],['scene','Szene wechseln'],['mic','Quelle stummschalten']],twitch:[['chat','Chat-Nachricht senden'],['title','Streamtitel ändern']]};\nconst symbol=b=>({media:{prev:'⏮',play:'⏯',next:'⏭',up:'♪+',down:'♪−',mute:'♩×',mic:'◉'},obs:{stream:'◉',record:'●',scene:'▤',mic:'◉'},url:{spotify:'♫',steam:'◈',youtube:'▶',twitch:'▣',discord:'☏'}}[b.kind]?.[b.kind==='url'?b.id:b.target]||{url:'↗',app:'◆',sound:'♫',macro:'ϟ',twitch:'▣'}[b.kind]||'◇');\nfunction notice(msg,kind=''){ $('notice').textContent=msg;$('notice').className=kind; }\nasync function api(path,body){\n const opts=body===undefined?{}:{method:'POST',headers:{'Content-Type':'application/json','X-Nexus-CSRF':csrf},body:JSON.stringify(body)};\n const ctl=new AbortController();let timeout=setTimeout(()=>ctl.abort(),path==='session'?5000:60000);\n try{\n  let r;\n  try{r=await fetch('/api/'+path,{...opts,signal:ctl.signal});}\n  catch{connection(false);throw Error('PC nicht erreichbar. NEXUS am Gaming-PC starten und richtige Host-Adresse öffnen.')}\n  if(!(r.headers.get('content-type')||'').includes('application/json'))throw Error('Diese Adresse liefert kein NEXUS-Host-API. Bitte PC-Host statt GitHub Pages öffnen.');\n  let j;try{j=await r.json()}catch{throw Error('Die Antwort des PC-Hosts ist ungültig.')}\n  if(!r.ok){if(r.status===401&&path!=='login')showLogin();throw Error(j.error||'Host-Fehler '+r.status);}\n  return j;\n }finally{clearTimeout(timeout)}\n}\nfunction connection(ok){$('dot').className=ok?'online':'offline';$('host').textContent=ok?'PC verbunden':'PC offline'}\nfunction showLogin(){$('startup').hidden=true;$('dashboard').hidden=true;$('tools').hidden=true;$('login').hidden=false;document.querySelectorAll('dialog[open]').forEach(x=>x.close());csrf='';}\nasync function refresh(){state=await api('state');connection(true);$('os').textContent=state.os;$('count').textContent=state.buttons.length;$('columns').value=state.columns;$('obs-port').value=state.obsPort;$('twitch-status').textContent=state.twitchConfigured?'Token gespeichert.':'Nicht verbunden.';render();}\nfunction showDashboard(){$('startup').hidden=true;$('login').hidden=true;$('tools').hidden=false;$('dashboard').hidden=false;}\nasync function safe(fn){try{await fn()}catch(e){if(!navigator.onLine)connection(false);notice(e.message,'error')}}\nfunction el(tag,cls,content){let e=document.createElement(tag);if(cls)e.className=cls;if(content!==undefined)e.textContent=content;return e}\nfunction makeButton(text,fn,cls){let b=el('button',cls,text);b.type='button';b.addEventListener('click',()=>safe(fn));return b}\nfunction render(){\n const deck=$('deck');deck.dataset.columns=state.columns;deck.replaceChildren();\n for(const [index,b] of state.buttons.entries()){\n  let item=el(editing?'div':'button','tile'+(editing?' editing':''));item.dataset.id=b.id;item.dataset.color=b.color||'violet';\n  if(!editing){item.type='button';item.setAttribute('aria-label',b.name);item.addEventListener('click',()=>safe(()=>execute(b)));}\n  item.append(el('div','tile-symbol',symbol(b)));\n  let label=el('div','action-area');label.append(el('span','tile-name',b.name),el('span','tile-type',kinds[b.kind]));item.append(label);\n  if(editing){\n   const controls=el('div','reorder');let prev=makeButton('←',()=>move(index,index-1),'');let next=makeButton('→',()=>move(index,index+1),'');\n   prev.disabled=index===0;next.disabled=index===state.buttons.length-1;prev.setAttribute('aria-label','Nach links verschieben');next.setAttribute('aria-label','Nach rechts verschieben');\n   controls.append(prev,makeButton('✎',()=>openEditor(b)),next);item.append(controls);item.addEventListener('pointerdown',e=>dragStart(e,item,index));\n  }deck.append(item);\n }\n $('edit').classList.toggle('primary',editing);$('edit').querySelector('span').textContent=editing?'Fertig':'Bearbeiten';$('subtitle').textContent=editing?'Ziehe Buttons an die richtige Stelle oder verwende die Pfeile.':'Tippe eine Aktion an, um sie am PC auszulösen.';\n}\nasync function move(from,to){if(to<0||to>=state.buttons.length||from===to)return;let ids=state.buttons.map(x=>x.id);ids.splice(to,0,ids.splice(from,1)[0]);await api('order',{ids});await refresh();notice('Reihenfolge gespeichert.','success')}\nfunction dragStart(e,item,index){if(e.button!==0||e.target.closest('button'))return;drag={item,index,x:e.clientX,y:e.clientY,active:false,to:index,pointer:e.pointerId};item.setPointerCapture(e.pointerId);}\n$('deck').addEventListener('pointermove',e=>{if(!drag||e.pointerId!==drag.pointer)return;if(!drag.active&&Math.hypot(e.clientX-drag.x,e.clientY-drag.y)<8)return;drag.active=true;drag.item.classList.add('dragging');document.querySelectorAll('.drop').forEach(x=>x.classList.remove('drop'));const t=document.elementFromPoint(e.clientX,e.clientY)?.closest('.tile');if(t){t.classList.add('drop');drag.to=state.buttons.findIndex(x=>x.id===t.dataset.id)}});\nfunction stopDrag(e,cancel=false){if(!drag||e.pointerId!==drag.pointer)return;const d=drag;drag=null;d.item.classList.remove('dragging');document.querySelectorAll('.drop').forEach(x=>x.classList.remove('drop'));if(d.active&&!cancel)safe(()=>move(d.index,d.to))}\n$('deck').addEventListener('pointerup',e=>stopDrag(e));$('deck').addEventListener('pointercancel',e=>stopDrag(e,true));\nasync function execute(b,value){\n if(busy)return notice('Eine Aktion läuft bereits.');\n if(b.kind==='twitch'&&!b.action&&value===undefined){promptId=b.id;$('prompt-title').textContent=b.target==='title'?'Streamtitel ändern':'Chat-Nachricht senden';$('prompt-value').value='';$('prompt-value').maxLength=b.target==='title'?140:500;$('prompt-dialog').showModal();return;}\n if(value===undefined&&(b.kind==='macro'||b.kind==='twitch'||b.kind==='obs'&&['stream','record'].includes(b.target))&&!confirm(b.name+' wirklich ausführen?'))return;\n busy=true;notice(b.name+' wird ausgeführt …');\n try{await api('execute',{id:b.id,value:value||''});notice(b.name+': Befehl ausgeführt / übergeben.','success');if(obsConnected&&(b.kind==='obs'||b.kind==='macro'))await refreshObs(false);}finally{busy=false}\n}\nfunction setOptions(select,items,value){select.replaceChildren();for(const [v,t] of items)select.add(new Option(t,v));if(value!==undefined)select.value=value}\nfunction addStep(value=''){let row=el('div','macro-row');let s=el('select');setOptions(s,[['','Button auswählen'],...state.buttons.filter(b=>b.id!==editId).map(b=>[b.id,b.name])],value);row.append(s,makeButton('×',()=>row.remove()));$('macro-steps').append(row)}\nfunction editorFields(target='',action='',steps=[]){\n const k=$('b-kind').value,selected=choices[k];$('target-wrap').hidden=!!selected||k==='macro';$('select-wrap').hidden=!selected;$('macro-wrap').hidden=k!=='macro';$('b-target').value=target;\n if(selected)setOptions($('b-select'),selected,target||selected[0][0]);\n $('target-label').textContent=k==='url'?'URL (auch Steam-Startlink)':'Absoluter Pfad auf dem PC';$('b-target').required=!selected&&k!=='macro';\n $('b-target').placeholder=k==='url'?'https://… oder steam://rungameid/…':'C:\\\\Games\\\\Spiel.exe oder /home/…';\n $('macro-steps').replaceChildren();if(k==='macro'){for(let id of steps.length?steps:[''])addStep(id)}\n $('b-action').value=action;updateExtra();\n $('button-hint').textContent={url:'Öffnet die Adresse auf dem PC, nicht auf dem Tablet.',app:'Pfad muss auf dem PC vorhanden sein. Keine Shell-Befehle.',sound:'WAV ist am kompatibelsten. Ausgabe über den PC.',macro:'Die ausgewählten Aktionen laufen nacheinander. Maximal 8 direkte Schritte.',obs:'OBS muss laufen und der WebSocket verbunden sein.',media:'Spotify bzw. Systemmedientasten; abhängig vom Betriebssystem.',twitch:'Ein eigener Twitch-Token mit passenden Rechten ist erforderlich.'}[k];\n}\nfunction updateExtra(){let k=$('b-kind').value,t=$('b-select').value;let shown=k==='twitch'||(k==='obs'&&['scene','mic'].includes(t));$('action-wrap').hidden=!shown;$('b-action').required=k==='obs'&&shown;$('action-label').firstChild.textContent=k==='obs'?'Exakter Szenen- oder Quellenname':'Vorgegebener Text (leer = beim Ausführen fragen)';}\nfunction openEditor(b){editId=b?.id||null;$('editor-title').textContent=b?'Button bearbeiten':'Button erstellen';$('b-name').value=b?.name||'';$('b-kind').value=b?.kind||'app';$('b-color').value=b?.color||'violet';$('delete').hidden=!b;editorFields(b?.target,b?.action,b?.steps);$('button-dialog').showModal();}\n$('b-kind').addEventListener('change',()=>editorFields());$('b-select').addEventListener('change',updateExtra);\n$('add-step').addEventListener('click',()=>{if($('macro-steps').children.length<8)addStep()});\n$('button-form').addEventListener('submit',e=>{e.preventDefault();safe(async()=>{let kind=$('b-kind').value;await api('button',{id:editId,name:$('b-name').value,kind,target:choices[kind]?$('b-select').value:$('b-target').value,action:$('b-action').value,color:$('b-color').value,steps:[...$('macro-steps').querySelectorAll('select')].map(x=>x.value).filter(Boolean)});$('button-dialog').close();await refresh();notice('Button gespeichert.','success')})});\n$('delete').addEventListener('click',()=>safe(async()=>{if(confirm('Button löschen?')){await api('delete',{id:editId});$('button-dialog').close();await refresh();notice('Button gelöscht.','success')}}));\n$('add').addEventListener('click',()=>openEditor());$('edit').addEventListener('click',()=>{editing=!editing;render()});\n$('settings').addEventListener('click',()=>$('settings-dialog').showModal());\n$('fullscreen').addEventListener('click',()=>safe(async()=>{if(document.fullscreenElement)await document.exitFullscreen();else if(document.documentElement.requestFullscreen)await document.documentElement.requestFullscreen();else notice('Vollbild auf diesem Gerät: Browser-Menü → Zum Home-Bildschirm.');}));\ndocument.querySelectorAll('.close').forEach(x=>x.addEventListener('click',()=>x.closest('dialog').close()));\n$('login-form').addEventListener('submit',e=>{e.preventDefault();safe(async()=>{let r=await api('login',{password:$('password').value});csrf=r.csrf;$('password').value='';await refresh();showDashboard();notice('PC verbunden.','success')})});\n$('logout').addEventListener('click',()=>safe(async()=>{await api('logout',{});showLogin();notice('Abgemeldet.')}));\n$('layout-form').addEventListener('submit',e=>{e.preventDefault();safe(async()=>{await api('layout',{columns:Number($('columns').value)});await refresh();notice('Layout gespeichert.','success')})});\n$('obs-form').addEventListener('submit',e=>{e.preventDefault();safe(async()=>{let d={port:Number($('obs-port').value)};if($('obs-password').value)d.password=$('obs-password').value;await api('obs-config',d);$('obs-password').value='';$('settings-dialog').close();await refreshObs(true)})});\n$('twitch-form').addEventListener('submit',e=>{e.preventDefault();safe(async()=>{let r=await api('twitch',{token:$('twitch-token').value});$('twitch-token').value='';await refresh();notice('Twitch verbunden: '+r.login,'success')})});\n$('twitch-remove').addEventListener('click',()=>safe(async()=>{await api('twitch',{token:''});await refresh();notice('Twitch getrennt.','success')}));\n$('prompt-form').addEventListener('submit',e=>{e.preventDefault();safe(async()=>{let b=state.buttons.find(x=>x.id===promptId),value=$('prompt-value').value;$('prompt-dialog').close();if(b)await execute(b,value)})});\nasync function refreshObs(report){try{let s=await api('obs');obsConnected=true;$('obs-indicator').textContent=s.stream?'LIVE':'Verbunden';$('obs-status').textContent=(s.stream?'LIVE':'Stream aus')+' · '+(s.record?'Aufnahme aktiv':'Aufnahme aus');$('obs-content').hidden=false;$('scenes').replaceChildren();$('inputs').replaceChildren();for(let x of s.scenes)$('scenes').append(makeButton(x,async()=>{await api('obs-action',{action:'scene',target:x});await refreshObs(false);notice('Szene gewechselt.','success')},x===s.active?'active':''));for(let x of s.inputs)$('inputs').append(makeButton('Mute: '+x,async()=>{await api('obs-action',{action:'mic',target:x});notice('Quelle umgeschaltet.','success')}));if(report)notice('OBS verbunden.','success')}catch(e){obsConnected=false;$('obs-indicator').textContent='Offline';$('obs-status').textContent=e.message;$('obs-content').hidden=true;if(report)notice(e.message,'error')}}\n$('obs-refresh').addEventListener('click',()=>refreshObs(true));\nsetInterval(async()=>{if(!$('dashboard').hidden){try{await api('state');connection(true)}catch{connection(false)}if(obsConnected)await refreshObs(false)}},15000);\nlet connecting=false;\nasync function connectHost(){\n if(connecting)return;\n connecting=true;$('retry').disabled=true;$('startup').hidden=false;\n $('startup-title').textContent='Mit NEXUS verbinden';$('startup-message').textContent='PC-Host wird geprüft …';\n try{\n  if(location.protocol==='file:'||location.hostname.endsWith('.github.io'))throw Error('Dies ist eine statische Webseite. Starte NEXUS auf dem Gaming-PC und öffne seine lokale oder private HTTPS-Adresse.');\n  let s=await api('session');\n  if(typeof s.authenticated!=='boolean')throw Error('Keine gültige NEXUS-Verbindung.');\n  if(s.authenticated){csrf=s.csrf;await refresh();showDashboard();notice('PC verbunden.','success')}\n  else{showLogin();notice('Bereit zur Verbindung.')}\n }catch(e){\n  $('dashboard').hidden=true;$('login').hidden=true;$('tools').hidden=true;$('startup').hidden=false;\n  $('startup-title').textContent='PC-Host nicht verbunden';$('startup-message').textContent=e.message;notice('Keine Verbindung.','error');\n }finally{connecting=false;$('retry').disabled=false}\n}\n$('retry').addEventListener('click',connectHost);connectHost();\n",
  "manifest.webmanifest": "{\"name\":\"NEXUS CONTROL\",\"short_name\":\"NEXUS\",\"start_url\":\"/\",\"scope\":\"/\",\"display\":\"standalone\",\"background_color\":\"#090b13\",\"theme_color\":\"#090b13\",\"icons\":[{\"src\":\"/icon.svg\",\"sizes\":\"any\",\"type\":\"image/svg+xml\",\"purpose\":\"any\"}]}\n",
  "index.html": "<!doctype html>\n<html lang=\"de\">\n<head><meta charset=\"utf-8\"><meta name=\"viewport\" content=\"width=device-width, initial-scale=1, viewport-fit=cover\"><meta name=\"theme-color\" content=\"#0a0c14\"><meta name=\"apple-mobile-web-app-capable\" content=\"yes\"><title>NEXUS CONTROL</title><link rel=\"icon\" href=\"./icon.svg\"><link rel=\"manifest\" href=\"./manifest.webmanifest\"><link rel=\"stylesheet\" href=\"./style.css\"><script defer src=\"./app.js\"></script></head>\n<body>\n<main class=\"shell\">\n<header class=\"top\"><div class=\"brand\"><div class=\"mark\">N</div><div><h1>NEXUS <span>CONTROL</span></h1><p>DEIN STREAM. DEINE STEUERUNG.</p></div></div><div class=\"tools\" id=\"tools\" hidden><span class=\"connection\"><i id=\"dot\"></i><span id=\"host\">Verbinde …</span></span><button id=\"fullscreen\" class=\"icon\" title=\"Vollbild\" aria-label=\"Vollbild\">⛶</button><button id=\"edit\" title=\"Panel bearbeiten\">✎ <span>Bearbeiten</span></button><button id=\"settings\" class=\"icon\" title=\"Einstellungen\" aria-label=\"Einstellungen\">⚙</button></div></header>\n<section id=\"startup\" class=\"login\"><div class=\"mark large\">N</div><h2 id=\"startup-title\">Mit NEXUS verbinden</h2><p id=\"startup-message\">Der PC-Host wird gesucht. Wenn diese Ansicht stehen bleibt, öffne NEXUS auf dem Gaming-PC mit der Startdatei.</p><div class=\"startup-actions\"><a class=\"startup-link primary\" href=\"http://127.0.0.1:8765/\">Auf Gaming-PC öffnen</a><button type=\"button\" id=\"retry\">Erneut versuchen</button></div><p class=\"hint\">Auf dem Tablet: Öffne die HTTPS-Adresse deines NEXUS-PCs (z. B. Tailscale). GitHub Pages selbst ist kein PC-Host.</p><noscript><p>JavaScript ist deaktiviert. Bitte aktiviere JavaScript in deinem Browser.</p></noscript></section>\n<section id=\"login\" class=\"login\" hidden><div class=\"mark large\">N</div><h2>Mit deinem PC verbinden</h2><p>Gib den Zugangscode ein, der im NEXUS-Fenster auf deinem PC angezeigt wird.</p><form id=\"login-form\"><label for=\"password\">Zugangscode</label><input id=\"password\" type=\"password\" autocomplete=\"current-password\" required><button class=\"primary\" type=\"submit\">Panel entsperren →</button></form></section>\n<div id=\"dashboard\" hidden>\n<section class=\"overview\"><div><p class=\"eyebrow\">CONTROL PANEL</p><h2>Alles im Griff.</h2><p id=\"subtitle\">Tippe eine Aktion an, um sie am PC auszulösen.</p></div><div class=\"overview-right\"><div class=\"metrics\"><span>HOST</span><strong id=\"os\">—</strong></div><div class=\"metrics\"><span>OBS</span><strong id=\"obs-indicator\">Nicht geprüft</strong></div><div class=\"metrics\"><span>AKTIONEN</span><strong id=\"count\">—</strong></div></div></section>\n<div class=\"deck-heading\"><div><h2>Dein Deck</h2><p>Alle Aktionen an einem Ort</p></div><div class=\"tools\"><button id=\"add\" class=\"primary\">＋ Button</button></div></div>\n<div id=\"deck\" class=\"deck\" data-columns=\"6\"></div>\n<section class=\"obs-panel\"><div class=\"deck-heading\"><div><h2>OBS Studio</h2><p id=\"obs-status\">Verbindung nicht geprüft</p></div><button id=\"obs-refresh\">↻ Verbinden</button></div><div class=\"obs-content\" id=\"obs-content\" hidden><div><h3>Szenen</h3><div class=\"chips\" id=\"scenes\"></div></div><div><h3>Audioquellen</h3><div class=\"chips\" id=\"inputs\"></div></div></div></section>\n</div>\n<footer><span id=\"notice\" role=\"status\" aria-live=\"polite\">Host-Verbindung prüfen …</span><span>NEXUS CONTROL · 1.0.4</span></footer>\n</main>\n<dialog id=\"button-dialog\"><form id=\"button-form\"><div class=\"dialog-head\"><h2 id=\"editor-title\">Button erstellen</h2><button type=\"button\" class=\"icon close\" aria-label=\"Schließen\">×</button></div><label>Name<input id=\"b-name\" maxlength=\"48\" required placeholder=\"z. B. Minecraft\"></label><label>Aktion<select id=\"b-kind\"><option value=\"app\">Programm / Spiel / Datei</option><option value=\"url\">Webseite / Launcher</option><option value=\"media\">Medien / PC-Audio</option><option value=\"obs\">OBS Studio</option><option value=\"twitch\">Twitch</option><option value=\"sound\">Soundboard</option><option value=\"macro\">Makro</option></select></label><div id=\"target-wrap\"><label id=\"target-label\">Ziel</label><input id=\"b-target\" placeholder=\"Absoluter Pfad auf dem PC\"></div><div id=\"select-wrap\" hidden><label>Funktion<select id=\"b-select\"></select></label></div><div id=\"action-wrap\" hidden><label><span id=\"action-label\">Zusatz</span><input id=\"b-action\" maxlength=\"500\"></label></div><div id=\"macro-wrap\" hidden><label>Schritte in Reihenfolge</label><div id=\"macro-steps\"></div><button id=\"add-step\" type=\"button\">＋ Schritt</button></div><label>Akzentfarbe<select id=\"b-color\"><option value=\"violet\">Violett</option><option value=\"cyan\">Türkis</option><option value=\"green\">Grün</option><option value=\"orange\">Orange</option><option value=\"pink\">Pink</option><option value=\"blue\">Blau</option><option value=\"red\">Rot</option><option value=\"neutral\">Silber</option></select></label><p class=\"hint\" id=\"button-hint\"></p><div class=\"dialog-actions\"><button type=\"button\" id=\"delete\" class=\"danger\" hidden>Löschen</button><button type=\"submit\" class=\"primary\">Speichern</button></div></form></dialog>\n<dialog id=\"settings-dialog\"><div class=\"dialog-head\"><h2>Panel-Einstellungen</h2><button class=\"icon close\" aria-label=\"Schließen\">×</button></div><form id=\"layout-form\"><label>Spalten im Querformat<select id=\"columns\"><option>4</option><option>5</option><option>6</option><option>7</option><option>8</option></select></label><button type=\"submit\">Layout speichern</button></form><hr><form id=\"obs-form\"><h3>OBS WebSocket</h3><label>Port<input type=\"number\" id=\"obs-port\" min=\"1\" max=\"65535\" required></label><label>Passwort<input type=\"password\" id=\"obs-password\" placeholder=\"Leer lassen: unverändert\"></label><button type=\"submit\">OBS speichern & verbinden</button></form><hr><form id=\"twitch-form\"><h3>Twitch-Konto</h3><p id=\"twitch-status\" class=\"hint\"></p><label>Benutzer-Access-Token<input type=\"password\" id=\"twitch-token\" required autocomplete=\"off\"></label><button type=\"submit\">Token prüfen & speichern</button><button type=\"button\" id=\"twitch-remove\">Trennen</button></form><hr><button id=\"logout\" class=\"danger\">Abmelden</button></dialog>\n<dialog id=\"prompt-dialog\"><form id=\"prompt-form\"><div class=\"dialog-head\"><h2 id=\"prompt-title\"></h2><button type=\"button\" class=\"icon close\" aria-label=\"Schließen\">×</button></div><label>Text<input id=\"prompt-value\" maxlength=\"500\" required></label><button type=\"submit\" class=\"primary\">Senden</button></form></dialog>\n</body></html>\n"
}
if __name__=='__main__': main()
