import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import sqlite3
import csv
import json
import os
import random
import string
from datetime import date, datetime

# ── Banco de dados ─────────────────────────────────────────────────────────
DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "ubs.db")

def conectar():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn

def inicializar():
    conn = conectar()
    conn.executescript("""
    CREATE TABLE IF NOT EXISTS pacientes (
        id              INTEGER PRIMARY KEY AUTOINCREMENT,
        nome            TEXT NOT NULL,
        cpf             TEXT UNIQUE,
        cns             TEXT UNIQUE,
        data_nascimento TEXT,
        sexo            TEXT,
        telefone        TEXT,
        endereco        TEXT,
        bairro          TEXT,
        cep             TEXT,
        nome_mae        TEXT,
        observacoes     TEXT,
        criado_em       TEXT DEFAULT (datetime('now','localtime')),
        atualizado_em   TEXT DEFAULT (datetime('now','localtime'))
    );
    CREATE TABLE IF NOT EXISTS guias_exames (
        id               INTEGER PRIMARY KEY AUTOINCREMENT,
        numero_guia      TEXT UNIQUE NOT NULL,
        paciente_id      INTEGER REFERENCES pacientes(id),
        tipo_exame       TEXT NOT NULL,
        cid              TEXT,
        solicitante      TEXT,
        unidade_exec     TEXT,
        data_solicitacao TEXT DEFAULT (date('now','localtime')),
        status           TEXT DEFAULT 'Pendente',
        observacoes      TEXT,
        criado_em        TEXT DEFAULT (datetime('now','localtime'))
    );
    CREATE TABLE IF NOT EXISTS consultas (
        id               INTEGER PRIMARY KEY AUTOINCREMENT,
        numero_req       TEXT UNIQUE NOT NULL,
        paciente_id      INTEGER REFERENCES pacientes(id),
        especialidade    TEXT NOT NULL,
        medico_solicitante TEXT,
        cid              TEXT,
        prioridade       TEXT DEFAULT 'Normal',
        data_solicitacao TEXT DEFAULT (date('now','localtime')),
        data_agendada    TEXT,
        status           TEXT DEFAULT 'Aguardando',
        observacoes      TEXT,
        criado_em        TEXT DEFAULT (datetime('now','localtime'))
    );
    """)
    conn.commit()
    conn.close()

