import argparse
import sqlite3
import tkinter as tk
from tkinter import ttk,messagebox,filedialog
from pathlib import Path
from model import Store,CATEGORIES,STATUSES,FIELDS,export_csv

LABELS=('Numer inwentarzowy','Nazwa','Kategoria','Numer seryjny','Lokalizacja','Status','Gwarancja YYYY-MM-DD','Notatka')

class Application:
    def __init__(self,root,store):
        self.root=root;self.store=store;self.rows=[]
        root.title('IT AssetDesk | Ewidencja sprzętu');root.geometry('1240x780');root.minsize(1000,620)
        root.configure(background='#edf2f5');style=ttk.Style(root);style.theme_use('clam')
        style.configure('TFrame',background='#edf2f5');style.configure('TLabel',background='#edf2f5',font=('Segoe UI',10))
        style.configure('TButton',font=('Segoe UI',10),padding=7);style.configure('Treeview',font=('Segoe UI',10),rowheight=31)
        style.configure('Treeview.Heading',font=('Segoe UI',10,'bold'));style.configure('Title.TLabel',font=('Segoe UI',25,'bold'),foreground='#173348')
        outer=ttk.Frame(root,padding=24);outer.pack(fill='both',expand=True)
        ttk.Label(outer,text='IT AssetDesk',style='Title.TLabel').pack(anchor='w')
        ttk.Label(outer,text='Ewidencja sprzętu • SQLite • lokalna aplikacja demonstracyjna').pack(anchor='w',pady=(0,16))
        self.stats=tk.StringVar();ttk.Label(outer,textvariable=self.stats,font=('Segoe UI',13,'bold')).pack(anchor='w',pady=(0,16))
        controls=ttk.Frame(outer);controls.pack(fill='x',pady=(0,12));self.query=tk.StringVar();self.category=tk.StringVar();self.status=tk.StringVar();self.warranty=tk.StringVar()
        ttk.Label(controls,text='Szukaj').grid(row=0,column=0,sticky='w');entry=ttk.Entry(controls,textvariable=self.query,width=31);entry.grid(row=1,column=0,padx=(0,12));entry.bind('<Return>',lambda e:self.refresh())
        for col,label,var,values in [(1,'Kategoria',self.category,('',)+CATEGORIES),(2,'Status',self.status,('',)+STATUSES),(3,'Gwarancja',self.warranty,('Wszystkie','Do 30 dni','Po terminie'))]:
            ttk.Label(controls,text=label).grid(row=0,column=col,sticky='w');combo=ttk.Combobox(controls,textvariable=var,values=values,state='readonly',width=17);combo.grid(row=1,column=col,padx=(0,12));combo.bind('<<ComboboxSelected>>',lambda e:self.refresh())
        self.warranty.set('Wszystkie');ttk.Button(controls,text='Szukaj',command=self.refresh).grid(row=1,column=4,padx=4);ttk.Button(controls,text='Wyczyść',command=self.reset).grid(row=1,column=5)
        table=ttk.Frame(outer);table.pack(fill='both',expand=True)
        columns=('tag','name','category','location','status','warranty');self.tree=ttk.Treeview(table,columns=columns,show='headings',selectmode='browse')
        for key,label,width in zip(columns,['Numer','Nazwa','Kategoria','Lokalizacja','Status','Gwarancja'],[105,220,110,150,115,110]):self.tree.heading(key,text=label);self.tree.column(key,width=width,minwidth=75)
        self.tree.grid(row=0,column=0,sticky='nsew');scroll=ttk.Scrollbar(table,orient='vertical',command=self.tree.yview);scroll.grid(row=0,column=1,sticky='ns');self.tree.configure(yscrollcommand=scroll.set);table.rowconfigure(0,weight=1);table.columnconfigure(0,weight=1)
        self.tree.bind('<Double-1>',lambda e:self.edit(True))
        actions=ttk.Frame(outer);actions.pack(fill='x',pady=14)
        for label,command in [('Dodaj sprzęt',lambda:self.edit(False)),('Edytuj',lambda:self.edit(True)),('Wycofaj',self.retire),('Historia',self.history),('Eksport CSV',self.export),('O programie',self.about)]:ttk.Button(actions,text=label,command=command).pack(side='left',padx=(0,9))
        self.notice=tk.StringVar();ttk.Label(outer,textvariable=self.notice,foreground='#516473').pack(anchor='w')
        root.protocol('WM_DELETE_WINDOW',self.close);self.refresh();entry.focus_set()
    def report_error(self,e):messagebox.showerror('Nie wykonano operacji',str(e),parent=self.root)
    def selected(self):
        selection=self.tree.selection()
        if not selection:raise ValueError('Najpierw wybierz sprzęt w tabeli.')
        return int(selection[0])
    def refresh(self):
        try:
            warranty={'Do 30 dni':'soon','Po terminie':'expired'}.get(self.warranty.get(),'')
            self.rows=self.store.list(self.query.get(),self.category.get(),self.status.get(),warranty)
            self.tree.delete(*self.tree.get_children())
            for r in self.rows:self.tree.insert('','end',iid=str(r['id']),values=[r[k] for k in self.tree['columns']])
            s=self.store.summary();self.stats.set(f"Łącznie: {s['total']}     W użyciu: {s['used']}     W naprawie: {s['repair']}     Gwarancja do 30 dni: {s['soon']}")
            self.notice.set(f'Wyniki: {len(self.rows)}. Dane zapisują się w lokalnej bazie. Nie jest to system wdrożony w firmie.')
        except (ValueError,sqlite3.Error) as e:self.report_error(e)
    def reset(self):
        self.query.set('');self.category.set('');self.status.set('');self.warranty.set('Wszystkie');self.refresh()
    def edit(self,existing):
        try:asset_id=self.selected() if existing else None;data=self.store.get(asset_id) if existing else dict.fromkeys(FIELDS,'')
        except (ValueError,sqlite3.Error) as e:self.report_error(e);return
        win=tk.Toplevel(self.root);win.title('Edytuj sprzęt' if existing else 'Dodaj sprzęt');win.transient(self.root);win.grab_set();frame=ttk.Frame(win,padding=20);frame.pack(fill='both',expand=True);variables={}
        first=None
        for row,(key,label) in enumerate(zip(FIELDS,LABELS)):
            ttk.Label(frame,text=label).grid(row=row,column=0,sticky='w',pady=6,padx=(0,15));var=tk.StringVar(value=data[key]);variables[key]=var
            if key in ('category','status'):
                values=CATEGORIES if key=='category' else STATUSES
                field=ttk.Combobox(frame,textvariable=var,values=values,state='readonly',width=47)
                if not var.get():var.set(values[0])
            else:field=ttk.Entry(frame,textvariable=var,width=50)
            field.grid(row=row,column=1,sticky='ew',pady=6)
            if first is None:first=field
        def save():
            try:self.store.save({k:v.get() for k,v in variables.items()},asset_id)
            except (ValueError,sqlite3.Error) as e:messagebox.showerror('Sprawdź dane',str(e),parent=win);return
            win.destroy();self.refresh()
        ttk.Button(frame,text='Zapisz',command=save).grid(row=8,column=1,sticky='e',pady=12);first.focus_set()
    def retire(self):
        try:
            row=self.store.get(self.selected())
            if messagebox.askyesno('Wycofanie',f"Wycofać {row['tag']}? Rekord i historia zostaną zachowane.",parent=self.root):row['status']='Wycofany';self.store.save(row,row['id']);self.refresh()
        except (ValueError,sqlite3.Error) as e:self.report_error(e)
    def history(self):
        try:
            asset_id=self.selected();row=self.store.get(asset_id);events=self.store.history(asset_id)
            messagebox.showinfo('Historia '+row['tag'],'\n'.join(f"{e['at']}\n{e['old_status'] or 'Nowy'} → {e['new_status']}" for e in events),parent=self.root)
        except (ValueError,sqlite3.Error) as e:self.report_error(e)
    def export(self):
        path=filedialog.asksaveasfilename(parent=self.root,title='Zapisz widoczny zestaw',defaultextension='.csv',filetypes=[('CSV','*.csv')])
        if not path:return
        try:export_csv(self.rows,path);messagebox.showinfo('Eksport',f'Zapisano {len(self.rows)} rekordów.',parent=self.root)
        except OSError as e:self.report_error(e)
    def about(self):messagebox.showinfo('IT AssetDesk',f'Projekt demonstracyjny przygotowany z pomocą AI.\nPython / tkinter / SQLite\nBaza: {self.store.path.resolve()}\nKopia zapasowa: skopiuj plik bazy po zamknięciu programu.',parent=self.root)
    def close(self):self.store.close();self.root.destroy()

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--db',type=Path,default=Path(__file__).parent/'data'/'assets.sqlite');parser.add_argument('--demo',action='store_true');parser.add_argument('--smoke',action='store_true');args=parser.parse_args()
    try:
        store=Store(args.db)
        if args.demo:store.seed()
        root=tk.Tk();Application(root,store)
        if args.smoke:root.after(700,lambda:(print('GUI smoke: OK'),root.event_generate('<<CheckDone>>')));root.after(1000,lambda:(store.close(),root.destroy()))
        root.mainloop()
    except (OSError,sqlite3.Error,tk.TclError) as e:print('Nie uruchomiono programu:',e);return 1
    return 0
if __name__=='__main__':raise SystemExit(main())
