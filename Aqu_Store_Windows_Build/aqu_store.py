import ctypes, ctypes.wintypes as wt, json, os, subprocess, threading, time, tkinter as tk
from tkinter import ttk, colorchooser, messagebox, simpledialog

APP_ID = "4262460"
ROOT = os.path.dirname(os.path.abspath(__file__))
CONFIG = os.path.join(ROOT, "aqu_store_config.json")
DEFAULT = {
    "game_title": "ROB RUN",
    "enabled": True,
    "active_profile": "Мой прицел",
    "profiles": {
        "Мой прицел": {"shape":"Точка","size":5,"thickness":2,"color":"#ffffff","outline":True,"opacity":100},
        "Зелёный крест": {"shape":"Крест","size":22,"thickness":2,"color":"#00ff66","outline":True,"opacity":100},
        "Круг": {"shape":"Круг","size":20,"thickness":2,"color":"#00ff66","outline":True,"opacity":100}
    },
    "color_enabled": False, "color_preset":"Яркие цвета", "brightness":0,
    "volume":75
}
user32 = ctypes.windll.user32
winmm = ctypes.windll.winmm

class RECT(ctypes.Structure):
    _fields_=[("left",ctypes.c_long),("top",ctypes.c_long),("right",ctypes.c_long),("bottom",ctypes.c_long)]

def load_cfg():
    try:
        with open(CONFIG,"r",encoding="utf-8") as f: d=json.load(f)
        out=json.loads(json.dumps(DEFAULT,ensure_ascii=False))
        out.update(d)
        if "profiles" not in d: out["profiles"]=DEFAULT["profiles"]
        return out
    except Exception: return json.loads(json.dumps(DEFAULT,ensure_ascii=False))

def save_cfg(d):
    with open(CONFIG,"w",encoding="utf-8") as f: json.dump(d,f,ensure_ascii=False,indent=2)

def active_game_rect(title):
    hwnd=user32.GetForegroundWindow()
    n=user32.GetWindowTextLengthW(hwnd)
    b=ctypes.create_unicode_buffer(n+1)
    user32.GetWindowTextW(hwnd,b,n+1)
    r=RECT()
    if hwnd and title.lower() in b.value.lower() and user32.GetWindowRect(hwnd,ctypes.byref(r)):
        return hwnd,r
    return None,None

