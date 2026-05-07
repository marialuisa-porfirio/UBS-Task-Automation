# UBS Automatizador de Tarefas Administrativas

> Sistema desktop para automatizar tarefas administrativas
> de recepção em Unidade Básica de Saúde (UBS) do SUS.



![Python](https://img.shields.io/badge/Python-3.14.3-3776AB?style=for-the-badge&logo=python&logoColor=white)




![Tkinter](https://img.shields.io/badge/Interface-Tkinter-00C9A7?style=for-the-badge)




![SQLite](https://img.shields.io/badge/Banco%20de%20Dados-SQLite-003B57?style=for-the-badge)




![Status](https://img.shields.io/badge/Status-Concluído-00C9A7?style=for-the-badge)



---

## Sobre o projeto

O **UBS Automatizador** nasceu de uma necessidade real do dia a dia
da recepção de uma Unidade Básica de Saúde: reduzir o tempo gasto
em tarefas repetitivas como lançamento de guias de exame,
requerimentos de consulta e atualização de dados cadastrais.

O sistema possui interface gráfica com tema escuro, banco de dados
local e exportação de relatórios — tudo sem precisar de internet
ou servidor externo.

---

## Funcionalidades

| Modulo | Descricao |
|---|---|
| Cadastro de Pacientes | Cadastrar e atualizar nome, CPF, CNS, endereco, telefone e outros dados |
| Guias de Exames | Lancar guias com numero automatico, tipo de exame, CID-10 e status |
| Req. de Consultas | Registrar requerimentos com especialidade, prioridade e data de agendamento |
| Relatorios | Exportar dados em CSV e realizar backup completo em JSON |
| Resumo do Dia | Painel com total de cadastros, guias e consultas realizadas no dia |

---

## Como executar

**Pre-requisito:** Python 3.8 ou superior instalado. Utilizei Python 3.14.3.

```bash
# Clone o repositorio
git clone https://github.com/marialuisa-porfirio/ubs-automatizador.git

# Entre na pasta
cd ubs-automatizador-de-tarefas-administrativas

# Execute
python app_saude.py -> Ou a janela do sistema abrirá automaticamente

Estrutura do Projeto:
ubs_automatizador/
├── app.py                    # Arquivo principal
├── README.md                 # Documentacao
├── dados/
│   └── ubs.db                # Banco de dados (criado automaticamente)
└── modulos/
    ├── __init__.py
    ├── banco_dados.py         # Conexao e operacoes com SQLite
    ├── cadastro.py            # Modulo de cadastro de pacientes
    ├── guias_exames.py        # Modulo de guias de exame
    ├── consultas.py           # Modulo de requerimentos de consulta
    └── relatorios.py          # Modulo de exportacao e relatorios

Como o codigo funciona:
- Banco de dados
Todos os dados sao salvos localmente em um arquivo ubs.db
usando SQLite, com tres tabelas principais: pacientes,
guias_exames e consultas. O banco e criado automaticamente
na primeira execucao, sem nenhuma configuracao necessaria.
- Interface grafica
A interface foi construida com Tkinter e organizada em modulos
independentes. Cada tela e um Frame separado carregado
dinamicamente ao clicar no menu lateral, sem reabrir a janela.
- Modulos
Cada funcionalidade do sistema e um arquivo Python separado
dentro da pasta modulos/, o que facilita a manutencao e
a adicao de novas funcionalidades no futuro.
- Exportação
Os dados podem ser exportados em CSV (abre no Excel) ou em
JSON (backup completo). O usuario escolhe onde salvar o arquivo
por meio de uma janela de dialogo nativa do sistema operacional.
Tecnologias:
- Python 3.14.3
- Tkinter — interface grafica (nativo do Python)
- SQLite3 — banco de dados local (nativo do Python)
- CSV / JSON — exportacao de relatorios (nativo do Python)
- Zero dependencias externas. Funciona em Windows, Linux e macOS.
- Conceitos aplicados
- Programacao Orientada a Objetos
- Interface grafica com Tkinter
- Banco de dados relacional com SQLite
- Modularizacao de codigo em pacotes Python
- Operacoes CRUD (criar, ler, atualizar, excluir)
- Exportacao de dados em multiplos formatos
 
 __ _Desenvolvido por Maria Luisa Pinto Porfirio_ __