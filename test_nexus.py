import http.client,json,tempfile,threading,unittest,time,os,shlex
from pathlib import Path
from unittest.mock import patch
import nexus
class Integration(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.store=nexus.Store(Path(self.temp.name)/'settings.json')
        self.server=nexus.Server(('127.0.0.1',0),self.store)
        self.thread=threading.Thread(target=self.server.serve_forever,daemon=True); self.thread.start()
        self.cookie=''; self.csrf=''
    def tearDown(self):
        self.server.shutdown();self.server.server_close();self.thread.join();self.temp.cleanup()
    def call(self,path,data=None,headers=None):
        c=http.client.HTTPConnection('127.0.0.1',self.server.server_port,timeout=5)
        h={'Cookie':self.cookie,'X-Nexus-CSRF':self.csrf}
        if data is not None:h['Content-Type']='application/json'
        h.update(headers or {})
        c.request('GET' if data is None else 'POST',path,None if data is None else json.dumps(data),h)
        r=c.getresponse();raw=r.read();cookie=r.getheader('Set-Cookie');result=(r.status,json.loads(raw) if r.getheader('Content-Type').startswith('application/json') else raw)
        c.close()
        if cookie:self.cookie=cookie.split(';')[0]
        return result
    def login(self):
        status,body=self.call('/api/login',{'password':self.store.cfg['password']})
        self.assertEqual(status,200);self.csrf=body['csrf']
    def test_auth_csrf_origin_and_logout(self):
        self.assertEqual(self.call('/api/state')[0],401)
        self.assertEqual(self.call('/api/login',{'password':'bad'})[0],401)
        self.login()
        self.assertEqual(self.call('/api/state')[0],200)
        self.assertEqual(self.call('/api/layout',{'columns':4},{'X-Nexus-CSRF':'bad'})[0],403)
        self.assertEqual(self.call('/api/layout',{'columns':4},{'Origin':'https://evil.example'})[0],403)
        self.assertEqual(self.call('/api/session',headers={'Host':'evil.example'})[0],403)
        self.assertEqual(self.call('/api/logout',{})[0],200)
        self.assertEqual(self.call('/api/state')[0],401)
    def test_button_crud_order_and_persistence(self):
        self.login()
        self.assertEqual(self.call('/api/button',dict(name='Test',kind='url',target='https://example.com',color='cyan'))[0],200)
        b=self.call('/api/state')[1]['buttons'][-1]; b['name']='Changed'
        self.assertEqual(self.call('/api/button',b)[0],200)
        ids=[x['id'] for x in self.store.cfg['buttons']][::-1]
        self.assertEqual(self.call('/api/order',{'ids':ids})[0],200)
        self.assertEqual(self.call('/api/layout',{'columns':4})[0],200)
        reloaded=nexus.Store(self.store.path)
        self.assertEqual(reloaded.cfg['buttons'][0]['name'],'Changed')
        self.assertEqual(reloaded.cfg['columns'],4)
        self.assertEqual(self.call('/api/delete',{'id':b['id']})[0],200)
    def test_macro_dispatch_and_cycle(self):
        self.login()
        macro=dict(name='Mix',kind='macro',steps=['youtube','next'])
        self.assertEqual(self.call('/api/button',macro)[0],200)
        b=self.store.cfg['buttons'][-1]
        with patch('nexus.open_target') as url,patch('nexus.media') as media:
            self.assertEqual(self.call('/api/execute',{'id':b['id']})[0],200)
            url.assert_called_once_with('https://youtube.com');media.assert_called_once_with('next',self.store)
        self.assertEqual(self.call('/api/button',{**b,'steps':[b['id']]})[0],400)
        self.assertEqual(self.call('/api/delete',{'id':'next'})[0],400)
    def test_validation(self):
        self.login()
        self.assertEqual(self.call('/api/button',dict(name='X',kind='url',target='file:///a'))[0],400)
        self.assertEqual(self.call('/api/button',dict(name='X',kind='app',target='relative.exe'))[0],400)
        self.assertEqual(self.call('/api/order',{'ids':['next']})[0],400)
        self.assertEqual(self.call('/api/execute',{'id':'missing'})[0],400)
        self.assertEqual(self.call('/api/execute',{'id':'missing','kind':'app','target':'/bin/sh'})[0],400)
    def test_obs_and_twitch_dispatch(self):
        self.login()
        with patch('nexus.obs',return_value={'scenes':['A']}) as obs:
            self.assertEqual(self.call('/api/obs')[0],200)
            self.assertEqual(self.call('/api/obs-action',{'action':'scene','target':'A'})[0],200)
            self.assertEqual(self.call('/api/execute',{'id':'stream'})[0],200)
            self.assertEqual(obs.call_count,3)
        with patch('nexus.twitch_validate',return_value={'login':'test'}),patch('nexus.twitch_action') as twitch:
            self.assertEqual(self.call('/api/twitch',{'token':'secret'})[0],200)
            self.assertNotIn('secret',json.dumps(self.call('/api/state')[1]))
            self.assertEqual(self.call('/api/execute',{'id':'chat','value':'hello'})[0],200)
            twitch.assert_called_once_with('secret','chat','hello')
    def test_platform_adapters(self):
        with patch('nexus.OS','Linux'),patch('nexus.cmd') as cmd:
            nexus.media('mic',self.store);cmd.assert_called_with('pactl','set-source-mute','@DEFAULT_SOURCE@','toggle')
            nexus.media('next',self.store);cmd.assert_called_with('playerctl','--player=spotify,%any','next')
        with patch('nexus.OS','Darwin'),patch('nexus.cmd') as cmd:
            nexus.media('next',self.store);cmd.assert_called_with('osascript','-e','tell application "Spotify" to next track')
    @unittest.skipUnless(nexus.OS=='Linux','Linux-only executable smoke test')
    def test_real_local_program_launch(self):
        marker=Path(self.temp.name)/'launched.txt'
        script=Path(self.temp.name)/'example.sh'
        script.write_text('#!/bin/sh\nprintf ok > '+shlex.quote(str(marker))+'\n')
        script.chmod(0o700)
        self.login()
        self.assertEqual(self.call('/api/button',dict(name='Launch test',kind='app',target=str(script)))[0],200)
        ident=self.store.cfg['buttons'][-1]['id']
        self.assertEqual(self.call('/api/execute',{'id':ident})[0],200)
        for _ in range(30):
            if marker.exists(): break
            time.sleep(.1)
        self.assertEqual(marker.read_text(),'ok')
    def test_rate_limit(self):
        for _ in range(8):self.assertEqual(self.call('/api/login',{'password':'no'})[0],401)
        self.assertEqual(self.call('/api/login',{'password':self.store.cfg['password']})[0],429)
    def test_assets_and_manifest(self):
        for url in ('/','/style.css','/app.js','/manifest.webmanifest','/icon.svg'):self.assertEqual(self.call(url)[0],200)
if __name__=='__main__':unittest.main()
