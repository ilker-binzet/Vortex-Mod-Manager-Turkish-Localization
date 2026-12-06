"""Vortex Türkçe çeviri denetimi: masaüstü arayüzü."""
import os
import queue
import threading
import webbrowser
import tkinter as tk
from pathlib import Path
from tkinter import ttk, filedialog, messagebox
from collections import Counter
from denetim_motoru import ROOT, export_csv, scan, github_source_url, search_source
from koruma import backup, discover, load_settings, restore, save_settings, version_info

BG='#1b1b1d'; PANEL='#262629'; FG='#efede9'; MUTED='#b8b4ad'; ACCENT='#cc8135'; INPUT='#343437'
class App(tk.Tk):
    def __init__(self):
        super().__init__(); self.title('Vortex Türkçe | Çeviri Denetimi'); self.geometry('1180x790'); self.minsize(900,650); self.configure(bg=BG)
        data=load_settings(); self.tr=tk.StringVar(value=data.get('tr',''));self.en=tk.StringVar(value=data.get('en',''));self.source=tk.StringVar(value=data.get('source',''));self.backup_dir=tk.StringVar(value=data.get('backup_dir',''))
        self.filter=tk.StringVar(value='Tümü');self.query=tk.StringVar();self.status=tk.StringVar(value='Klasörleri kontrol edin ve denetimi başlatın.');self.summary=tk.StringVar(value='Denetim henüz başlatılmadı');self.result=None;self.visible=[];self.pending=queue.Queue()
        self.build();self.after(150,self.poll)
    def values(self):return {'tr':self.tr.get(),'en':self.en.get(),'source':self.source.get(),'backup_dir':self.backup_dir.get()}
    def build(self):
        style=ttk.Style(self);style.theme_use('clam')
        style.configure('.',font=('Segoe UI',10),background=BG,foreground=FG,fieldbackground=INPUT)
        style.configure('TFrame',background=BG);style.configure('Panel.TFrame',background=PANEL);style.configure('Panel.TLabel',background=PANEL,foreground=FG)
        style.configure('TLabel',background=BG,foreground=FG);style.configure('Muted.TLabel',foreground=MUTED)
        style.configure('Title.TLabel',font=('Segoe UI',18,'bold'));style.configure('Sub.TLabel',font=('Segoe UI',10),foreground=MUTED)
        style.configure('TButton',padding=(9,6),background='#3c3b3a',foreground=FG,borderwidth=0);style.map('TButton',background=[('active','#52504d'),('disabled','#343434')],foreground=[('disabled','#999999')])
        style.configure('Accent.TButton',background=ACCENT,foreground='#171411',font=('Segoe UI',10,'bold'),padding=(13,7));style.map('Accent.TButton',background=[('active','#e39a4d'),('disabled','#76532f')],foreground=[('disabled','#d3c3b1')])
        style.configure('TEntry',fieldbackground=INPUT,foreground=FG,insertcolor=FG);style.configure('TCombobox',fieldbackground=INPUT,foreground=FG,selectbackground=INPUT,selectforeground=FG)
        style.map('TCombobox',fieldbackground=[('readonly',INPUT)],foreground=[('readonly',FG)],selectbackground=[('readonly',INPUT)],selectforeground=[('readonly',FG)])
        style.configure('Treeview',background=PANEL,fieldbackground=PANEL,foreground=FG,rowheight=28,borderwidth=0);style.map('Treeview',background=[('selected','#6e4826')],foreground=[('selected','#ffffff')]);style.configure('Treeview.Heading',background='#383735',foreground=FG,font=('Segoe UI',9,'bold'),padding=6)
        outer=ttk.Frame(self,padding=(24,18));outer.pack(fill='both',expand=True)
        head=ttk.Frame(outer);head.pack(fill='x',pady=(0,16))
        logo_path=ROOT/'assets'/'nexusmods.png'
        try:
            self.logo=tk.PhotoImage(file=str(logo_path)).subsample(2,2);ttk.Label(head,image=self.logo).pack(side='left',padx=(0,19))
        except tk.TclError:ttk.Label(head,text='NEXUS MODS',font=('Segoe UI',12,'bold')).pack(side='left',padx=(0,19))
        titles=ttk.Frame(head);titles.pack(side='left');ttk.Label(titles,text='Vortex Türkçe',style='Title.TLabel').pack(anchor='w');ttk.Label(titles,text='Çeviri denetimi · Topluluk aracı',style='Sub.TLabel').pack(anchor='w')
        ttk.Button(head,text='Ayarlar',command=self.settings).pack(side='right')
        form=ttk.Frame(outer);form.pack(fill='x');form.columnconfigure(1,weight=1)
        for i,(label,var) in enumerate([('Türkçe klasörü',self.tr),('Vortex İngilizce klasörü',self.en),('Kaynak kodu · isteğe bağlı',self.source)]):
            ttk.Label(form,text=label,width=28).grid(row=i,column=0,sticky='w',pady=4);ttk.Entry(form,textvariable=var).grid(row=i,column=1,sticky='ew',padx=(0,8),pady=4)
            ttk.Button(form,text='Seç',command=lambda v=var:self.choose(v)).grid(row=i,column=2,pady=4)
            if i==0:ttk.Button(form,text='Klasörleri otomatik bul',command=self.auto_find).grid(row=i,column=3,padx=(8,0),pady=4,sticky='ew')
        actions=ttk.Frame(outer);actions.pack(fill='x',pady=(14,12));self.run=ttk.Button(actions,text='Denetimi başlat',style='Accent.TButton',command=self.start);self.run.pack(side='left')
        self.export=ttk.Button(actions,text='CSV kaydet',command=self.save_csv,state='disabled');self.export.pack(side='left',padx=(8,0))
        ttk.Button(actions,text='Yedek al',command=self.make_backup).pack(side='left',padx=(18,0));ttk.Button(actions,text='Yedeği geri yükle',command=self.restore_backup).pack(side='left',padx=(8,0));ttk.Button(actions,text='Klasörü aç',command=self.open_folder).pack(side='left',padx=(8,0))
        ttk.Separator(outer).pack(fill='x');headline=ttk.Frame(outer);headline.pack(fill='x',pady=(12,8));ttk.Label(headline,textvariable=self.summary,font=('Segoe UI',11,'bold')).pack(side='left');ttk.Label(headline,textvariable=self.status,style='Muted.TLabel').pack(side='right')
        filters=ttk.Frame(outer);filters.pack(fill='x',pady=(0,8));ttk.Label(filters,text='Durum').pack(side='left');box=ttk.Combobox(filters,textvariable=self.filter,state='readonly',width=22,values=['Tümü','Eksik anahtar','Değişken / etiket','Boş çeviri','JSON sorunu','Aynı metin','Kaynak adayı','Kaynak eşleşmesi']);box.pack(side='left',padx=(7,18));box.bind('<<ComboboxSelected>>',lambda e:self.refresh())
        ttk.Label(filters,text='Ara').pack(side='left');ttk.Entry(filters,textvariable=self.query).pack(side='left',fill='x',expand=True,padx=(7,0));ttk.Button(filters,text='Kaynakta ara',command=self.search_code).pack(side='left',padx=(8,0));self.query.trace_add('write',lambda *_:self.refresh())
        body=ttk.Panedwindow(outer,orient='vertical');body.pack(fill='both',expand=True);table=ttk.Frame(body);body.add(table,weight=3)
        self.tree=ttk.Treeview(table,columns=('status','file','text'),show='headings',selectmode='browse')
        for col,title,width in [('status','Bulgu',150),('file','Çeviri dosyası',180),('text','Kaynak metin',600)]:self.tree.heading(col,text=title);self.tree.column(col,width=width,stretch=(col=='text'))
        scroll=ttk.Scrollbar(table,orient='vertical',command=self.tree.yview);self.tree.configure(yscrollcommand=scroll.set);self.tree.pack(side='left',fill='both',expand=True);scroll.pack(side='right',fill='y');self.tree.bind('<<TreeviewSelect>>',self.select)
        det=ttk.Frame(body,padding=(0,10,0,0));body.add(det,weight=1);heading=ttk.Frame(det);heading.pack(fill='x');ttk.Label(heading,text='Bulgu ayrıntıları',font=('Segoe UI',10,'bold')).pack(side='left');self.github_button=ttk.Button(heading,text='GitHub’da aç',command=self.open_github,state='disabled');self.github_button.pack(side='right');self.github_link=None
        self.detail=tk.Text(det,height=6,wrap='word',font=('Segoe UI',10),bg=PANEL,fg=FG,insertbackground=FG,relief='flat',padx=10,pady=8,state='disabled');self.detail.pack(fill='both',expand=True,pady=(5,0))
        ttk.Label(outer,text='Kaynak adayları inceleme gerektirir; dinamik metinler ve bazı eklentiler taranamayabilir.',style='Muted.TLabel').pack(anchor='w',pady=(8,0))
    def choose(self,var):
        p=filedialog.askdirectory(parent=self,initialdir=var.get() if Path(var.get()).is_dir() else str(Path.home()))
        if p:var.set(p)
    def auto_find(self):
        found=discover()
        for k,v in [('tr',self.tr),('en',self.en),('source',self.source)]:
            if found.get(k):v.set(found[k])
        ver=version_info(found.get('vortex_exe'));self.status.set('Klasörler bulundu'+(f' · Vortex {ver}' if ver else '')+'.')
        if not found.get('en'):messagebox.showwarning('Vortex bulunamadı','Vortex klasörü otomatik bulunamadı. İngilizce klasörünü Seç düğmesiyle belirleyin.',parent=self)
    def settings(self):
        win=tk.Toplevel(self);win.title('Ayarlar');win.transient(self);win.configure(bg=BG);win.geometry('680x265');win.resizable(True,False)
        frame=ttk.Frame(win,padding=20);frame.pack(fill='both',expand=True);ttk.Label(frame,text='Ayarlar',style='Title.TLabel').pack(anchor='w');ttk.Label(frame,text='Yedeklerin saklanacağı klasör',style='Muted.TLabel').pack(anchor='w',pady=(15,5))
        row=ttk.Frame(frame);row.pack(fill='x');ttk.Entry(row,textvariable=self.backup_dir).pack(side='left',fill='x',expand=True);ttk.Button(row,text='Seç',command=lambda:self.choose(self.backup_dir)).pack(side='left',padx=(8,0))
        ttk.Label(frame,text='Varsayılanlara dön yalnızca aracın klasör ayarlarını sıfırlar.',style='Muted.TLabel').pack(anchor='w',pady=(14,6))
        row2=ttk.Frame(frame);row2.pack(fill='x');ttk.Button(row2,text='Varsayılanlara dön',command=lambda:self.reset(win)).pack(side='left');ttk.Button(row2,text='Kaydet',style='Accent.TButton',command=lambda:self.persist(win)).pack(side='right')
    def persist(self,win):
        try:save_settings(self.values());win.destroy();self.status.set('Ayarlar kaydedildi.')
        except OSError as exc:messagebox.showerror('Ayarlar kaydedilemedi',str(exc),parent=win)
    def reset(self,win):
        if not messagebox.askyesno('Varsayılanlara dön','Aracın klasör ayarları varsayılanlara dönsün mü? Çeviri dosyaları değişmez.',parent=win):return
        found=discover();self.tr.set(found['tr']);self.en.set(found.get('en',''));self.source.set(found.get('source',''));self.backup_dir.set(found['backup_dir']);self.persist(win)
    def make_backup(self):
        try:p=backup(self.tr.get(),self.backup_dir.get());self.status.set('Yedek oluşturuldu.');messagebox.showinfo('Yedek hazır',str(p),parent=self)
        except (OSError,ValueError) as exc:messagebox.showerror('Yedek oluşturulamadı',str(exc),parent=self)
    def restore_backup(self):
        path=filedialog.askopenfilename(parent=self,initialdir=self.backup_dir.get(),filetypes=[('Çeviri yedeği','*.zip')])
        if not path:return
        if not messagebox.askyesno('Yedeği geri yükle','Seçili Türkçe klasöründeki aynı adlı JSON dosyaları yedekteki sürümlerle değiştirilecek. Önce mevcut dosyalar yedeklenecek. Devam edilsin mi?',parent=self):return
        try:
            before,count=restore(path,self.tr.get(),self.backup_dir.get());self.status.set(f'{count} dosya geri yüklendi.');messagebox.showinfo('Geri yükleme tamamlandı',f'{count} dosya geri yüklendi.\nÖnceki durumun yedeği: {before or "Hedef boştu"}',parent=self)
        except Exception as exc:messagebox.showerror('Geri yüklenemedi',str(exc),parent=self)
    def open_folder(self):
        try:os.startfile(self.tr.get())
        except OSError as exc:messagebox.showerror('Klasör açılamadı',str(exc),parent=self)
    def start(self):
        self.run.configure(state='disabled');self.status.set('Dosyalar inceleniyor...');args=(self.tr.get(),self.en.get(),self.source.get().strip() or None)
        def work():
            try:self.pending.put(('ok',scan(*args)))
            except Exception as exc:self.pending.put(('error',str(exc)))
        threading.Thread(target=work,daemon=True).start()
    def search_code(self):
        self.run.configure(state='disabled');self.status.set('Kaynak kodu aranıyor...');source=self.source.get();term=self.query.get()
        def work():
            try:self.pending.put(('search',search_source(source,term)))
            except Exception as exc:self.pending.put(('error',str(exc)))
        threading.Thread(target=work,daemon=True).start()
    def poll(self):
        try:
            while True:
                kind,value=self.pending.get_nowait();self.run.configure(state='normal')
                if kind=='error':self.status.set('Denetim tamamlanamadı.');messagebox.showerror('Denetim hatası',value,parent=self)
                elif kind=='search':
                    self.result={'bulgular':value['bulgular']};self.filter.set('Tümü');self.summary.set(f"{len(value['bulgular'])} kaynak eşleşmesi" + (' · ilk 500 sonuç' if value['sinir'] else ''));self.status.set(f"{value['kaynak_dosya_sayisi']} dosya arandı.");self.export.configure(state='normal');self.refresh()
                else:
                    self.result=value;c=Counter(x['durum'] for x in value['bulgular']);self.summary.set(f"{value['referans_sayisi']} referans anahtarı  ·  {len(value['bulgular'])} bulgu  ·  {c['Kaynak adayı']} aday");self.status.set(f"{value['kaynak_dosya_sayisi']} kaynak dosyası tarandı.");self.export.configure(state='normal');self.refresh()
        except queue.Empty:pass
        self.after(150,self.poll)
    def refresh(self):
        if self.result is None:return
        self.tree.delete(*self.tree.get_children());q=self.query.get().casefold();choice=self.filter.get();self.visible=[]
        for r in self.result['bulgular']:
            if choice!='Tümü' and r['durum']!=choice:continue
            if q and q not in ' '.join(str(x) for x in r.values()).casefold():continue
            i=len(self.visible);self.visible.append(r);self.tree.insert('','end',iid=str(i),values=(r['durum'],r['dosya'],r['kaynak'].replace('\n',' ')))
    def select(self,event=None):
        selected=self.tree.selection()
        if not selected:return
        r=self.visible[int(selected[0])];self.github_link=github_source_url(r['konum'],self.source.get());self.github_button.configure(state='normal' if self.github_link else 'disabled');text=f"{r['aciklama']}\n\nKaynak: {r['kaynak']}\n\nÇeviri: {r['ceviri'] or '—'}\n\nKonum: {r['konum']}";self.detail.configure(state='normal');self.detail.delete('1.0','end');self.detail.insert('1.0',text);self.detail.configure(state='disabled')
    def open_github(self):
        if self.github_link:webbrowser.open(self.github_link)
    def save_csv(self):
        path=filedialog.asksaveasfilename(parent=self,defaultextension='.csv',filetypes=[('CSV dosyası','*.csv')],initialfile='vortex-ceviri-denetimi.csv')
        if path:
            try:export_csv(self.result,path);self.status.set('Rapor kaydedildi.')
            except OSError as exc:messagebox.showerror('Kaydedilemedi',str(exc),parent=self)

if __name__=='__main__':App().mainloop()