# ── Operacoes no banco ─────────────────────────────────────────────────────
def salvar_paciente(dados):
    conn = conectar()
    cur  = conn.cursor()
    cpf  = dados.get("cpf", "").replace(".", "").replace("-", "").strip()
    row  = None
    if cpf:
        row = conn.execute(
            "SELECT * FROM pacientes WHERE replace(replace(cpf,'.',''),'-','')=?",
            (cpf,)).fetchone()
    if row:
        dados["atualizado_em"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        dados["id"] = row["id"]
        sc = ", ".join(f"{k}=:{k}" for k in dados if k != "id")
        cur.execute(f"UPDATE pacientes SET {sc} WHERE id=:id", dados)
    else:
        cols = ", ".join(dados.keys())
        vals = ", ".join(f":{k}" for k in dados.keys())
        cur.execute(f"INSERT INTO pacientes ({cols}) VALUES ({vals})", dados)
    conn.commit()
    conn.close()

def buscar_pacientes(termo=""):
    conn = conectar()
    like = f"%{termo}%"
    rows = conn.execute(
        "SELECT * FROM pacientes WHERE nome LIKE ? OR cpf LIKE ? OR cns LIKE ? ORDER BY nome",
        (like, like, like)).fetchall()
    conn.close()
    return [dict(r) for r in rows]

def salvar_guia(dados):
    conn = conectar()
    cols = ", ".join(dados.keys())
    vals = ", ".join(f":{k}" for k in dados.keys())
    conn.execute(f"INSERT INTO guias_exames ({cols}) VALUES ({vals})", dados)
    conn.commit()
    conn.close()

def buscar_guias(termo=""):
    conn = conectar()
    rows = conn.execute("""
        SELECT g.*, p.nome AS paciente_nome
        FROM guias_exames g LEFT JOIN pacientes p ON p.id=g.paciente_id
        WHERE g.numero_guia LIKE ? OR p.nome LIKE ?
        ORDER BY g.criado_em DESC
    """, (f"%{termo}%", f"%{termo}%")).fetchall()
    conn.close()
    return [dict(r) for r in rows]

def salvar_consulta(dados):
    conn = conectar()
    cols = ", ".join(dados.keys())
    vals = ", ".join(f":{k}" for k in dados.keys())
    conn.execute(f"INSERT INTO consultas ({cols}) VALUES ({vals})", dados)
    conn.commit()
    conn.close()

def buscar_consultas(termo=""):
    conn = conectar()
    rows = conn.execute("""
        SELECT c.*, p.nome AS paciente_nome
        FROM consultas c LEFT JOIN pacientes p ON p.id=c.paciente_id
        WHERE c.numero_req LIKE ? OR p.nome LIKE ?
        ORDER BY c.criado_em DESC
    """, (f"%{termo}%", f"%{termo}%")).fetchall()
    conn.close()
    return [dict(r) for r in rows]

def stats_do_dia():
    hoje = date.today().isoformat()
    conn = conectar()
    p = conn.execute("SELECT COUNT(*) FROM pacientes WHERE date(criado_em)=?", (hoje,)).fetchone()[0]
    g = conn.execute("SELECT COUNT(*) FROM guias_exames WHERE date(criado_em)=?", (hoje,)).fetchone()[0]
    c = conn.execute("SELECT COUNT(*) FROM consultas WHERE date(criado_em)=?", (hoje,)).fetchone()[0]
    conn.close()
    return {"pacientes": p, "guias": g, "consultas": c}

def todos_registros():
    conn = conectar()
    p = [dict(r) for r in conn.execute("SELECT * FROM pacientes ORDER BY nome").fetchall()]
    g = [dict(r) for r in conn.execute("""
        SELECT g.*, p.nome AS paciente_nome FROM guias_exames g
        LEFT JOIN pacientes p ON p.id=g.paciente_id
        ORDER BY g.criado_em DESC""").fetchall()]
    c = [dict(r) for r in conn.execute("""
        SELECT c.*, p.nome AS paciente_nome FROM consultas c
        LEFT JOIN pacientes p ON p.id=c.paciente_id
        ORDER BY c.criado_em DESC""").fetchall()]
    conn.close()
    return {"pacientes": p, "guias": g, "consultas": c}

# ── Cores ──────────────────────────────────────────────────────────────────
C = {
    "fundo":   "#0F1923",
    "painel":  "#162030",
    "card":    "#1E2D3D",
    "borda":   "#2A3F54",
    "verde":   "#00C9A7",
    "azul":    "#0096C7",
    "roxo":    "#7B2D8B",
    "verm":    "#C0392B",
    "amarelo": "#FFD166",
    "texto":   "#E8F0F7",
    "sub":     "#7A9BBF",
}

TIPOS_EXAMES = [
    "Hemograma completo", "Glicemia de jejum",
    "Colesterol total e fracoes", "Triglicerideos",
    "Ureia e Creatinina", "TGO / TGP", "TSH / T4 livre",
    "Urina tipo I (EAS)", "Parasitologico de fezes",
    "Cultura de urina", "Eletrocardiograma",
    "Radiografia de torax", "Ultrassom abdominal",
    "Mamografia", "Papanicolau", "PSA", "HbA1c",
    "Coagulograma", "Sorologia HIV", "Sorologia Sifilis", "Outro",
]

ESPECIALIDADES = [
    "Clinica Geral", "Cardiologia", "Dermatologia",
    "Endocrinologia", "Gastroenterologia", "Ginecologia",
    "Neurologia", "Oftalmologia", "Ortopedia",
    "Otorrinolaringologia", "Pediatria", "Pneumologia",
    "Psiquiatria", "Reumatologia", "Urologia",
    "Oncologia", "Geriatria",
]

def num_guia():
    return f"GE{date.today().strftime('%Y%m%d')}{''.join(random.choices(string.digits,k=5))}"

def num_req():
    return f"RC{date.today().strftime('%Y%m%d')}{''.join(random.choices(string.digits,k=4))}"

# ── Helpers de UI ──────────────────────────────────────────────────────────
def campo(parent, label, row, col=0, colspan=1, cor_acento=None):
    cor = cor_acento or C["verde"]
    tk.Label(parent, text=label, font=("Segoe UI", 9),
             bg=C["card"], fg=C["sub"], anchor="w").grid(
        row=row*2, column=col, columnspan=colspan,
        sticky="w", padx=10, pady=(10,2))
    var = tk.StringVar()
    tk.Entry(parent, textvariable=var,
             font=("Segoe UI", 10),
             bg=C["painel"], fg=C["texto"],
             insertbackground=cor,
             relief="flat", bd=0).grid(
        row=row*2+1, column=col, columnspan=colspan,
        sticky="ew", padx=10, pady=(0,4), ipady=6)
    return var

# ══════════════════════════════════════════════════════════════════════════
#  TELAS
# ══════════════════════════════════════════════════════════════════════════

class TelaCadastro(tk.Frame):
    def __init__(self, parent):
        super().__init__(parent, bg=C["fundo"])
        self._resultados = []
        self._build()

    def _build(self):
        tk.Frame(self, bg=C["azul"], height=5).pack(fill="x")
        tk.Label(self, text="Cadastro de Pacientes",
                 font=("Segoe UI",16,"bold"),
                 bg=C["fundo"], fg=C["texto"]).pack(anchor="w", padx=24, pady=(14,4))

        # Busca
        bf = tk.Frame(self, bg=C["fundo"], padx=24)
        bf.pack(fill="x", pady=(0,10))
        tk.Label(bf, text="Buscar por nome, CPF ou CNS:",
                 font=("Segoe UI",9), bg=C["fundo"], fg=C["sub"]).pack(anchor="w")
        linha = tk.Frame(bf, bg=C["fundo"])
        linha.pack(fill="x", pady=4)
        self.v_busca = tk.StringVar()
        tk.Entry(linha, textvariable=self.v_busca,
                 font=("Segoe UI",11), bg=C["card"], fg=C["texto"],
                 insertbackground=C["azul"], relief="flat", bd=0,
                 width=34).pack(side="left", ipady=7, padx=(0,8))
        tk.Button(linha, text="Buscar", command=self._buscar,
                  font=("Segoe UI",10), bg=C["azul"], fg=C["fundo"],
                  relief="flat", cursor="hand2", padx=16, pady=6).pack(side="left", padx=4)
        tk.Button(linha, text="+ Novo", command=self._limpar,
                  font=("Segoe UI",10), bg=C["verde"], fg=C["fundo"],
                  relief="flat", cursor="hand2", padx=16, pady=6).pack(side="left", padx=4)

        # Main
        main = tk.Frame(self, bg=C["fundo"], padx=24)
        main.pack(fill="both", expand=True)
        main.columnconfigure(0, weight=1)
        main.columnconfigure(1, weight=3)

        # Lista
        lf = tk.Frame(main, bg=C["card"],
                      highlightbackground=C["borda"], highlightthickness=1)
        lf.grid(row=0, column=0, sticky="nsew", padx=(0,10))
        tk.Label(lf, text="Resultados",
                 font=("Segoe UI",10,"bold"),
                 bg=C["azul"], fg=C["fundo"], pady=8).pack(fill="x")
        self.lista = tk.Listbox(lf, font=("Segoe UI",10),
                                bg=C["card"], fg=C["texto"],
                                selectbackground=C["azul"],
                                selectforeground=C["fundo"],
                                relief="flat", bd=0, activestyle="none")
        self.lista.pack(fill="both", expand=True, padx=6, pady=6)
        self.lista.bind("<<ListboxSelect>>", self._selecionar)

        # Formulario
        fo = tk.Frame(main, bg=C["card"],
                      highlightbackground=C["borda"], highlightthickness=1)
        fo.grid(row=0, column=1, sticky="nsew")
        fo.columnconfigure(0, weight=1)
        tk.Label(fo, text="Dados do Paciente",
                 font=("Segoe UI",11,"bold"),
                 bg=C["azul"], fg=C["fundo"], pady=8).grid(row=0, column=0, sticky="ew")

        f = tk.Frame(fo, bg=C["card"])
        f.grid(row=1, column=0, sticky="nsew", padx=4)
        for i in range(4): f.columnconfigure(i, weight=1)

        self.v_nome = campo(f, "Nome completo *", 0, colspan=4, cor_acento=C["azul"])
        self.v_cpf  = campo(f, "CPF",  1, col=0, cor_acento=C["azul"])
        self.v_cns  = campo(f, "CNS",  1, col=1, cor_acento=C["azul"])
        self.v_nasc = campo(f, "Data de Nascimento (DD/MM/AAAA)", 2, cor_acento=C["azul"])
        self.v_tel  = campo(f, "Telefone", 3, cor_acento=C["azul"])
        self.v_end  = campo(f, "Endereco", 4, colspan=2, cor_acento=C["azul"])
        self.v_bai  = campo(f, "Bairro", 5, cor_acento=C["azul"])
        self.v_cep  = campo(f, "CEP", 5, col=1, cor_acento=C["azul"])
        self.v_mae  = campo(f, "Nome da mae", 6, colspan=4, cor_acento=C["azul"])

        tk.Label(f, text="Sexo", font=("Segoe UI",9),
                 bg=C["card"], fg=C["sub"]).grid(
            row=5, column=2, sticky="w", padx=10, pady=(10,2))
        self.v_sexo = tk.StringVar()
        ttk.Combobox(f, textvariable=self.v_sexo,
                     values=["Feminino","Masculino","Nao informado"],
                     state="readonly", font=("Segoe UI",10)).grid(
            row=6, column=2, sticky="ew", padx=10, ipady=4)

        tk.Label(f, text="Observacoes", font=("Segoe UI",9),
                 bg=C["card"], fg=C["sub"]).grid(
            row=14, column=0, columnspan=4, sticky="w", padx=10, pady=(10,2))
        self.obs = tk.Text(f, height=3, font=("Segoe UI",10),
                           bg=C["painel"], fg=C["texto"],
                           insertbackground=C["azul"],
                           relief="flat", bd=0)
        self.obs.grid(row=15, column=0, columnspan=4,
                      sticky="ew", padx=10, pady=(0,8))

        btnf = tk.Frame(fo, bg=C["card"], pady=12)
        btnf.grid(row=2, column=0, sticky="ew")
        tk.Button(btnf, text="Salvar Cadastro", command=self._salvar,
                  font=("Segoe UI",10,"bold"),
                  bg=C["azul"], fg=C["fundo"],
                  relief="flat", cursor="hand2",
                  padx=20, pady=8).pack(side="left", padx=12)
        tk.Button(btnf, text="Limpar", command=self._limpar,
                  font=("Segoe UI",10),
                  bg=C["painel"], fg=C["sub"],
                  relief="flat", cursor="hand2",
                  padx=14, pady=8).pack(side="left")

    def _buscar(self):
        self._resultados = buscar_pacientes(self.v_busca.get().strip())
        self.lista.delete(0,"end")
        for p in self._resultados:
            self.lista.insert("end", f"  {p['nome']}  —  {p.get('cpf','')}")

    def _selecionar(self, _=None):
        sel = self.lista.curselection()
        if not sel: return
        p = self._resultados[sel[0]]
        self.v_nome.set(p.get("nome",""))
        self.v_cpf.set(p.get("cpf",""))
        self.v_cns.set(p.get("cns",""))
        self.v_nasc.set(p.get("data_nascimento",""))
        self.v_sexo.set(p.get("sexo",""))
        self.v_tel.set(p.get("telefone",""))
        self.v_end.set(p.get("endereco",""))
        self.v_bai.set(p.get("bairro",""))
        self.v_cep.set(p.get("cep",""))
        self.v_mae.set(p.get("nome_mae",""))
        self.obs.delete("1.0","end")
        self.obs.insert("end", p.get("observacoes","") or "")

    def _limpar(self):
        for v in [self.v_nome,self.v_cpf,self.v_cns,self.v_nasc,
                  self.v_sexo,self.v_tel,self.v_end,self.v_bai,
                  self.v_cep,self.v_mae]:
            v.set("")
        self.obs.delete("1.0","end")

    def _salvar(self):
        nome = self.v_nome.get().strip()
        if not nome:
            messagebox.showerror("Obrigatorio","O nome e obrigatorio.")
            return
        salvar_paciente({
            "nome": nome, "cpf": self.v_cpf.get().strip(),
            "cns": self.v_cns.get().strip(),
            "data_nascimento": self.v_nasc.get().strip(),
            "sexo": self.v_sexo.get(),
            "telefone": self.v_tel.get().strip(),
            "endereco": self.v_end.get().strip(),
            "bairro": self.v_bai.get().strip(),
            "cep": self.v_cep.get().strip(),
            "nome_mae": self.v_mae.get().strip(),
            "observacoes": self.obs.get("1.0","end").strip(),
        })
        messagebox.showinfo("Salvo!", f"Paciente cadastrado!\n{nome}")
        self._limpar()
        self._buscar()


class TelaGuias(tk.Frame):
    def __init__(self, parent):
        super().__init__(parent, bg=C["fundo"])
        self._pac_id = None
        self._build()

    def _build(self):
        tk.Frame(self, bg=C["roxo"], height=5).pack(fill="x")
        tk.Label(self, text="Guias de Exames",
                 font=("Segoe UI",16,"bold"),
                 bg=C["fundo"], fg=C["texto"]).pack(anchor="w", padx=24, pady=(14,4))

        main = tk.Frame(self, bg=C["fundo"], padx=24)
        main.pack(fill="both", expand=True)
        main.columnconfigure(0, weight=1)
        main.columnconfigure(1, weight=2)

        # Formulario
        ff = tk.Frame(main, bg=C["card"],
                      highlightbackground=C["borda"], highlightthickness=1)
        ff.grid(row=0, column=0, sticky="nsew", padx=(0,10))
        tk.Label(ff, text="Nova Guia",
                 font=("Segoe UI",11,"bold"),
                 bg=C["roxo"], fg="white", pady=8).pack(fill="x")

        f = tk.Frame(ff, bg=C["card"], padx=12)
        f.pack(fill="both", expand=True, pady=6)
        f.columnconfigure(0, weight=1)

        def lbl(txt, row):
            tk.Label(f, text=txt, font=("Segoe UI",9),
                     bg=C["card"], fg=C["sub"]).grid(
                row=row*2, column=0, sticky="w", pady=(8,2))
            var = tk.StringVar()
            tk.Entry(f, textvariable=var,
                     font=("Segoe UI",10),
                     bg=C["painel"], fg=C["texto"],
                     insertbackground=C["roxo"],
                     relief="flat", bd=0).grid(
                row=row*2+1, column=0, sticky="ew", pady=(0,2), ipady=6)
            return var

        # Numero guia
        tk.Label(f, text="Numero da Guia", font=("Segoe UI",9),
                 bg=C["card"], fg=C["sub"]).grid(row=0, column=0, sticky="w", pady=(8,2))
        self.v_num = tk.StringVar(value=num_guia())
        nf = tk.Frame(f, bg=C["card"])
        nf.grid(row=1, column=0, sticky="ew")
        nf.columnconfigure(0, weight=1)
        tk.Entry(nf, textvariable=self.v_num,
                 font=("Segoe UI",10), bg=C["painel"], fg=C["sub"],
                 relief="flat", bd=0, state="readonly").grid(row=0, column=0, sticky="ew", ipady=6)
        tk.Button(nf, text="Gerar novo",
                  command=lambda: self.v_num.set(num_guia()),
                  font=("Segoe UI",8), bg=C["borda"], fg=C["texto"],
                  relief="flat", cursor="hand2", padx=8).grid(row=0, column=1, padx=(6,0))

        # Paciente
        tk.Label(f, text="Paciente", font=("Segoe UI",9),
                 bg=C["card"], fg=C["sub"]).grid(row=2, column=0, sticky="w", pady=(8,2))
        pf = tk.Frame(f, bg=C["card"])
        pf.grid(row=3, column=0, sticky="ew")
        pf.columnconfigure(0, weight=1)
        self.v_pb = tk.StringVar()
        tk.Entry(pf, textvariable=self.v_pb,
                 font=("Segoe UI",10), bg=C["painel"], fg=C["texto"],
                 insertbackground=C["roxo"], relief="flat", bd=0).grid(
            row=0, column=0, sticky="ew", ipady=6)
        tk.Button(pf, text="Buscar", command=self._buscar_pac,
                  font=("Segoe UI",8), bg=C["azul"], fg=C["fundo"],
                  relief="flat", cursor="hand2", padx=8).grid(row=0, column=1, padx=(6,0))
        self.v_pac_nome = tk.StringVar()
        tk.Label(f, textvariable=self.v_pac_nome,
                 font=("Segoe UI",9,"italic"),
                 bg=C["card"], fg=C["verde"]).grid(row=4, column=0, sticky="w")

        # Tipo exame
        tk.Label(f, text="Tipo de Exame *", font=("Segoe UI",9),
                 bg=C["card"], fg=C["sub"]).grid(row=6, column=0, sticky="w", pady=(8,2))
        self.v_tipo = tk.StringVar()
        ttk.Combobox(f, textvariable=self.v_tipo,
                     values=TIPOS_EXAMES, state="readonly",
                     font=("Segoe UI",10)).grid(row=7, column=0, sticky="ew", ipady=4)

        self.v_cid     = lbl("CID-10", 4)
        self.v_medico  = lbl("Medico Solicitante", 5)
        self.v_unidade = lbl("Unidade Executante", 6)

        tk.Label(f, text="Status", font=("Segoe UI",9),
                 bg=C["card"], fg=C["sub"]).grid(row=14, column=0, sticky="w", pady=(8,2))
        self.v_status = tk.StringVar(value="Pendente")
        ttk.Combobox(f, textvariable=self.v_status,
                     values=["Pendente","Autorizado","Realizado","Cancelado"],
                     state="readonly", font=("Segoe UI",10)).grid(
            row=15, column=0, sticky="ew", ipady=4)

        tk.Label(f, text="Status", font=("Segoe UI",9),
                 bg=C["card"], fg=C["sub"]).grid(row=14, column=0, sticky="w", pady=(8,2))
        self.v_status = tk.StringVar(value="Pendente")
        ttk.Combobox(f, textvariable=self.v_status,
                     values=["Pendente","Autorizado","Realizado","Cancelado"],
                     state="readonly", font=("Segoe UI",10)).grid(
            row=15, column=0, sticky="ew", ipady=4)

        tk.Label(f, text="Observacoes", font=("Segoe UI",9),
                 bg=C["card"], fg=C["sub"]).grid(row=16, column=0, sticky="w", pady=(8,2))
        self.obs = tk.Text(f, height=3, font=("Segoe UI",10),
                           bg=C["painel"], fg=C["texto"],
                           insertbackground=C["roxo"],
                           relief="flat", bd=0)
        self.obs.grid(row=17, column=0, sticky="ew", pady=(0,8))

        tk.Button(ff, text="Lancar Guia", command=self._salvar,
                  font=("Segoe UI",11,"bold"),
                  bg=C["roxo"], fg="white",
                  relief="flat", cursor="hand2",
                  padx=20, pady=10).pack(pady=12)

        # Tabela
        tf = tk.Frame(main, bg=C["card"],
                      highlightbackground=C["borda"], highlightthickness=1)
        tf.grid(row=0, column=1, sticky="nsew")
        tk.Label(tf, text="Guias Lancadas",
                 font=("Segoe UI",11,"bold"),
                 bg=C["roxo"], fg="white", pady=8).pack(fill="x")

        bf2 = tk.Frame(tf, bg=C["card"], padx=10)
        bf2.pack(fill="x", pady=8)
        self.v_filtro = tk.StringVar()
        tk.Entry(bf2, textvariable=self.v_filtro,
                 font=("Segoe UI",10), bg=C["painel"], fg=C["texto"],
                 insertbackground=C["roxo"], relief="flat", bd=0, width=28).pack(
            side="left", ipady=6)
        tk.Button(bf2, text="Filtrar", command=self._carregar,
                  font=("Segoe UI",9), bg=C["borda"], fg=C["texto"],
                  relief="flat", cursor="hand2", padx=10).pack(side="left", padx=6)

        style = ttk.Style()
        style.theme_use("clam")
        style.configure("G.Treeview",
                         background=C["card"], foreground=C["texto"],
                         fieldbackground=C["card"], rowheight=28,
                         font=("Segoe UI",9))
        style.configure("G.Treeview.Heading",
                         background=C["painel"], foreground=C["sub"],
                         font=("Segoe UI",9,"bold"), relief="flat")
        style.map("G.Treeview", background=[("selected", C["roxo"])])

        cols = ("numero_guia","paciente_nome","tipo_exame","status","data_solicitacao")
        self.tree = ttk.Treeview(tf, columns=cols, show="headings",
                                  height=16, style="G.Treeview")
        for col, head, w in [
            ("numero_guia","Numero",120),
            ("paciente_nome","Paciente",160),
            ("tipo_exame","Tipo de Exame",160),
            ("status","Status",90),
            ("data_solicitacao","Data",90),
        ]:
            self.tree.heading(col, text=head)
            self.tree.column(col, width=w, anchor="center")

        sb = ttk.Scrollbar(tf, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=sb.set)
        self.tree.pack(side="left", fill="both", expand=True, padx=(8,0), pady=(0,8))
        sb.pack(side="right", fill="y", pady=8)
        self._carregar()

    def _buscar_pac(self):
        res = buscar_pacientes(self.v_pb.get().strip())
        if not res:
            messagebox.showwarning("Aviso","Paciente nao encontrado.")
            return
        if len(res) == 1:
            self._pac_id = res[0]["id"]
            self.v_pac_nome.set("Selecionado: " + res[0]["nome"])
            return
        win = tk.Toplevel(self)
        win.title("Selecionar Paciente")
        win.configure(bg=C["fundo"])
        win.geometry("400x300")
        win.grab_set()
        tk.Label(win, text="Selecione o paciente:",
                 font=("Segoe UI",11,"bold"),
                 bg=C["fundo"], fg=C["texto"]).pack(pady=12)
        lb = tk.Listbox(win, font=("Segoe UI",10),
                        bg=C["card"], fg=C["texto"],
                        selectbackground=C["roxo"],
                        relief="flat", bd=0)
        lb.pack(fill="both", expand=True, padx=12)
        for p in res:
            lb.insert("end", f"  {p['nome']}  —  {p.get('cpf','')}")
        def ok():
            s = lb.curselection()
            if s:
                self._pac_id = res[s[0]]["id"]
                self.v_pac_nome.set("Selecionado: " + res[s[0]]["nome"])
                win.destroy()
        tk.Button(win, text="Confirmar", command=ok,
                  font=("Segoe UI",10,"bold"),
                  bg=C["roxo"], fg="white",
                  relief="flat", cursor="hand2",
                  padx=16, pady=8).pack(pady=12)

    def _salvar(self):
        if not self.v_tipo.get():
            messagebox.showerror("Obrigatorio","Selecione o tipo de exame.")
            return
        salvar_guia({
            "numero_guia":  self.v_num.get(),
            "paciente_id":  self._pac_id,
            "tipo_exame":   self.v_tipo.get(),
            "cid":          self.v_cid.get().strip(),
            "solicitante":  self.v_medico.get().strip(),
            "unidade_exec": self.v_unidade.get().strip(),
            "status":       self.v_status.get(),
            "observacoes":  self.obs.get("1.0","end").strip(),
        })
        messagebox.showinfo("Lancada!", f"Guia {self.v_num.get()} lancada!")
        self.v_num.set(num_guia())
        self._pac_id = None
        self.v_pac_nome.set("")
        self.v_pb.set("")
        self.v_tipo.set("")
        self.v_cid.set("")
        self.v_medico.set("")
        self.v_unidade.set("")
        self.obs.delete("1.0","end")
        self._carregar()

    def _carregar(self):
        for r in self.tree.get_children(): self.tree.delete(r)
        cores_tag = {
            "Pendente":"#2A2A1A","Autorizado":"#1A2A1A",
            "Realizado":"#1A2030","Cancelado":"#2A1A1A",
        }
        for g in buscar_guias(self.v_filtro.get().strip()):
            self.tree.insert("","end", values=(
                g["numero_guia"], g.get("paciente_nome","—"),
                g["tipo_exame"], g["status"],
                g["data_solicitacao"]), tags=(g["status"],))
        for st, cor in cores_tag.items():
            self.tree.tag_configure(st, background=cor)


class TelaConsultas(tk.Frame):
    def __init__(self, parent):
        super().__init__(parent, bg=C["fundo"])
        self._pac_id = None
        self._build()

    def _build(self):
        tk.Frame(self, bg=C["verm"], height=5).pack(fill="x")
        tk.Label(self, text="Requerimento de Consultas",
                 font=("Segoe UI",16,"bold"),
                 bg=C["fundo"], fg=C["texto"]).pack(anchor="w", padx=24, pady=(14,4))

        main = tk.Frame(self, bg=C["fundo"], padx=24)
        main.pack(fill="both", expand=True)
        main.columnconfigure(0, weight=1)
        main.columnconfigure(1, weight=2)

        ff = tk.Frame(main, bg=C["card"],
                      highlightbackground=C["borda"], highlightthickness=1)
        ff.grid(row=0, column=0, sticky="nsew", padx=(0,10))
        tk.Label(ff, text="Novo Requerimento",
                 font=("Segoe UI",11,"bold"),
                 bg=C["verm"], fg="white", pady=8).pack(fill="x")

        f = tk.Frame(ff, bg=C["card"], padx=12)
        f.pack(fill="both", expand=True, pady=6)
        f.columnconfigure(0, weight=1)

        def lbl(txt, row):
            tk.Label(f, text=txt, font=("Segoe UI",9),
                     bg=C["card"], fg=C["sub"]).grid(
                row=row*2, column=0, sticky="w", pady=(8,2))
            var = tk.StringVar()
            tk.Entry(f, textvariable=var,
                     font=("Segoe UI",10),
                     bg=C["painel"], fg=C["texto"],
                     insertbackground=C["verm"],
                     relief="flat", bd=0).grid(
                row=row*2+1, column=0, sticky="ew", pady=(0,2), ipady=6)
            return var

        # Numero req
        tk.Label(f, text="Numero do Requerimento", font=("Segoe UI",9),
                 bg=C["card"], fg=C["sub"]).grid(row=0, column=0, sticky="w", pady=(8,2))
        self.v_num = tk.StringVar(value=num_req())
        nf = tk.Frame(f, bg=C["card"])
        nf.grid(row=1, column=0, sticky="ew")
        nf.columnconfigure(0, weight=1)
        tk.Entry(nf, textvariable=self.v_num,
                 font=("Segoe UI",10), bg=C["painel"], fg=C["sub"],
                 relief="flat", bd=0, state="readonly").grid(row=0, column=0, sticky="ew", ipady=6)
        tk.Button(nf, text="Gerar novo",
                  command=lambda: self.v_num.set(num_req()),
                  font=("Segoe UI",8), bg=C["borda"], fg=C["texto"],
                  relief="flat", cursor="hand2", padx=8).grid(row=0, column=1, padx=(6,0))

        # Paciente
        tk.Label(f, text="Paciente", font=("Segoe UI",9),
                 bg=C["card"], fg=C["sub"]).grid(row=2, column=0, sticky="w", pady=(8,2))
        pf = tk.Frame(f, bg=C["card"])
        pf.grid(row=3, column=0, sticky="ew")
        pf.columnconfigure(0, weight=1)
        self.v_pb = tk.StringVar()
        tk.Entry(pf, textvariable=self.v_pb,
                 font=("Segoe UI",10), bg=C["painel"], fg=C["texto"],
                 insertbackground=C["verm"], relief="flat", bd=0).grid(
            row=0, column=0, sticky="ew", ipady=6)
        tk.Button(pf, text="Buscar", command=self._buscar_pac,
                  font=("Segoe UI",8), bg=C["azul"], fg=C["fundo"],
                  relief="flat", cursor="hand2", padx=8).grid(row=0, column=1, padx=(6,0))
        self.v_pac_nome = tk.StringVar()
        tk.Label(f, textvariable=self.v_pac_nome,
                 font=("Segoe UI",9,"italic"),
                 bg=C["card"], fg=C["verde"]).grid(row=4, column=0, sticky="w")

        # Especialidade
        tk.Label(f, text="Especialidade *", font=("Segoe UI",9),
                 bg=C["card"], fg=C["sub"]).grid(row=6, column=0, sticky="w", pady=(8,2))
        self.v_espec = tk.StringVar()
        ttk.Combobox(f, textvariable=self.v_espec,
                     values=ESPECIALIDADES, state="readonly",
                     font=("Segoe UI",10)).grid(row=7, column=0, sticky="ew", ipady=4)

        self.v_medico  = lbl("Medico Solicitante", 4)
        self.v_cid     = lbl("CID-10", 5)
        self.v_data_ag = lbl("Data Agendada (DD/MM/AAAA) — opcional", 6)

        # Prioridade
        tk.Label(f, text="Prioridade", font=("Segoe UI",9),
                 bg=C["card"], fg=C["sub"]).grid(row=14, column=0, sticky="w", pady=(8,2))
        self.v_prior = tk.StringVar(value="Normal")
        pf2 = tk.Frame(f, bg=C["card"])
        pf2.grid(row=15, column=0, sticky="w")
        for txt, cor in [("Normal",C["verde"]),("Prioritario",C["amarelo"]),("Urgente",C["verm"])]:
            tk.Radiobutton(pf2, text=txt, variable=self.v_prior, value=txt,
                           bg=C["card"], fg=cor,
                           selectcolor=C["painel"],
                           activebackground=C["card"],
                           font=("Segoe UI",10,"bold")).pack(side="left", padx=6)

        tk.Label(f, text="Status", font=("Segoe UI",9),
                 bg=C["card"], fg=C["sub"]).grid(row=16, column=0, sticky="w", pady=(8,2))
        self.v_status = tk.StringVar(value="Aguardando")
        ttk.Combobox(f, textvariable=self.v_status,
                     values=["Aguardando","Agendado","Realizado","Cancelado"],
                     state="readonly", font=("Segoe UI",10)).grid(
            row=17, column=0, sticky="ew", ipady=4)

        tk.Label(f, text="Observacoes", font=("Segoe UI",9),
                 bg=C["card"], fg=C["sub"]).grid(row=18, column=0, sticky="w", pady=(8,2))
        self.obs = tk.Text(f, height=3, font=("Segoe UI",10),
                           bg=C["painel"], fg=C["texto"],
                           insertbackground=C["verm"],
                           relief="flat", bd=0)
        self.obs.grid(row=19, column=0, sticky="ew", pady=(0,8))

        tk.Button(ff, text="Registrar Requerimento", command=self._salvar,
                  font=("Segoe UI",11,"bold"),
                  bg=C["verm"], fg="white",
                  relief="flat", cursor="hand2",
                  padx=20, pady=10).pack(pady=12)

        # Tabela
        tf = tk.Frame(main, bg=C["card"],
                      highlightbackground=C["borda"], highlightthickness=1)
        tf.grid(row=0, column=1, sticky="nsew")
        tk.Label(tf, text="Requerimentos Registrados",
                 font=("Segoe UI",11,"bold"),
                 bg=C["verm"], fg="white", pady=8).pack(fill="x")

        bf2 = tk.Frame(tf, bg=C["card"], padx=10)
        bf2.pack(fill="x", pady=8)
        self.v_filtro = tk.StringVar()
        tk.Entry(bf2, textvariable=self.v_filtro,
                 font=("Segoe UI",10), bg=C["painel"], fg=C["texto"],
                 insertbackground=C["verm"], relief="flat", bd=0, width=28).pack(
            side="left", ipady=6)
        tk.Button(bf2, text="Filtrar", command=self._carregar,
                  font=("Segoe UI",9), bg=C["borda"], fg=C["texto"],
                  relief="flat", cursor="hand2", padx=10).pack(side="left", padx=6)

        style = ttk.Style()
        style.configure("C.Treeview",
                         background=C["card"], foreground=C["texto"],
                         fieldbackground=C["card"], rowheight=28,
                         font=("Segoe UI",9))
        style.configure("C.Treeview.Heading",
                         background=C["painel"], foreground=C["sub"],
                         font=("Segoe UI",9,"bold"), relief="flat")
        style.map("C.Treeview", background=[("selected", C["verm"])])

        cols = ("numero_req","paciente_nome","especialidade","prioridade","status","data_solicitacao")
        self.tree = ttk.Treeview(tf, columns=cols, show="headings",
                                  height=16, style="C.Treeview")
        for col, head, w in [
            ("numero_req","Numero",110),
            ("paciente_nome","Paciente",150),
            ("especialidade","Especialidade",130),
            ("prioridade","Prioridade",90),
            ("status","Status",90),
            ("data_solicitacao","Data",85),
        ]:
            self.tree.heading(col, text=head)
            self.tree.column(col, width=w, anchor="center")

        sb = ttk.Scrollbar(tf, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=sb.set)
        self.tree.pack(side="left", fill="both", expand=True, padx=(8,0), pady=(0,8))
        sb.pack(side="right", fill="y", pady=8)
        self._carregar()

    def _buscar_pac(self):
        res = buscar_pacientes(self.v_pb.get().strip())
        if not res:
            messagebox.showwarning("Aviso","Paciente nao encontrado.")
            return
        if len(res) == 1:
            self._pac_id = res[0]["id"]
            self.v_pac_nome.set("Selecionado: " + res[0]["nome"])
            return
        win = tk.Toplevel(self)
        win.title("Selecionar Paciente")
        win.configure(bg=C["fundo"])
        win.geometry("400x300")
        win.grab_set()
        tk.Label(win, text="Selecione o paciente:",
                 font=("Segoe UI",11,"bold"),
                 bg=C["fundo"], fg=C["texto"]).pack(pady=12)
        lb = tk.Listbox(win, font=("Segoe UI",10),
                        bg=C["card"], fg=C["texto"],
                        selectbackground=C["verm"],
                        relief="flat", bd=0)
        lb.pack(fill="both", expand=True, padx=12)
        for p in res:
            lb.insert("end", f"  {p['nome']}  —  {p.get('cpf','')}")
        def ok():
            s = lb.curselection()
            if s:
                self._pac_id = res[s[0]]["id"]
                self.v_pac_nome.set("Selecionado: " + res[s[0]]["nome"])
                win.destroy()
        tk.Button(win, text="Confirmar", command=ok,
                  font=("Segoe UI",10,"bold"),
                  bg=C["verm"], fg="white",
                  relief="flat", cursor="hand2",
                  padx=16, pady=8).pack(pady=12)

    def _salvar(self):
        if not self.v_espec.get():
            messagebox.showerror("Obrigatorio","Selecione a especialidade.")
            return
        salvar_consulta({
            "numero_req":         self.v_num.get(),
            "paciente_id":        self._pac_id,
            "especialidade":      self.v_espec.get(),
            "medico_solicitante": self.v_medico.get().strip(),
            "cid":                self.v_cid.get().strip(),
            "prioridade":         self.v_prior.get(),
            "data_agendada":      self.v_data_ag.get().strip(),
            "status":             self.v_status.get(),
            "observacoes":        self.obs.get("1.0","end").strip(),
        })
        messagebox.showinfo("Registrado!", f"Requerimento {self.v_num.get()} registrado!")
        self.v_num.set(num_req())
        self._pac_id = None
        self.v_pac_nome.set("")
        self.v_pb.set("")
        self.v_espec.set("")
        self.v_medico.set("")
        self.v_cid.set("")
        self.v_data_ag.set("")
        self.obs.delete("1.0","end")
        self._carregar()

    def _carregar(self):
        for r in self.tree.get_children(): self.tree.delete(r)
        cores_tag = {
            "Normal":C["card"],"Prioritario":"#2A2A1A","Urgente":"#2A1A1A"
        }
        for ct in buscar_consultas(self.v_filtro.get().strip()):
            self.tree.insert("","end", values=(
                ct["numero_req"], ct.get("paciente_nome","—"),
                ct["especialidade"], ct["prioridade"],
                ct["status"], ct["data_solicitacao"]), tags=(ct["prioridade"],))
        for pr, cor in cores_tag.items():
            self.tree.tag_configure(pr, background=cor)


class TelaRelatorios(tk.Frame):
    def __init__(self, parent):
        super().__init__(parent, bg=C["fundo"])
        self._build()

    def _build(self):
        tk.Frame(self, bg=C["amarelo"], height=5).pack(fill="x")
        tk.Label(self, text="Relatorios e Exportacao",
                 font=("Segoe UI",16,"bold"),
                 bg=C["fundo"], fg=C["texto"]).pack(anchor="w", padx=24, pady=(14,4))

        cards = tk.Frame(self, bg=C["fundo"], padx=24)
        cards.pack(fill="x", pady=10)

        for col, (titulo, desc, cor, cmd) in enumerate([
            ("Pacientes",  "Exportar cadastros em CSV",       C["azul"],    lambda: self._csv("pacientes")),
            ("Guias",      "Exportar guias de exame em CSV",  C["roxo"],    lambda: self._csv("guias")),
            ("Consultas",  "Exportar requerimentos em CSV",   C["verm"],    lambda: self._csv("consultas")),
            ("Backup",     "Backup completo em JSON",         C["amarelo"], self._json),
        ]):
            card = tk.Frame(cards, bg=C["card"],
                            highlightbackground=C["borda"], highlightthickness=1)
            card.grid(row=0, column=col, padx=8, pady=4, sticky="nsew")
            cards.columnconfigure(col, weight=1)
            tk.Frame(card, bg=cor, height=4).pack(fill="x")
            tk.Label(card, text=titulo,
                     font=("Segoe UI",13,"bold"),
                     bg=C["card"], fg=cor).pack(pady=(14,4))
            tk.Label(card, text=desc,
                     font=("Segoe UI",8),
                     bg=C["card"], fg=C["sub"],
                     wraplength=160, justify="center").pack(pady=(0,10))
            tk.Button(card, text="Exportar", command=cmd,
                      font=("Segoe UI",10,"bold"),
                      bg=cor, fg=C["fundo"],
                      relief="flat", cursor="hand2",
                      padx=16, pady=8).pack(pady=(0,16))

        # Resumo do dia
        stats = stats_do_dia()
        hoje  = datetime.now().strftime("%d/%m/%Y")
        rf = tk.Frame(self, bg=C["card"],
                      highlightbackground=C["borda"], highlightthickness=1)
        rf.pack(fill="x", padx=24, pady=10)
        tk.Label(rf, text="Resumo de Hoje",
                 font=("Segoe UI",12,"bold"),
                 bg=C["amarelo"], fg=C["fundo"], pady=8).pack(fill="x")
        linha = tk.Frame(rf, bg=C["card"], pady=16)
        linha.pack(fill="x")
        for val, label, cor in [
            (stats["pacientes"], "Cadastros hoje\n"+hoje,  C["azul"]),
            (stats["guias"],     "Guias hoje\n"+hoje,      C["roxo"]),
            (stats["consultas"], "Consultas hoje\n"+hoje,  C["verm"]),
        ]:
            b = tk.Frame(linha, bg=cor, padx=24, pady=12)
            b.pack(side="left", padx=16)
            tk.Label(b, text=str(val),
                     font=("Segoe UI",32,"bold"),
                     bg=cor, fg=C["fundo"]).pack()
            tk.Label(b, text=label,
                     font=("Segoe UI",9),
                     bg=cor, fg=C["fundo"], justify="center").pack()

        # Log
        lf = tk.Frame(self, bg=C["card"],
                      highlightbackground=C["borda"], highlightthickness=1)
        lf.pack(fill="both", expand=True, padx=24, pady=10)
        tk.Label(lf, text="Log de Exportacoes",
                 font=("Segoe UI",11,"bold"),
                 bg=C["painel"], fg=C["sub"], pady=8).pack(fill="x")
        self.log = tk.Text(lf, height=6,
                           font=("Courier New",9),
                           bg="#0A1628", fg=C["verde"],
                           insertbackground=C["verde"],
                           relief="flat", bd=0, state="disabled")
        self.log.pack(fill="both", expand=True, padx=10, pady=10)
        self._log("Sistema pronto.")

    def _log(self, msg):
        hora = datetime.now().strftime("%H:%M:%S")
        self.log.configure(state="normal")
        self.log.insert("end", f"[{hora}]  {msg}\n")
        self.log.see("end")
        self.log.configure(state="disabled")

    def _csv(self, tipo):
        dados = todos_registros().get(tipo, [])
        if not dados:
            messagebox.showinfo("Vazio", f"Sem dados de '{tipo}'.")
            return
        nome = f"{tipo}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
        path = filedialog.asksaveasfilename(
            defaultextension=".csv",
            filetypes=[("CSV","*.csv")],
            initialfile=nome)
        if not path: return
        with open(path,"w",newline="",encoding="utf-8-sig") as f:
            w = csv.DictWriter(f, fieldnames=dados[0].keys())
            w.writeheader()
            w.writerows(dados)
        self._log(f"OK  {len(dados)} registros de '{tipo}' exportados.")
        messagebox.showinfo("Exportado!", f"{len(dados)} registros salvos!")

    def _json(self):
        dados = todos_registros()
        nome  = f"backup_ubs_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        path  = filedialog.asksaveasfilename(
            defaultextension=".json",
            filetypes=[("JSON","*.json")],
            initialfile=nome)
        if not path: return
        with open(path,"w",encoding="utf-8") as f:
            json.dump(dados, f, ensure_ascii=False, indent=2)
        total = sum(len(v) for v in dados.values())
        self._log(f"BACKUP  {total} registros exportados.")
        messagebox.showinfo("Backup salvo!", "Backup completo exportado!")


