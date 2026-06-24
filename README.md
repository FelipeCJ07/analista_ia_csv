# 🤖 Assistente Inteligente de Análise de CSV

> Envie **qualquer CSV** e o sistema faz a análise sozinho: diagnostica a
> qualidade dos dados, gera gráficos automaticamente e usa um **LLM (Claude)**
> para interpretar os padrões e recomendar ações — tudo num dashboard Streamlit.

![Python](https://img.shields.io/badge/Python-3.12-blue)
![Streamlit](https://img.shields.io/badge/Streamlit-1.58-FF4B4B)
![Anthropic](https://img.shields.io/badge/Anthropic-Claude-191919)
![License](https://img.shields.io/badge/license-MIT-green)

---

## 🎯 Objetivo

Unir **Dados + IA + Automação** num produto que transforma um CSV cru em um
relatório analítico, sem o usuário escrever uma linha de código. É o projeto mais
avançado do portfólio: demonstra integração com LLM, engenharia de prompt,
segurança de dados e consciência de custos.

## 🏗️ Arquitetura

```
   Upload CSV          Processamento         EDA automática       Perfil seguro          LLM (Claude)         Relatório
       │                     │                     │                    │                      │                  │
  app.py (upload)  →  data_processing.py  →      eda.py        →     profile.py      →       llm.py      →    app.py (UI)
                     • lê CSV resiliente    • gráficos por      • SÓ estatísticas    • Claude interpreta   • qualidade
                     • detecta problemas      tipo de coluna      (nunca dados          o perfil           • padrões
                       (nulos, dup., tipos)  • correlações        brutos)             • modo demo p/        • recomendações
                                                                                        rodar sem chave
```

### 🔄 Modo híbrido (IA real **ou** demo sem custo)

- **Com chave de API** (`ANTHROPIC_API_KEY`): usa o **Claude** para gerar
  insights em linguagem natural.
- **Sem chave**: cai num **modo demo** que gera insights por **regras** — assim
  qualquer pessoa que clonar o repo roda o projeto na hora, sem gastar nada.

---

## 🔒 Segurança (a decisão que diferencia este projeto)

**O sistema NUNCA envia os dados brutos para a IA.** Ele envia apenas um
**perfil estatístico agregado** (nomes de colunas, tipos, % de nulos, médias,
min/max). Veja [`src/profile.py`](src/profile.py).

| Risco | Como o projeto trata |
|---|---|
| **Vazamento de PII** (CPF, e-mail, salário) | Só estatísticas saem da máquina — nenhum registro individual |
| **Chave de API exposta** | Lida de variável de ambiente / `.env` (que é **gitignored**); nunca no código |
| **Prompt injection** | A IA recebe um JSON estruturado de estatísticas, não texto livre do usuário |

> O app mostra exatamente o que será enviado, num painel de transparência
> ("🔒 O que é enviado para a IA?").

## 💰 Custos

Como enviamos só o perfil (centenas de tokens, não o dataset inteiro), **cada
análise custa frações de centavo**. O app exibe tokens e custo estimado a cada
chamada. Modelos e preços (por 1M tokens) em [`src/llm.py`](src/llm.py):

| Modelo | Input | Output | Quando usar |
|---|---|---|---|
| `claude-opus-4-8` | US$ 5,00 | US$ 25,00 | Máxima qualidade (padrão) |
| `claude-haiku-4-5` | US$ 1,00 | US$ 5,00 | Alto volume / custo mínimo |

Troque o modelo no seletor da barra lateral ou via `ANTHROPIC_MODEL`.

## 📈 Escalabilidade

- **Tamanho do prompt é constante** — não importa se o CSV tem 100 ou 10 milhões
  de linhas, o perfil enviado à IA tem o mesmo tamanho.
- **Cache** do Streamlit evita reprocessar dados a cada interação.
- Próximo passo natural: fila de processamento assíncrono e armazenamento dos
  relatórios.

---

## 🧠 Exemplo de saída da IA (modo demo)

Rodando com o dataset de exemplo (`data/exemplo.csv`):

```markdown
## 🩺 Qualidade dos dados
Total de 5 problema(s) detectado(s):
- **idade** — 2 ausentes (8.0%) (gravidade média)
- **satisfacao** — 3 ausentes (12.0%) (gravidade média)
- **(linhas inteiras)** — 1 linha duplicada (gravidade baixa)
- **empresa** — todos os valores são iguais (gravidade baixa)

## 🔍 Padrões encontrados
O dataset tem 25 linhas e 8 colunas (5 numéricas, 3 categóricas).
Correlação positiva forte entre `idade` e `anos_empresa` (r = 0.96).

## 💡 Recomendações
1. Tratar os valores ausentes (imputar ou remover, conforme o caso).
2. Remover as linhas duplicadas antes de qualquer análise.
3. Aprofundar a relação entre as variáveis mais correlacionadas.
```

> Com uma chave de API, o Claude produz uma análise ainda mais rica e contextual.

---

## 🗂️ Estrutura do projeto

```
analista_ia_csv/
├── app.py                  # Orquestração Streamlit (upload → IA → relatório)
├── src/
│   ├── data_processing.py  # Carga resiliente + diagnóstico de qualidade
│   ├── eda.py              # EDA automática (gráficos conforme os tipos)
│   ├── profile.py          # Perfil estatístico SEGURO p/ enviar à IA
│   └── llm.py              # Integração Claude (SDK) + modo demo (regras)
├── data/
│   └── exemplo.csv         # Dataset de exemplo (com problemas propositais)
├── .env.example            # Modelo de configuração da chave de API
├── requirements.txt
├── .gitignore              # Ignora .env (segredos) e .venv
└── README.md
```

---

## 🚀 Como rodar

```bash
# 1. Clone e entre na pasta
git clone https://github.com/FelipeCJ07/analista_ia_csv.git
cd analista_ia_csv

# 2. Ambiente virtual + dependências
python -m venv .venv
source .venv/Scripts/activate      # Windows (Git Bash)
pip install -r requirements.txt

# 3. (Opcional) Configure a chave da IA para o modo completo
cp .env.example .env
# edite o .env e cole sua chave da Anthropic

# 4. Rode
streamlit run app.py
```

Sem chave, o app roda em **modo demo** (sem custo). Com chave, usa o **Claude**.

---

## 🛠️ Stack

`Python` · `Streamlit` · `Plotly` · `pandas` · `Anthropic (Claude)` · `python-dotenv`

## 👤 Autor

**Felipe Caires Jaques** — Aspirante a Engenheiro/Cientista de Dados.
📄 Licença: MIT
