import http.client
import json
import tempfile
import threading
import unittest
from backend.preview import create_server,ROOT


class PilotPreview(unittest.TestCase):
    def test_real_loopback_server_starts_accounts_and_serves_assets_without_waitress(self):
        with tempfile.TemporaryDirectory() as directory,create_server(0,directory) as server:
            thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
            try:
                conn=http.client.HTTPConnection('127.0.0.1',server.server_port,timeout=10)
                conn.request('GET','/api/identity');response=conn.getresponse();body=json.loads(response.read());conn.close()
                self.assertEqual(response.status,200);self.assertTrue(body['authAvailable']);self.assertIsNone(body['account'])
                conn=http.client.HTTPConnection('127.0.0.1',server.server_port,timeout=10)
                conn.request('GET','/account.js',headers={'Host':'public.example'});response=conn.getresponse();response.read();conn.close()
                self.assertEqual(response.status,403)
            finally:server.shutdown();thread.join(timeout=5)

    def test_local_personal_data_cannot_be_used_as_shared_account_store(self):
        with self.assertRaises(ValueError):create_server(0,ROOT/'data')
