import test_nexus
class Link(test_nexus.Integration):
    def test_from_github(self):
        h={'Sec-Fetch-Mode':'navigate','Sec-Fetch-Dest':'document','Sec-Fetch-Site':'cross-site','Referer':'https://mooralex08-code.github.io/Chaos-island/'}
        for host in ['127.0.0.1:8765','pc.example.ts.net']:
            status,html=self.call('/',headers={**h,'Host':host})
            self.assertEqual(status,200)
            self.assertIn(b'1.0.4',html)
        self.assertEqual(self.call('/api/session',headers=h)[0],403)
        self.assertEqual(self.call('/',headers={**h,'Sec-Fetch-Dest':'iframe'})[0],403)
        self.assertEqual(self.call('/',headers={**h,'Host':'bad.example'})[0],403)
        self.login()
        self.assertEqual(self.call('/api/execute',{'id':'next'},h)[0],403)
        self.assertEqual(len(self.call('/api/state')[1]['buttons']),16)