class Overlay:
    def __init__(self,root,cfg):
        self.root,self.cfg=root,cfg
        self.win=tk.Toplevel(root); self.win.withdraw(); self.win.overrideredirect(True)
        self.win.configure(bg="#010101"); self.win.wm_attributes("-transparentcolor","#010101"); self.win.wm_attributes("-topmost",True)
        self.cv=tk.Canvas(self.win,width=120,height=120,bg="#010101",highlightthickness=0); self.cv.pack()
        self.colorwin=tk.Toplevel(root); self.colorwin.withdraw(); self.colorwin.overrideredirect(True)
        self.colorwin.configure(bg="#777777"); self.colorwin.wm_attributes("-topmost",True)
        self.colorwin.wm_attributes("-alpha",0.0)
        self._clickthrough(self.win); self._clickthrough(self.colorwin)
        self.draw(); self.poll()
    def _clickthrough(self,w):
        try:
            h=w.winfo_id(); style=user32.GetWindowLongW(h,-20)
            user32.SetWindowLongW(h,-20,style|0x00080000|0x00000020|0x00000080|0x08000000)
        except: pass
    def profile(self): return self.cfg["profiles"].get(self.cfg["active_profile"],DEFAULT["profiles"]["Мой прицел"])
    def draw(self):
        p=self.profile(); self.cv.delete("all"); c=60; s=max(2,min(90,int(p["size"]))); t=max(1,min(12,int(p["thickness"])))
        col=p["color"]; sh=p["shape"]; q=s/2; gap=max(3,s*.2)
        def ln(a,b,d,e,color,width): self.cv.create_line(a,b,d,e,fill=color,width=width,capstyle=tk.ROUND)
        if sh=="Точка":
            r=max(2,q/2)
            if p["outline"]: self.cv.create_oval(c-r-1,c-r-1,c+r+1,c+r+1,fill="#080808",outline="#080808")
            self.cv.create_oval(c-r,c-r,c+r,c+r,fill=col,outline=col)
        elif sh=="Круг":
            if p["outline"]: self.cv.create_oval(c-q-1,c-q-1,c+q+1,c+q+1,outline="#080808",width=t+2)
            self.cv.create_oval(c-q,c-q,c+q,c+q,outline=col,width=t)
        else:
            seg=[(c-q,c,c-gap,c),(c+gap,c,c+q,c),(c,c-q,c,c-gap),(c,c+gap,c,c+q)]
            if sh=="X":
                z=q*.72; seg=[(c-z,c-z,c+z,c+z),(c-z,c+z,c+z,c-z)]
            if p["outline"]:
                for a,b,d,e in seg: ln(a,b,d,e,"#080808",t+2)
            for a,b,d,e in seg: ln(a,b,d,e,col,t)
            if sh=="Точка + крест": self.cv.create_oval(c-2,c-2,c+2,c+2,fill=col,outline=col)
        try: self.win.attributes("-alpha",max(.2,min(1,p.get("opacity",100)/100)))
        except: pass
    def poll(self):
        try:
            hwnd,r=active_game_rect(self.cfg.get("game_title","ROB RUN"))
            if hwnd:
                x,y,w,h=r.left,r.top,r.right-r.left,r.bottom-r.top
                if self.cfg.get("enabled",True):
                    px,py=x+w//2-60,y+h//2-60
                    self.win.geometry(f"120x120+{px}+{py}"); self.win.deiconify()
                    user32.SetWindowPos(self.win.winfo_id(),-1,px,py,120,120,0x0010|0x0040)
                else: self.win.withdraw()
                if self.cfg.get("color_enabled",False):
                    self.colorwin.geometry(f"{w}x{h}+{x}+{y}")
                    preset=self.cfg.get("color_preset","Яркие цвета")
                    tint={"Тёплый":"#ffb36b","Холодный":"#8bbcff","Яркие цвета":"#ffffff","Мягкий":"#c8d8ff"}.get(preset,"#ffffff")
                    self.colorwin.configure(bg=tint)
                    alpha=min(.20,max(0,abs(int(self.cfg.get("brightness",0)))/500))
                    if int(self.cfg.get("brightness",0))<0: tint="#000000"; self.colorwin.configure(bg=tint)
                    self.colorwin.wm_attributes("-alpha",alpha); self.colorwin.deiconify()
                else: self.colorwin.withdraw()
            else:
                self.win.withdraw(); self.colorwin.withdraw()
        except: self.win.withdraw(); self.colorwin.withdraw()
        self.root.after(120,self.poll)

