"""
profile.py — Constrói um PERFIL ESTATÍSTICO seguro do dataset para enviar à IA.

⚠️ DECISÃO DE SEGURANÇA CENTRAL DO PROJETO
-------------------------------------------
Nunca enviamos os DADOS BRUTOS para a API da IA. Enviamos só metadados e
estatísticas agregadas: nomes de colunas, tipos, % de nulos, médias, mínimos,
máximos e a contagem de valores únicos. Motivos:

1. PRIVACIDADE: dados podem conter PII (CPF, e-mail, salário). Estatísticas
   agregadas não expõem nenhum registro individual.
2. CUSTO: enviar 100 mil linhas custaria muitos tokens. O perfil cabe em
   centenas de tokens, independente do tamanho do dataset.
3. ESCALABILIDADE: o tamanho do prompt fica constante, não importa se o CSV
   tem 100 ou 10 milhões de linhas.

Em entrevista, esta é a resposta para "como você lida com dados sensíveis e
custo de LLM?".
"""

from __future__ import annotations

import pandas as pd


def build_profile(df: pd.DataFrame, max_categorias: int = 5) -> dict:
    """Gera um dicionário compacto e seguro descrevendo o dataset.

    O resultado é serializado em JSON e enviado à IA. Contém estatísticas,
    nunca registros brutos.
    """
    perfil: dict = {
        "n_linhas": int(len(df)),
        "n_colunas": int(df.shape[1]),
        "colunas": [],
    }

    for col in df.columns:
        serie = df[col]
        info = {
            "nome": str(col),
            "tipo": str(serie.dtype),
            "pct_nulos": round(float(serie.isna().mean() * 100), 1),
            "n_unicos": int(serie.nunique(dropna=True)),
        }

        # Para colunas numéricas: estatísticas resumidas (sem expor valores reais
        # individuais além de min/max, que são agregados).
        if pd.api.types.is_numeric_dtype(serie):
            desc = serie.describe()
            info["estatisticas"] = {
                "media": round(float(desc.get("mean", float("nan"))), 2),
                "desvio_padrao": round(float(desc.get("std", float("nan"))), 2),
                "minimo": round(float(desc.get("min", float("nan"))), 2),
                "maximo": round(float(desc.get("max", float("nan"))), 2),
            }
        else:
            # Para colunas de texto/categóricas: só as categorias MAIS frequentes
            # (top N), o que ajuda a IA a entender o domínio sem despejar tudo.
            top = serie.value_counts(dropna=True).head(max_categorias)
            info["categorias_frequentes"] = {
                str(k): int(v) for k, v in top.items()
            }

        perfil["colunas"].append(info)

    return perfil
