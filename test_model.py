import unittest,tempfile,csv
from pathlib import Path
from datetime import date,timedelta
from model import Store,export_csv

class Tests(unittest.TestCase):
    def setUp(self):self.tmp=tempfile.TemporaryDirectory();self.path=Path(self.tmp.name)/'test.sqlite';self.store=Store(self.path)
    def tearDown(self):self.store.close();self.tmp.cleanup()
    def row(self,tag='IT-1',**changes):
        d=dict(tag=tag,name='Laptop',category='Laptop',serial='',location='Biuro A',status='Dostępny',warranty='',note='');d.update(changes);return d
    def test_create_and_persist(self):
        i=self.store.save(self.row());self.store.close();self.store=Store(self.path);self.assertEqual(self.store.get(i)['name'],'Laptop')
    def test_required(self):
        for k in ('tag','name','location'):
            with self.subTest(k=k),self.assertRaises(ValueError):self.store.save(self.row(**{k:' '}))
    def test_unique(self):
        self.store.save(self.row(serial='ABC'))
        for d in [self.row('it-1'),self.row('IT-2',serial='abc')]:
            with self.assertRaises(ValueError):self.store.save(d)
    def test_multiple_blank_serials(self):
        self.store.save(self.row());self.store.save(self.row('IT-2'));self.assertEqual(len(self.store.list()),2)
    def test_date(self):
        for invalid in ['2026-02-30','2026-1-01','abc']:
            with self.subTest(invalid=invalid),self.assertRaises(ValueError):self.store.save(self.row(warranty=invalid))
    def test_warranty_boundaries(self):
        today=date(2026,12,3)
        for i,days in enumerate([-1,0,30,31]):self.store.save(self.row(str(i),warranty=(today+timedelta(days=days)).isoformat()))
        self.store.save(self.row('retired',warranty=today.isoformat(),status='Wycofany'))
        self.assertEqual(len(self.store.list(warranty='soon',today=today)),2);self.assertEqual(len(self.store.list(warranty='expired',today=today)),1)
    def test_filters(self):
        self.store.save(self.row());self.store.save(self.row('IT-2',category='Monitor'))
        self.assertEqual(len(self.store.list('biuro',category='Laptop',status='Dostępny')),1);self.assertEqual(self.store.list("%' OR 1=1 --"),[])
    def test_status_history_and_failed_update(self):
        i=self.store.save(self.row());self.store.save(self.row(status='W naprawie'),i);self.store.save(self.row(status='W naprawie',note='OK'),i)
        self.assertEqual(len(self.store.history(i)),2)
        self.store.save(self.row('IT-2'))
        with self.assertRaises(ValueError):self.store.save(self.row('IT-2',status='Wycofany'),i)
        self.assertEqual(self.store.get(i)['status'],'W naprawie');self.assertEqual(len(self.store.history(i)),2)
    def test_demo_idempotent(self):
        self.assertTrue(self.store.seed());self.assertFalse(self.store.seed());self.assertEqual(len(self.store.list()),12)
    def test_export(self):
        self.store.save(self.row(name='=SUM(A1)',note='a;"b"\nnowa linia'));p=Path(self.tmp.name)/'out.csv';export_csv(self.store.list(),p)
        with p.open(encoding='utf-8-sig',newline='') as f:r=list(csv.reader(f,delimiter=';'))
        self.assertEqual(r[1][2],"'=SUM(A1)");self.assertEqual(r[1][-1],'a;"b"\nnowa linia');self.assertEqual(self.store.list()[0]['name'],'=SUM(A1)')
if __name__=='__main__':unittest.main(verbosity=2)