class App:
    def __init__(self,root):
        self.root=root; self.cfg=load_cfg(); self.root.title("Aqu Store · ROB RUN"); self.root.geometry("1020x700")
        self.root.minsize(900,620); self.root.configure(bg="#090a0d")
        self.overlay=Overlay(root,self.cfg); self.page=None
        self.build_shell(); self.show_page("Кроссхейр")
        self.root.protocol("WM_DELETE_WINDOW",self.close)
    def build_shell(self):
        bg="#090a0d"; panel="#15161b"; fg="#f4f4f5"; muted="#999ba5"
        top=tk.Frame(self.root,bg=bg,padx=22,pady=14); top.pack(fill="x")
        tk.Label(top,text="◉  Aqu Store",bg=bg,fg=fg,font=("Segoe UI",22,"bold")).pack(side="left")
        tk.Label(top,text="ROB RUN TOOLKIT",bg=bg,fg=muted,font=("Segoe UI",9,"bold")).pack(side="right",pady=12)
        tk.Frame(self.root,bg="#292b31",height=1).pack(fill="x")
        main=tk.Frame(self.root,bg=bg); main.pack(fill="both",expand=True)
        self.sidebar=tk.Frame(main,bg=panel,width=205,padx=12,pady=14); self.sidebar.pack(side="left",fill="y"); self.sidebar.pack_propagate(False)
        tk.Label(self.sidebar,text="РАЗДЕЛЫ",bg=panel,fg=muted,font=("Segoe UI",9,"bold")).pack(anchor="w",pady=(4,10))
        self.content=tk.Frame(main,bg=bg,padx=22,pady=20); self.content.pack(side="left",fill="both",expand=True)
        items=["Главная","Кроссхейр","Разрешение","Цветокоррекция","Звук","Оверлей","Карта","Урон и XP","Оптимизация","Пинг","Тиммейты","Маркетплейс","Лупа","Настройки"]
        for item in items:
            tk.Button(self.sidebar,text=item,anchor="w",command=lambda x=item:self.show_page(x),bg=panel,fg=fg,
                activebackground="#292c35",activeforeground=fg,relief="flat",bd=0,padx=12,pady=9,
                font=("Segoe UI",10)).pack(fill="x",pady=1)
        self.status=tk.Label(self.root,text="Сторонний инструмент. Не изменяет файлы или память ROB RUN.",bg="#111217",fg=muted,anchor="w",padx=15,pady=7,font=("Segoe UI",8))
        self.status.pack(fill="x",side="bottom")
    def clear(self):
        for w in self.content.winfo_children(): w.destroy()
    def heading(self,title,desc):
        tk.Label(self.content,text=title,bg="#090a0d",fg="#f4f4f5",font=("Segoe UI",22,"bold")).pack(anchor="w")
        tk.Label(self.content,text=desc,bg="#090a0d",fg="#9a9ba3",font=("Segoe UI",10)).pack(anchor="w",pady=(4,18))
    def card(self,title):
        f=tk.Frame(self.content,bg="#15161b",padx=18,pady=15); f.pack(fill="x",pady=7)
        tk.Label(f,text=title,bg="#15161b",fg="#f4f4f5",font=("Segoe UI",12,"bold")).pack(anchor="w")
        return f
    def btn(self,parent,text,cmd):
        return tk.Button(parent,text=text,command=cmd,bg="#f1f1f2",fg="#101116",relief="flat",padx=14,pady=8,font=("Segoe UI",9,"bold"))
    def show_page(self,name):
        self.page=name; self.clear()
        if name=="Кроссхейр": self.page_crosshair()
        elif name=="Цветокоррекция": self.page_color()
        elif name=="Звук": self.page_sound()
        elif name=="Пинг": self.page_ping()
        elif name=="Разрешение": self.page_resolution()
        elif name=="Лупа": self.page_magnifier()
        elif name=="Настройки": self.page_settings()
        else: self.page_info(name)
    def page_crosshair(self):
        self.heading("Кроссхейр","Создавай собственные прицелы, меняй форму, цвет и размер.")
        row=tk.Frame(self.content,bg="#090a0d"); row.pack(fill="both",expand=True)
        left=tk.Frame(row,bg="#15161b",padx=14,pady=14,width=230); left.pack(side="left",fill="y"); left.pack_propagate(False)
        tk.Label(left,text="ПРЕСЕТЫ",bg="#15161b",fg="#a0a2ab",font=("Segoe UI",9,"bold")).pack(anchor="w")
        self.lst=tk.Listbox(left,bg="#22242b",fg="white",selectbackground="#464a56",relief="flat",font=("Segoe UI",10),height=18)
        self.lst.pack(fill="both",expand=True,pady=9)
        for n in self.cfg["profiles"]: self.lst.insert("end",n)
        self.lst.bind("<<ListboxSelect>>",self.select_profile)
        rr=tk.Frame(left,bg="#15161b"); rr.pack(fill="x")
        for t,fn in [("＋",self.new_profile),("Сохранить",self.save_profile),("Удалить",self.delete_profile)]:
            tk.Button(rr,text=t,command=fn,bg="#2b2d35",fg="white",relief="flat").pack(side="left",expand=True,fill="x",padx=2)
        right=tk.Frame(row,bg="#15161b",padx=18,pady=14); right.pack(side="left",fill="both",expand=True,padx=(12,0))
        tk.Label(right,text="Редактор моего прицела",bg="#15161b",fg="white",font=("Segoe UI",16,"bold")).pack(anchor="w")
        self.shape=tk.StringVar(); self.size=tk.IntVar(); self.thick=tk.IntVar(); self.opacity=tk.IntVar(); self.color=tk.StringVar(); self.outline=tk.BooleanVar(); self.enabled=tk.BooleanVar(value=self.cfg.get("enabled",True))
        self.field(right,"Форма")
        cb=ttk.Combobox(right,textvariable=self.shape,state="readonly",values=["Точка","Крест","Точка + крест","Круг","X"]); cb.pack(fill="x",pady=(0,8)); cb.bind("<<ComboboxSelected>>",lambda e:self.apply_cross())
        self.slider(right,"Размер",self.size,2,70)
        self.slider(right,"Толщина",self.thick,1,10)
        self.slider(right,"Прозрачность",self.opacity,20,100)
        self.field(right,"Цвет")
        cr=tk.Frame(right,bg="#15161b"); cr.pack(fill="x",pady=5)
        self.colorchip=tk.Label(cr,text="       ",bg="#ffffff"); self.colorchip.pack(side="left")
        tk.Button(cr,text="Выбрать цвет…",command=self.pick_color,bg="#2b2d35",fg="white",relief="flat").pack(side="left",padx=10)
        tk.Checkbutton(right,text="Чёрная обводка",variable=self.outline,command=self.apply_cross,bg="#15161b",fg="white",selectcolor="#292b32",activebackground="#15161b").pack(anchor="w",pady=6)
        tk.Checkbutton(right,text="Показывать прицел в игре",variable=self.enabled,command=self.toggle_cross,bg="#15161b",fg="white",selectcolor="#292b32",activebackground="#15161b").pack(anchor="w")
        self.field(right,"Предпросмотр")
        self.prev=tk.Canvas(right,bg="#08090c",height=90,highlightthickness=0); self.prev.pack(fill="x",pady=5); self.prev.bind("<Configure>",lambda e:self.preview())
        self.load_profile(self.cfg["active_profile"])
        if self.lst.size():
            names=list(self.cfg["profiles"]); idx=names.index(self.cfg["active_profile"]) if self.cfg["active_profile"] in names else 0
            self.lst.selection_set(idx)
    def field(self,p,t): tk.Label(p,text=t,bg=p["bg"],fg="#c7c8ce",font=("Segoe UI",9,"bold")).pack(anchor="w",pady=(7,2))
    def slider(self,p,label,var,a,b):
        self.field(p,label); tk.Scale(p,from_=a,to=b,orient="horizontal",variable=var,command=lambda v:self.apply_cross(),bg=p["bg"],fg="white",troughcolor="#373941",highlightthickness=0,bd=0).pack(fill="x")
    def current(self): return {"shape":self.shape.get(),"size":self.size.get(),"thickness":self.thick.get(),"color":self.color.get(),"outline":self.outline.get(),"opacity":self.opacity.get()}
    def load_profile(self,n):
        p=self.cfg["profiles"][n]; self.cfg["active_profile"]=n
        self.shape.set(p["shape"]); self.size.set(p["size"]); self.thick.set(p["thickness"]); self.color.set(p["color"]); self.outline.set(p["outline"]); self.opacity.set(p["opacity"])
        self.colorchip.configure(bg=self.color.get()); self.apply_cross()
    def select_profile(self,e=None):
        s=self.lst.curselection()
        if s:self.load_profile(self.lst.get(s[0]))
    def apply_cross(self):
        if not hasattr(self,"shape"): return
        self.cfg["profiles"][self.cfg["active_profile"]]=self.current(); self.overlay.draw(); self.preview()
    def preview(self):
        if not hasattr(self,"prev"):return
        c=self.prev;c.delete("all"); x=max(1,c.winfo_width()//2);y=45;p=self.current();s=p["size"];t=p["thickness"];col=p["color"];q=s/2;g=max(3,s*.2)
        if p["shape"]=="Точка": c.create_oval(x-max(2,q/2),y-max(2,q/2),x+max(2,q/2),y+max(2,q/2),fill=col,outline=col)
        elif p["shape"]=="Круг":c.create_oval(x-q,y-q,x+q,y+q,outline=col,width=t)
        else:
            seg=[(x-q,y,x-g,y),(x+g,y,x+q,y),(x,y-q,x,y-g),(x,y+g,x,y+q)]
            if p["shape"]=="X":z=q*.7;seg=[(x-z,y-z,x+z,y+z),(x-z,y+z,x+z,y-z)]
            for a,b,d,e in seg:c.create_line(a,b,d,e,fill=col,width=t,capstyle="round")
            if p["shape"]=="Точка + крест":c.create_oval(x-2,y-2,x+2,y+2,fill=col,outline=col)
    def toggle_cross(self): self.cfg["enabled"]=self.enabled.get()
    def pick_color(self):
        c=colorchooser.askcolor(self.color.get())
        if c and c[1]:self.color.set(c[1]);self.colorchip.configure(bg=c[1]);self.apply_cross()
    def new_profile(self):
        n=simpledialog.askstring("Новый пресет","Название прицела:")
        if n and n.strip() and n.strip() not in self.cfg["profiles"]:
            n=n.strip();self.cfg["profiles"][n]=self.current();self.cfg["active_profile"]=n;self.lst.insert("end",n);self.lst.selection_clear(0,"end");self.lst.selection_set("end");save_cfg(self.cfg)
    def save_profile(self):
        self.cfg["profiles"][self.cfg["active_profile"]]=self.current();save_cfg(self.cfg);messagebox.showinfo("Aqu Store","Пресет сохранён.")
    def delete_profile(self):
        n=self.cfg["active_profile"]
        if len(self.cfg["profiles"])<2:messagebox.showinfo("Aqu Store","Нужен хотя бы один пресет.");return
        if messagebox.askyesno("Удалить",f"Удалить пресет «{n}»?"):
            del self.cfg["profiles"][n];self.cfg["active_profile"]=next(iter(self.cfg["profiles"]));self.lst.delete(0,"end")
            for x in self.cfg["profiles"]:self.lst.insert("end",x)
            self.load_profile(self.cfg["active_profile"]);self.lst.selection_set(0);save_cfg(self.cfg)
    def page_color(self):
        self.heading("Цветокоррекция","Экранный фильтр поверх активного окна ROB RUN. Это не меняет графику игры.")
        f=self.card("Фильтр цвета")
        self.color_on=tk.BooleanVar(value=self.cfg.get("color_enabled",False))
        tk.Checkbutton(f,text="Включить цветовой фильтр",variable=self.color_on,command=self.apply_color,bg="#15161b",fg="white",selectcolor="#292b32",activebackground="#15161b").pack(anchor="w",pady=8)
        self.preset=tk.StringVar(value=self.cfg.get("color_preset","Яркие цвета"))
        ttk.Combobox(f,textvariable=self.preset,state="readonly",values=["Яркие цвета","Тёплый","Холодный","Мягкий"]).pack(fill="x",pady=8)
        self.bright=tk.IntVar(value=self.cfg.get("brightness",0))
        tk.Label(f,text="Сила эффекта / затемнение",bg="#15161b",fg="#c7c8ce").pack(anchor="w")
        tk.Scale(f,from_=-100,to=100,orient="horizontal",variable=self.bright,command=lambda v:self.apply_color(),bg="#15161b",fg="white",troughcolor="#373941",highlightthickness=0).pack(fill="x")
        self.btn(f,"Применить фильтр",self.apply_color).pack(anchor="e",pady=8)
        tk.Label(self.content,text="Примечание: фильтр может влиять на всё окно игры целиком; поддержка зависит от режима отображения.",bg="#090a0d",fg="#9a9ba3",wraplength=700).pack(anchor="w",pady=10)
    def apply_color(self):
        self.cfg["color_enabled"]=self.color_on.get();self.cfg["color_preset"]=self.preset.get();self.cfg["brightness"]=self.bright.get()
        self.overlay.poll()
    def page_sound(self):
        self.heading("Звук","Регулировка общей громкости Windows. Отдельный микшер игры пока не подключён.")
        f=self.card("Системная громкость")
        self.vol=tk.IntVar(value=self.cfg.get("volume",75))
        tk.Scale(f,from_=0,to=100,orient="horizontal",variable=self.vol,command=self.set_volume,bg="#15161b",fg="white",troughcolor="#373941",highlightthickness=0).pack(fill="x",pady=12)
        self.btn(f,"Применить громкость",lambda:self.set_volume(self.vol.get())).pack(anchor="e")
    def set_volume(self,v):
        val=int(float(v)); self.cfg["volume"]=val; packed=int(0xFFFF*val/100); winmm.waveOutSetVolume(0,packed|(packed<<16))
    def page_ping(self):
        self.heading("Оптимизация пинга","Проверка соединения до выбранного адреса. Не меняет сетевые настройки.")
        f=self.card("Проверка задержки")
        self.host=tk.StringVar(value="store.steampowered.com")
        tk.Entry(f,textvariable=self.host,bg="#24262d",fg="white",insertbackground="white",relief="flat").pack(fill="x",ipady=8,pady=8)
        self.ping_result=tk.Label(f,text="Нажми «Проверить» для измерения задержки.",bg="#15161b",fg="#c7c8ce")
        self.ping_result.pack(anchor="w",pady=8)
        self.btn(f,"Проверить соединение",self.run_ping).pack(anchor="e")
    def run_ping(self):
        host=self.host.get().strip()
        if not host:return
        self.ping_result.configure(text="Проверяю…")
        def work():
            try:
                out=subprocess.check_output(["ping","-n","4",host],stderr=subprocess.STDOUT,timeout=12,creationflags=0x08000000).decode(errors="ignore")
                lines=[x.strip() for x in out.splitlines() if "Average" in x or "Среднее" in x or "TTL=" in x]
                result="\n".join(lines[-5:]) or out[-450:]
            except Exception as e:result=f"Не удалось выполнить проверку: {e}"
            self.root.after(0,lambda:self.ping_result.configure(text=result))
        threading.Thread(target=work,daemon=True).start()
    def page_resolution(self):
        self.heading("Разрешение","Безопасные подсказки для настройки экрана.")
        f=self.card("Разрешение Windows")
        tk.Label(f,text="Изменение разрешения через приложение может свернуть игру или изменить масштаб рабочего стола. Поэтому Aqu Store не применяет его автоматически.",bg="#15161b",fg="#c7c8ce",wraplength=700,justify="left").pack(anchor="w",pady=10)
        self.btn(f,"Открыть параметры дисплея Windows",lambda:os.startfile("ms-settings:display")).pack(anchor="w")
        f2=self.card("Подсказка")
        tk.Label(f2,text="Для ROB RUN сначала проверь режим «Полный экран» или «Окно без рамки» в настройках самой игры.",bg="#15161b",fg="#c7c8ce",wraplength=700,justify="left").pack(anchor="w")
    def page_magnifier(self):
        self.heading("Лупа","Встроенная лупа Windows.")
        f=self.card("Увеличение экрана")
        tk.Label(f,text="Aqu Store может открыть системную лупу Windows. Используй её стандартные клавиши: Win + плюс — увеличить, Win + Esc — закрыть.",bg="#15161b",fg="#c7c8ce",wraplength=700,justify="left").pack(anchor="w",pady=10)
        self.btn(f,"Открыть лупу Windows",lambda:subprocess.Popen("magnify.exe")).pack(anchor="w")
    def page_settings(self):
        self.heading("Настройки","Основные параметры Aqu Store.")
        f=self.card("Распознавание окна игры")
        self.game_title=tk.StringVar(value=self.cfg.get("game_title","ROB RUN"))
        tk.Label(f,text="Часть заголовка окна:",bg="#15161b",fg="#c7c8ce").pack(anchor="w")
        tk.Entry(f,textvariable=self.game_title,bg="#24262d",fg="white",insertbackground="white",relief="flat").pack(fill="x",ipady=7,pady=8)
        self.btn(f,"Сохранить настройки",self.save_settings).pack(anchor="e")
        f2=self.card("О программе")
        tk.Label(f2,text="Aqu Store — сторонняя утилита для настройки экранного прицела и вспомогательных функций. Неофициальный проект.",bg="#15161b",fg="#c7c8ce",wraplength=700,justify="left").pack(anchor="w")
    def save_settings(self):
        self.cfg["game_title"]=self.game_title.get().strip() or "ROB RUN";save_cfg(self.cfg);messagebox.showinfo("Aqu Store","Настройки сохранены.")
    def page_info(self,name):
        descriptions={
            "Главная":"Добро пожаловать в Aqu Store. Выбери модуль слева.",
            "Оверлей":"Экранный оверлей прицела включается автоматически, когда активным становится окно ROB RUN. Отдельная панель внутриигрового меню не реализована.",
            "Карта":"Для отображения игровой карты нужны доступные игровые данные или API. Внешняя карта в этой версии не подключена.",
            "Урон и XP":"Счётчик урона и XP требует игрового источника данных. Aqu Store не читает память игры и не подменяет игровые данные.",
            "Оптимизация":"Автоматическое изменение системных параметров не выполняется. Это помогает избежать нестабильных настроек Windows.",
            "Тиммейты":"Синхронизация команды требует сервера или интеграции с игрой; пока модуль не подключён.",
            "Маркетплейс":"Встроенный каталог пресетов прицела доступен в разделе «Кроссхейр». Онлайн-маркетплейс пока не подключён."
        }
        self.heading(name,descriptions.get(name,"Раздел Aqu Store"))
        f=self.card("Состояние модуля")
        txt=descriptions.get(name,"Функция пока не подключена.")
        tk.Label(f,text=txt,bg="#15161b",fg="#c7c8ce",wraplength=700,justify="left").pack(anchor="w",pady=8)
        if name=="Главная":
            self.btn(f,"Запустить ROB RUN в Steam",lambda:os.startfile(f"steam://run/{APP_ID}")).pack(anchor="w",pady=8)
    def close(self):
        try:save_cfg(self.cfg)
        except:pass
        self.root.destroy()

if __name__=="__main__":
    if os.name!="nt": raise SystemExit("Aqu Store предназначен для Windows.")
    root=tk.Tk(); app=App(root); root.mainloop()
