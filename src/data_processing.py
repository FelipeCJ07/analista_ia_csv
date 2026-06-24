"""
data_processing.py — Carga robusta do CSV e diagnóstico de qualidade.

Recebe um arquivo enviado pelo usuário (que pode estar "sujo") e devolve um
DataFrame + um relatório dos problemas encontrados. Diferente do Projeto 1
(onde o dataset era conhecido), aqui o sistema precisa lidar com QUALQUER CSV.
"""

from __future__ import annotations

import io

import pandas as pd


def carregar_csv(arquivo) -> pd.DataFrame:
    """Lê um CSV de forma resiliente.

    CSVs reais variam: separador ',' ou ';', codificação UTF-8 ou Latin-1.
    Tentamos as combinações mais comuns em vez de assumir um formato.
    `arquivo` pode ser um caminho (str) ou um buffer (upload do Streamlit).
    """
    # Lê os bytes uma vez para poder tentar várias decodificações
    if hasattr(arquivo, "read"):
        conteudo = arquivo.read()
        if isinstance(conteudo, str):
            conteudo = conteudo.encode("utf-8")
    else:
        with open(arquivo, "rb") as f:
            conteudo = f.read()

    tentativas = [
        {"sep": ",", "encoding": "utf-8"},
        {"sep": ";", "encoding": "utf-8"},
        {"sep": ",", "encoding": "latin-1"},
        {"sep": ";", "encoding": "latin-1"},
    ]
    ultimo_erro = None
    for cfg in tentativas:
        try:
            df = pd.read_csv(io.BytesIO(conteudo), **cfg)
            # Heurística: se só leu 1 coluna, provavelmente o separador errado
            if df.shape[1] > 1:
                return df
        except Exception as e:  # noqa: BLE001 — queremos tentar a próxima config
            ultimo_erro = e
    # Última tentativa: deixa o pandas decidir e retorna o que vier
    if ultimo_erro:
        return pd.read_csv(io.BytesIO(conteudo), sep=None, engine="python")
    raise ValueError("Não foi possível ler o CSV com as configurações testadas.")


def relatorio_qualidade(df: pd.DataFrame) -> dict:
    """Detecta automaticamente problemas comuns de qualidade nos dados.

    Retorna um dicionário estruturado que alimenta tanto o dashboard quanto a IA.
    """
    n_linhas = len(df)
    problemas = []

    # 1. Valores ausentes por coluna
    nulos = df.isna().sum()
    cols_com_nulos = nulos[nulos > 0]
    for col, n in cols_com_nulos.items():
        pct = n / n_linhas * 100
        gravidade = "alta" if pct > 30 else "média" if pct > 5 else "baixa"
        problemas.append({
            "tipo": "valores_ausentes",
            "coluna": str(col),
            "detalhe": f"{n} ausentes ({pct:.1f}%)",
            "gravidade": gravidade,
        })

    # 2. Linhas duplicadas
    n_dup = int(df.duplicated().sum())
    if n_dup > 0:
        problemas.append({
            "tipo": "duplicatas",
            "coluna": "(linhas inteiras)",
            "detalhe": f"{n_dup} linhas duplicadas",
            "gravidade": "média" if n_dup / n_linhas > 0.05 else "baixa",
        })

    # 3. Colunas constantes (um único valor — geralmente inúteis para análise)
    for col in df.columns:
        if df[col].nunique(dropna=True) <= 1:
            problemas.append({
                "tipo": "coluna_constante",
                "coluna": str(col),
                "detalhe": "todos os valores são iguais",
                "gravidade": "baixa",
            })

    # 4. Possíveis colunas numéricas guardadas como texto
    for col in df.select_dtypes(include="object").columns:
        amostra = df[col].dropna().head(50)
        if len(amostra) > 0:
            convertidos = pd.to_numeric(amostra, errors="coerce")
            if convertidos.notna().mean() > 0.8:  # >80% parecem números
                problemas.append({
                    "tipo": "tipo_incorreto",
                    "coluna": str(col),
                    "detalhe": "parece numérica mas está como texto",
                    "gravidade": "média",
                })

    return {
        "n_linhas": n_linhas,
        "n_colunas": df.shape[1],
        "n_duplicatas": n_dup,
        "total_celulas_nulas": int(nulos.sum()),
        "problemas": problemas,
    }
