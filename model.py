"""Reguły i SQLite, niezależne od interfejsu tkinter."""
import csv
import sqlite3
from datetime import date, timedelta, datetime
from pathlib import Path

CATEGORIES=('Laptop','Komputer','Monitor','Drukarka','Inne')
STATUSES=('Dostępny','W użyciu','W naprawie','Wycofany')
FIELDS=('tag','name','category','serial','location','status','warranty','note')

def clean(data):
    d={k:str(data.get(k,'')).strip() for k in FIELDS}
    for key,label,limit in [('tag','Numer inwentarzowy',40),('name','Nazwa',100),('location','Lokalizacja',100)]:
        if not 1<=len(d[key])<=limit:raise ValueError(f'{label}: wymagane 1–{limit} znaków.')
    if len(d['serial'])>80 or len(d['note'])>1000:raise ValueError('Numer seryjny: do 80 znaków; notatka: do 1000.')
    if d['category'] not in CATEGORIES or d['status'] not in STATUSES:raise ValueError('Wybierz kategorię i status z listy.')
    if d['warranty']:
        try:
            parsed=date.fromisoformat(d['warranty'])
            if parsed.isoformat()!=d['warranty']:raise ValueError()
        except ValueError:raise ValueError('Gwarancja: prawidłowa data YYYY-MM-DD albo puste pole.')
    return d

def safe_cell(value):
    s=str(value)
    return "'"+s if s.lstrip().startswith(('=','+','-','@')) or s.startswith(('\t','\r','\n')) else s

class Store:
    def __init__(self,path):
        self.path=Path(path);self.path.parent.mkdir(parents=True,exist_ok=True)
        self.db=sqlite3.connect(self.path);self.db.row_factory=sqlite3.Row
        self.db.execute('PRAGMA foreign_keys=ON')
        self.db.executescript('''
        CREATE TABLE IF NOT EXISTS assets(
          id INTEGER PRIMARY KEY,tag TEXT NOT NULL COLLATE NOCASE UNIQUE,name TEXT NOT NULL,
          category TEXT NOT NULL,serial TEXT NOT NULL COLLATE NOCASE,location TEXT NOT NULL,
          status TEXT NOT NULL,warranty TEXT NOT NULL,note TEXT NOT NULL);
        CREATE UNIQUE INDEX IF NOT EXISTS uq_serial ON assets(serial COLLATE NOCASE) WHERE serial<>'';
        CREATE TABLE IF NOT EXISTS history(id INTEGER PRIMARY KEY,asset_id INTEGER NOT NULL REFERENCES assets(id),
          at TEXT NOT NULL,old_status TEXT NOT NULL,new_status TEXT NOT NULL,detail TEXT NOT NULL);
        ''')
    def close(self):self.db.close()
    def get(self,asset_id):
        row=self.db.execute('SELECT * FROM assets WHERE id=?',(asset_id,)).fetchone()
        if row is None:raise ValueError('Nie znaleziono sprzętu.')
        return dict(row)
    def save(self,data,asset_id=None):
        d=clean(data);old=self.get(asset_id) if asset_id is not None else None
        try:
            with self.db:
                if old:
                    self.db.execute('UPDATE assets SET '+','.join(k+'=?' for k in FIELDS)+' WHERE id=?',(*[d[k] for k in FIELDS],asset_id))
                else:
                    cur=self.db.execute('INSERT INTO assets('+','.join(FIELDS)+') VALUES('+','.join('?' for _ in FIELDS)+')',tuple(d[k] for k in FIELDS));asset_id=cur.lastrowid
                if old is None or old['status']!=d['status']:
                    self.db.execute('INSERT INTO history(asset_id,at,old_status,new_status,detail) VALUES(?,?,?,?,?)',(asset_id,datetime.now().astimezone().isoformat(timespec='seconds'),old['status'] if old else '',d['status'],'Zmiana statusu' if old else 'Utworzenie rekordu'))
        except sqlite3.IntegrityError as e:
            raise ValueError('Numer inwentarzowy lub niepusty numer seryjny już istnieje.') from e
        return asset_id
    def list(self,query='',category='',status='',warranty='',today=None):
        today=today or date.today();sql='SELECT * FROM assets WHERE 1=1';args=[]
        if query.strip():
            sql+=" AND (instr(lower(tag||' '||name||' '||serial||' '||location),lower(?))>0)";args.append(query.strip())
        if category:sql+=' AND category=?';args.append(category)
        if status:sql+=' AND status=?';args.append(status)
        if warranty:
            sql+=" AND status<>'Wycofany' AND warranty<>''"
            if warranty=='soon':sql+=' AND warranty BETWEEN ? AND ?';args += [today.isoformat(),(today+timedelta(days=30)).isoformat()]
            elif warranty=='expired':sql+=' AND warranty<?';args.append(today.isoformat())
            else:raise ValueError('Nieznany filtr gwarancji.')
        return [dict(r) for r in self.db.execute(sql+' ORDER BY tag COLLATE NOCASE',args)]
    def history(self,asset_id):return [dict(r) for r in self.db.execute('SELECT * FROM history WHERE asset_id=? ORDER BY id',(asset_id,))]
    def summary(self,today=None):
        all_rows=self.list()
        return {'total':len(all_rows),'used':sum(r['status']=='W użyciu' for r in all_rows),'repair':sum(r['status']=='W naprawie' for r in all_rows),'soon':len(self.list(warranty='soon',today=today))}
    def seed(self,today=None):
        if self.db.execute('SELECT COUNT(*) FROM assets').fetchone()[0]:return False
        today=today or date.today()
        for i in range(1,13):
            self.save({'tag':f'IT-{i:04d}','name':['Laptop biurowy','Monitor 24 cale','Drukarka laserowa'][i%3],
              'category':['Laptop','Monitor','Drukarka'][i%3],'serial':f'DEMO-{i:04d}',
              'location':['Biuro A','Biuro B','Magazyn'][i%3],'status':STATUSES[i%4],
              'warranty':(today+timedelta(days=[-20,0,15,30,31,180][i%6])).isoformat(),'note':'Dane fikcyjne do prezentacji.'})
        return True

def export_csv(rows,path):
    with open(path,'w',encoding='utf-8-sig',newline='') as f:
        writer=csv.writer(f,delimiter=';');writer.writerow(['ID','Numer inwentarzowy','Nazwa','Kategoria','Numer seryjny','Lokalizacja','Status','Gwarancja','Notatka'])
        for row in rows:writer.writerow([row['id']]+[safe_cell(row[k]) for k in FIELDS])
