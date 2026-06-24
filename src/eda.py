"""
eda.py — Análise Exploratória AUTOMÁTICA.

Diferente do Projeto 1 (onde escolhemos cada gráfico à mão), aqui o sistema
não conhece o dataset de antemão. Então a lógica precisa DECIDIR sozinha quais
gráficos fazem sentido, a partir dos tipos das colunas:

  - numéricas  -> histograma (distribuição)
  - categóricas (poucos valores) -> gráfico de barras (frequência)
  - 2+ numéricas -> heatmap de correlação

Isso é o coração de um "EDA automático".
"""

from __future__ import annotations

import pandas as pd
import plotly.express as px


def colunas_por_tipo(df: pd.DataFrame) -> dict:
    """Separa as colunas em numéricas e categóricas (com poucos valores únicos)."""
    numericas = df.select_dtypes(include="number").columns.tolist()
    categoricas = [
        c for c in df.select_dtypes(include="object").columns
        if df[c].nunique(dropna=True) <= 20  # muitas categorias viram gráfico ilegível
    ]
    return {"numericas": numericas, "categoricas": categoricas}


def graficos_automaticos(df: pd.DataFrame, max_graficos: int = 6) -> list:
    """Gera uma lista de figuras Plotly automaticamente, conforme os tipos.

    Retorna lista de tuplas (titulo, figura) para o app exibir.
    """
    tipos = colunas_por_tipo(df)
    figuras = []

    # 1. Histogramas das primeiras colunas numéricas
    for col in tipos["numericas"][:3]:
        fig = px.histogram(df, x=col, nbins=30, title=f"Distribuição de '{col}'",
                           template="plotly_white", color_discrete_sequence=["#4C72B0"])
        fig.update_layout(height=320, margin=dict(t=40))
        figuras.append((f"Distribuição: {col}", fig))

    # 2. Barras das primeiras colunas categóricas
    for col in tipos["categoricas"][:2]:
        contagem = df[col].value_counts().head(10).reset_index()
        contagem.columns = [col, "contagem"]
        fig = px.bar(contagem, x="contagem", y=col, orientation="h",
                     title=f"Frequência de '{col}'", template="plotly_white",
                     color="contagem", color_continuous_scale="Blues")
        fig.update_layout(height=320, margin=dict(t=40), coloraxis_showscale=False)
        figuras.append((f"Frequência: {col}", fig))

    # 3. Heatmap de correlação (se houver 2+ numéricas)
    if len(tipos["numericas"]) >= 2:
        corr = df[tipos["numericas"]].corr(numeric_only=True)
        fig = px.imshow(corr, text_auto=".2f", aspect="auto",
                        color_continuous_scale="RdBu_r", zmin=-1, zmax=1,
                        title="Correlação entre variáveis numéricas",
                        template="plotly_white")
        fig.update_layout(height=400, margin=dict(t=40))
        figuras.append(("Correlação", fig))

    return figuras[:max_graficos]


def correlacoes_fortes(df: pd.DataFrame, limite: float = 0.6) -> list:
    """Encontra pares de variáveis com correlação forte (|r| >= limite).

    Material valioso para a IA gerar insights ("X e Y andam juntos").
    """
    numericas = df.select_dtypes(include="number")
    if numericas.shape[1] < 2:
        return []

    corr = numericas.corr(numeric_only=True)
    achados = []
    cols = corr.columns
    for i in range(len(cols)):
        for j in range(i + 1, len(cols)):
            r = corr.iloc[i, j]
            if pd.notna(r) and abs(r) >= limite:
                achados.append({
                    "var1": str(cols[i]),
                    "var2": str(cols[j]),
                    "correlacao": round(float(r), 2),
                })
    return sorted(achados, key=lambda x: abs(x["correlacao"]), reverse=True)