# ══════════════════════════════════════════════════════════════════════════
#  APLICACAO PRINCIPAL
# ══════════════════════════════════════════════════════════════════════════

class App(tk.Tk):
    def __init__(self):
        super().__init__()
        inicializar()
        self.title("UBS Automatizador")
        self.configure(bg=C["fundo"])
        self.geometry("1100x680")
        self.minsize(900,580)
        self.update_idletasks()
        x = (self.winfo_screenwidth()  - 1100) // 2
        y = (self.winfo_screenheight() - 680)  // 2
        self.geometry(f"1100x680+{x}+{y}")
        self._build()

    def _build(self):
        self.sidebar = tk.Frame(self, bg=C["painel"], width=210)
        self.sidebar.pack(side="left", fill="y")
        self.sidebar.pack_propagate(False)
        self.content = tk.Frame(self, bg=C["fundo"])
        self.content.pack(side="right", fill="both", expand=True)
        self._sidebar()
        self._home()

    def _sidebar(self):
        logo = tk.Frame(self.sidebar, bg=C["verde"], pady=20)
        logo.pack(fill="x")
        tk.Label(logo, text="UBS",
                 font=("Segoe UI",22,"bold"),
                 bg=C["verde"], fg=C["fundo"]).pack()
        tk.Label(logo, text="AUTOMATIZADOR",
                 font=("Segoe UI",8),
                 bg=C["verde"], fg=C["fundo"]).pack()

        self.v_hora = tk.StringVar()
        tk.Label(self.sidebar, textvariable=self.v_hora,
                 font=("Segoe UI",9),
                 bg=C["painel"], fg=C["sub"]).pack(pady=(12,4))
        self._tick()

        ttk.Separator(self.sidebar).pack(fill="x", pady=8)

        for label, tela, cor in [
            ("Inicio",          None,           C["verde"]),
            ("Cadastro",        TelaCadastro,   C["azul"]),
            ("Guias de Exames", TelaGuias,      C["roxo"]),
            ("Req. Consultas",  TelaConsultas,  C["verm"]),
            ("Relatorios",      TelaRelatorios, C["amarelo"]),
        ]:
            t = tela
            tk.Button(self.sidebar, text=label,
                      font=("Segoe UI",11),
                      anchor="w", padx=20,
                      bg=C["painel"], fg=C["texto"],
                      activebackground=C["card"],
                      activeforeground=cor,
                      relief="flat", cursor="hand2", height=2,
                      command=lambda t=t: self._ir(t)).pack(fill="x")

        tk.Label(self.sidebar, text="v1.0.0  |  Python 3.14.3",
                 font=("Segoe UI",8),
                 bg=C["painel"], fg=C["borda"]).pack(side="bottom", pady=10)

    def _tick(self):
        self.v_hora.set(datetime.now().strftime("%d/%m/%Y   %H:%M:%S"))
        self.after(1000, self._tick)

    def _clear(self):
        for w in self.content.winfo_children():
            w.destroy()

    def _ir(self, tela):
        self._clear()
        if tela is None:
            self._home()
        else:
            tela(self.content).pack(fill="both", expand=True)

    def _home(self):
        self._clear()
        hdr = tk.Frame(self.content, bg=C["fundo"], padx=28, pady=20)
        hdr.pack(fill="x")
        tk.Label(hdr, text="Bem-vinda!",
                 font=("Segoe UI",22,"bold"),
                 bg=C["fundo"], fg=C["texto"]).pack(anchor="w")
        tk.Label(hdr, text=datetime.now().strftime("%d/%m/%Y"),
                 font=("Segoe UI",10),
                 bg=C["fundo"], fg=C["sub"]).pack(anchor="w")

        cards = tk.Frame(self.content, bg=C["fundo"], padx=28)
        cards.pack(fill="x", pady=(0,16))

        for col, (titulo, tela, cor, desc) in enumerate([
            ("Cadastro",        TelaCadastro,   C["azul"],   "Cadastrar ou atualizar dados do paciente"),
            ("Guias de Exames", TelaGuias,      C["roxo"],   "Lancar guia de exame laboratorial"),
            ("Req. Consultas",  TelaConsultas,  C["verm"],   "Registrar requerimento de consulta"),
            ("Relatorios",      TelaRelatorios, C["amarelo"],"Exportar dados e ver resumo do dia"),
        ]):
            card = tk.Frame(cards, bg=C["card"],
                            highlightbackground=C["borda"], highlightthickness=1)
            card.grid(row=0, column=col, padx=8, pady=4, sticky="nsew")
            cards.columnconfigure(col, weight=1)
            tk.Frame(card, bg=cor, height=4).pack(fill="x")
            tk.Label(card, text=titulo,
                     font=("Segoe UI",12,"bold"),
                     bg=C["card"], fg=cor).pack(pady=(14,4))
            tk.Label(card, text=desc,
                     font=("Segoe UI",9),
                     bg=C["card"], fg=C["sub"],
                     wraplength=160, justify="center").pack(pady=(0,10))
            t = tela
            tk.Button(card, text="Acessar",
                      command=lambda t=t: self._ir(t),
                      font=("Segoe UI",10,"bold"),
                      bg=cor, fg=C["fundo"],
                      relief="flat", cursor="hand2",
                      padx=16, pady=8).pack(pady=(0,16))

        stats = stats_do_dia()
        sf = tk.Frame(self.content, bg=C["card"],
                      highlightbackground=C["borda"], highlightthickness=1)
        sf.pack(fill="x", padx=28, pady=8)
        tk.Label(sf, text="Resumo de Hoje",
                 font=("Segoe UI",11,"bold"),
                 bg=C["verde"], fg=C["fundo"], pady=8).pack(fill="x")
        lf = tk.Frame(sf, bg=C["card"], pady=16)
        lf.pack(fill="x")
        for val, label, cor in [
            (stats["pacientes"], "Cadastros",  C["azul"]),
            (stats["guias"],     "Guias",      C["roxo"]),
            (stats["consultas"], "Consultas",  C["verm"]),
        ]:
            b = tk.Frame(lf, bg=cor, padx=20, pady=10)
            b.pack(side="left", padx=16)
            tk.Label(b, text=str(val),
                     font=("Segoe UI",24,"bold"),
                     bg=cor, fg=C["fundo"]).pack()
            tk.Label(b, text=label,
                     font=("Segoe UI",9),
                     bg=cor, fg=C["fundo"]).pack()


if __name__ == "__main__":
    App().mainloop()