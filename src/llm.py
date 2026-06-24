"""
llm.py — Interpretação dos dados pela IA (modo híbrido).

MODO HÍBRIDO (decisão de produto):
  - Se houver uma chave de API (ANTHROPIC_API_KEY), usamos o modelo Claude de
    verdade para gerar insights em linguagem natural.
  - Se NÃO houver chave, caímos num "modo demo" que gera insights por REGRAS
    (sem custo, sem internet). Assim o projeto roda para qualquer pessoa que
    clonar o repo, e você pluga sua chave quando quiser o poder do LLM.

Custos e modelos: documentados em PRECOS abaixo. O modelo é configurável via a
variável de ambiente ANTHROPIC_MODEL — útil para trocar por um modelo mais
barato (claude-haiku-4-5) em produção de alto volume.
"""

from __future__ import annotations

import json
import os

# Preços públicos por 1 milhão de tokens (input, output), em US$.
# Fonte: tabela de modelos da Anthropic. Usados para estimar o custo de cada análise.
PRECOS = {
    "claude-opus-4-8": (5.00, 25.00),
    "claude-sonnet-4-6": (3.00, 15.00),
    "claude-haiku-4-5": (1.00, 5.00),
}

# Modelo padrão. Opus 4.8 é o mais capaz; para reduzir custo em alto volume,
# defina ANTHROPIC_MODEL=claude-haiku-4-5 (≈5x mais barato).
MODELO_PADRAO = os.environ.get("ANTHROPIC_MODEL", "claude-opus-4-8")

SYSTEM_PROMPT = """Você é um analista de dados sênior. Recebe o PERFIL ESTATÍSTICO \
de um dataset (não os dados brutos) e produz uma análise objetiva em português.

Responda SEMPRE em Markdown com exatamente estas três seções:

## 🩺 Qualidade dos dados
Avalie os problemas encontrados (nulos, duplicatas, tipos incorretos) e o impacto \
deles na confiabilidade da análise.

## 🔍 Padrões encontrados
Aponte relações, distribuições e correlações relevantes que o perfil sugere.

## 💡 Recomendações
Liste de 3 a 5 ações práticas e priorizadas (limpeza, próximas análises, cuidados).

Seja específico e cite nomes de colunas. Não invente valores que não estão no perfil."""


def _montar_prompt(perfil: dict, qualidade: dict, correlacoes: list) -> str:
    """Monta a mensagem do usuário com o perfil seguro (JSON), sem dados brutos."""
    return (
        "Analise este dataset a partir do seu perfil estatístico:\n\n"
        f"PERFIL:\n{json.dumps(perfil, ensure_ascii=False, indent=2)}\n\n"
        f"PROBLEMAS DE QUALIDADE:\n{json.dumps(qualidade['problemas'], ensure_ascii=False, indent=2)}\n\n"
        f"CORRELAÇÕES FORTES:\n{json.dumps(correlacoes, ensure_ascii=False, indent=2)}"
    )


def _estimar_custo(modelo: str, tokens_in: int, tokens_out: int) -> float:
    """Calcula o custo em US$ de uma chamada, a partir dos tokens usados."""
    preco_in, preco_out = PRECOS.get(modelo, PRECOS["claude-opus-4-8"])
    return round((tokens_in / 1_000_000) * preco_in + (tokens_out / 1_000_000) * preco_out, 6)


# ---------------------------------------------------------------------------
# Caminho 1: IA real (Claude via SDK oficial da Anthropic)
# ---------------------------------------------------------------------------
def _insights_via_ia(perfil, qualidade, correlacoes, api_key, modelo) -> dict:
    import anthropic  # importado aqui para o modo demo não exigir a lib

    client = anthropic.Anthropic(api_key=api_key)
    prompt = _montar_prompt(perfil, qualidade, correlacoes)

    try:
        resposta = client.messages.create(
            model=modelo,
            max_tokens=1500,
            system=SYSTEM_PROMPT,
            messages=[{"role": "user", "content": prompt}],
        )
    except anthropic.AuthenticationError as e:
        raise RuntimeError("Chave de API inválida. Verifique ANTHROPIC_API_KEY.") from e
    except anthropic.RateLimitError as e:
        raise RuntimeError("Limite de requisições atingido. Tente novamente em instantes.") from e
    except anthropic.APIError as e:
        raise RuntimeError(f"Erro na API da Anthropic: {e}") from e

    texto = "".join(bloco.text for bloco in resposta.content if bloco.type == "text")
    uso = resposta.usage
    return {
        "modo": "ia",
        "modelo": modelo,
        "texto": texto,
        "tokens_entrada": uso.input_tokens,
        "tokens_saida": uso.output_tokens,
        "custo_usd": _estimar_custo(modelo, uso.input_tokens, uso.output_tokens),
    }


