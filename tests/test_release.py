import unittest,tempfile,threading
from pathlib import Path
from functools import partial
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from verify_release import verify,ASSETS
class ReleaseTests(unittest.TestCase):
    def test_byte_integrity(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);source=root/"source";served=root/"served";source.mkdir();served.mkdir()
            for name in set(ASSETS.values()):
                (source/name).write_bytes(name.encode());(served/name).write_bytes(name.encode())
            server=ThreadingHTTPServer(("127.0.0.1",0),partial(SimpleHTTPRequestHandler,directory=str(served)))
            t=threading.Thread(target=server.serve_forever,daemon=True);t.start()
            try:
                url=f"http://127.0.0.1:{server.server_port}/"
                self.assertEqual(verify(source,url)["scope"],"local_preflight")
                (served/"viewer.mjs").write_text("changed")
                with self.assertRaises(AssertionError):verify(source,url)
            finally:server.shutdown();server.server_close();t.join()
    def test_unrelated_url(self):
        with self.assertRaises(ValueError):verify(".","https://example.com/")
