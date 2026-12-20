import os
import re
import tempfile
import threading
import unittest
from urllib.request import build_opener, HTTPCookieProcessor
from urllib.error import HTTPError
from urllib.parse import urlencode
from http.cookiejar import CookieJar
from http.server import ThreadingHTTPServer
from pathlib import Path
from src import db
from app import Handler


class SystemTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.old = db.DB
        db.DB = Path(self.temp.name) / "test.sqlite"
        os.environ["ADMIN_PASSWORD"] = "test-only-password"
        db.init()
        self.server = ThreadingHTTPServer(("127.0.0.1",0),Handler)
        self.thread = threading.Thread(target=self.server.serve_forever,daemon=True)
        self.thread.start()
        self.url = "http://127.0.0.1:"+str(self.server.server_port)
        self.client = build_opener(HTTPCookieProcessor(CookieJar()))

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join()
        db.DB = self.old
        self.temp.cleanup()

    def call(self,path,data=None):
        try:
            with self.client.open(self.url+path,urlencode(data).encode() if data is not None else None) as r:
                return r.status,r.read().decode()
        except HTTPError as r:
            return r.code,r.read().decode()

    def create(self, **kw):
        data = dict(name="Иван",phone="9001234567",service="2",description="Не включается")
        data.update(kw)
        return self.call("/request",data)

    def login(self):
        status,body = self.call("/login",{"login":"demo","password":"test-only-password"})
        self.assertEqual(status,200)
        return re.search(r'name="token" value="([^"]+)"',body)[1]

    def test_01_catalog(self):
        self.assertIn("Ремонт ноутбука",self.call("/services")[1])
        self.assertIn("1500",self.call("/service?id=2")[1])

    def test_02_submit_track(self):
        status,body = self.create()
        self.assertIn(status,(200,201))
        code = re.search(r"Номер: ([A-F0-9]+)",body)[1]
        self.assertIn("Статус: Новая",self.call("/track?code="+code)[1])
        self.assertNotIn("9001234567",self.call("/track?code="+code)[1])

    def test_03_validation(self):
        for data in [dict(phone=""),dict(phone="abc"),dict(name=" "),dict(description="x"),dict(service="99")]:
            self.assertEqual(self.create(**data)[0],400)
        self.assertEqual(len(db.listing()),0)

    def test_04_unknown(self):
        self.assertIn("не найдена",self.call("/track?code=WRONG")[1])

    def test_05_access(self):
        self.create()
        self.assertIn("Вход сотрудника",self.call("/detail?code=none")[1])
        self.assertEqual(self.call("/change",{"code":"x","status":"2"})[0],403)
        self.assertEqual(self.call("/login",{"login":"demo","password":"bad"})[0],403)
        self.assertIn("Список заявок",self.call("/login",{"login":"demo","password":"test-only-password"})[1])

    def test_06_search(self):
        self.create()
        self.login()
        self.assertIn("Иван",self.call("/staff?q="+urlencode({"q":"Иван"}).split("=")[1])[1])
        self.assertIn("Заявок не найдено",self.call("/staff?q=zzz")[1])
        self.assertIn("Заявок не найдено",self.call("/staff?status=3")[1])

    def test_07_status_logout(self):
        _,body = self.create()
        code = re.search(r"Номер: ([A-F0-9]+)",body)[1]
        token = self.login()
        self.assertEqual(self.call("/change",{"code":code,"status":"2","token":"bad"})[0],403)
        self.assertEqual(self.call("/change",{"code":code,"status":"2","token":token})[0],200)
        self.assertIn("Статус: В работе",self.call("/track?code="+code)[1])
        self.call("/logout",{"token":token})
        self.assertIn("Вход сотрудника",self.call("/staff")[1])

    def test_08_persistence_and_escape(self):
        self.create(name="<script>alert(1)</script>")
        db.init()
        self.assertEqual(len(db.listing()),1)
        self.login()
        self.assertIn("&lt;script&gt;",self.call("/staff")[1])

    def test_09_literal_search(self):
        self.create()
        self.login()
        self.assertIn("Заявок не найдено",self.call("/staff?q=%25")[1])

    def test_10_backup(self):
        import shutil
        self.create()
        backup = db.DB.with_name("copy.sqlite")
        shutil.copy2(db.DB,backup)
        db.DB.unlink()
        shutil.copy2(backup,db.DB)
        self.assertEqual(len(db.listing()),1)

    def test_11_refresh_receipt(self):
        _, body = self.create()
        code = re.search(r"Номер: ([A-F0-9]+)",body)[1]
        self.assertIn(code,self.call("/receipt?code="+code)[1])
        self.assertEqual(len(db.listing()),1)

    def test_12_filter_reset(self):
        self.create()
        self.login()
        self.assertIn("Сбросить фильтры",self.call("/staff?q=zzz")[1])
        self.assertIn("Иван",self.call("/staff?q="+urlencode({"q":" Иван "}).split("=")[1])[1])
        self.assertIn("Иван",self.call("/staff")[1])

    def test_13_volume(self):
        import time
        for i in range(20):
            db.create_request("Клиент "+str(i),"9001234567",1,"Диагностика")
        start = time.monotonic()
        self.login()
        status,body = self.call("/staff")
        self.assertEqual(status,200)
        self.assertIn("Клиент 19",body)
        self.assertLess(time.monotonic()-start,2)


if __name__ == "__main__":
    unittest.main()