# ---------------------------------------------------------------------------
# Caminho 2: modo demo (regras, sem custo) — gera insights a partir do perfil
# ---------------------------------------------------------------------------
def _insights_via_regras(perfil, qualidade, correlacoes) -> dict:
    linhas = [f"## 🩺 Qualidade dos dados"]
    problemas = qualidade["problemas"]
    if not problemas:
        linhas.append("Nenhum problema grave detectado — o dataset parece limpo. ✅")
    else:
        graves = [p for p in problemas if p["gravidade"] == "alta"]
        if graves:
            linhas.append(
                f"⚠️ **{len(graves)} problema(s) de alta gravidade.** "
                f"Destaque para `{graves[0]['coluna']}` ({graves[0]['detalhe']})."
            )
        linhas.append(f"Total de {len(problemas)} problema(s) detectado(s):")
        for p in problemas[:6]:
            linhas.append(f"- **{p['coluna']}** — {p['detalhe']} (gravidade {p['gravidade']})")

    linhas.append("\n## 🔍 Padrões encontrados")
    n_num = sum(1 for c in perfil["colunas"] if "estatisticas" in c)
    n_cat = sum(1 for c in perfil["colunas"] if "categorias_frequentes" in c)
    n_linhas_fmt = f"{perfil['n_linhas']:,}".replace(",", ".")  # separador de milhar BR
    linhas.append(
        f"O dataset tem **{n_linhas_fmt} linhas** e **{perfil['n_colunas']} colunas** "
        f"({n_num} numéricas, {n_cat} categóricas)."
    )
    if correlacoes:
        c = correlacoes[0]
        sentido = "positiva" if c["correlacao"] > 0 else "negativa"
        linhas.append(
            f"Correlação **{sentido}** forte entre `{c['var1']}` e `{c['var2']}` "
            f"(r = {c['correlacao']}). Vale investigar a causa."
        )
    else:
        linhas.append("Nenhuma correlação forte (|r| ≥ 0,6) entre as variáveis numéricas.")

    linhas.append("\n## 💡 Recomendações")
    recs = []
    if any(p["tipo"] == "valores_ausentes" for p in problemas):
        recs.append("Tratar os valores ausentes (imputar ou remover, conforme o caso).")
    if any(p["tipo"] == "duplicatas" for p in problemas):
        recs.append("Remover as linhas duplicadas antes de qualquer análise.")
    if any(p["tipo"] == "tipo_incorreto" for p in problemas):
        recs.append("Converter colunas numéricas que estão como texto.")
    if correlacoes:
        recs.append("Aprofundar a relação entre as variáveis mais correlacionadas.")
    recs.append("Validar os achados com o time de negócio antes de decidir.")
    for i, r in enumerate(recs[:5], 1):
        linhas.append(f"{i}. {r}")

    return {
        "modo": "demo",
        "modelo": "regras (sem IA)",
        "texto": "\n".join(linhas),
        "tokens_entrada": 0,
        "tokens_saida": 0,
        "custo_usd": 0.0,
    }


# ---------------------------------------------------------------------------
# Função pública: decide entre IA e demo
# ---------------------------------------------------------------------------
def gerar_insights(perfil, qualidade, correlacoes, *, api_key=None,
                   modelo: str | None = None) -> dict:
    """Gera insights. Usa a IA se houver chave; senão, cai no modo demo (regras)."""
    modelo = modelo or MODELO_PADRAO
    if api_key:
        return _insights_via_ia(perfil, qualidade, correlacoes, api_key, modelo)
    return _insights_via_regras(perfil, qualidade, correlacoes)
