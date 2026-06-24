"""
app.py — Assistente Inteligente de Análise de CSV.

Fluxo: Upload → Processamento → EDA automática → Perfil seguro → IA → Relatório.

Como rodar:
    streamlit run app.py

Para usar a IA real, defina a chave (uma das opções):
    - variável de ambiente ANTHROPIC_API_KEY, ou
    - arquivo .env (veja .env.example), ou
    - campo na barra lateral.
Sem chave, o app funciona em "modo demo" (insights por regras, sem custo).
"""

import os
from pathlib import Path

import streamlit as st
from dotenv import load_dotenv

from src.data_processing import carregar_csv, relatorio_qualidade
from src.eda import graficos_automaticos, correlacoes_fortes
from src.llm import gerar_insights, PRECOS, MODELO_PADRAO
from src.profile import build_profile

load_dotenv()  # carrega ANTHROPIC_API_KEY de um arquivo .env, se existir

st.set_page_config(page_title="Assistente de Análise de CSV", page_icon="🤖", layout="wide")

# ---------------------------------------------------------------------------
# Barra lateral: configuração da IA e upload
# ---------------------------------------------------------------------------
st.sidebar.title("⚙️ Configuração")

api_key = st.sidebar.text_input(
    "Chave da API Anthropic (opcional)",
    type="password",
    value=os.environ.get("ANTHROPIC_API_KEY", ""),
    help="Sem chave, o app roda em modo demo (sem custo). Com chave, usa o Claude.",
)
modelo = st.sidebar.selectbox(
    "Modelo (custo por 1M tokens)",
    options=list(PRECOS.keys()),
    index=list(PRECOS.keys()).index(MODELO_PADRAO) if MODELO_PADRAO in PRECOS else 0,
    format_func=lambda m: f"{m}  (US${PRECOS[m][0]}/US${PRECOS[m][1]})",
)

modo = "🤖 IA (Claude)" if api_key else "📐 Demo (regras, sem custo)"
st.sidebar.info(f"**Modo atual:** {modo}")

st.sidebar.markdown("---")
arquivo = st.sidebar.file_uploader("Envie um arquivo CSV", type=["csv"])
usar_exemplo = st.sidebar.button("Usar dataset de exemplo")

# ---------------------------------------------------------------------------
# Cabeçalho
# ---------------------------------------------------------------------------
st.title("🤖 Assistente Inteligente de Análise de CSV")
st.caption("Envie um CSV → o sistema analisa, encontra problemas e a IA interpreta os padrões.")

# Decide a fonte dos dados
df = None
if arquivo is not None:
    df = carregar_csv(arquivo)
elif usar_exemplo or "usar_exemplo" in st.session_state:
    st.session_state["usar_exemplo"] = True
    caminho = Path(__file__).parent / "data" / "exemplo.csv"
    df = carregar_csv(str(caminho))

if df is None:
    st.info("👈 Envie um CSV na barra lateral ou clique em **Usar dataset de exemplo** para começar.")
    st.stop()

# ---------------------------------------------------------------------------
# 1. Prévia dos dados
# ---------------------------------------------------------------------------
st.subheader("1. Prévia dos dados")
st.dataframe(df.head(10), width="stretch")

# ---------------------------------------------------------------------------
# 2. Qualidade dos dados (diagnóstico automático)
# ---------------------------------------------------------------------------
st.subheader("2. Qualidade dos dados")
qualidade = relatorio_qualidade(df)

c1, c2, c3, c4 = st.columns(4)
c1.metric("Linhas", f"{qualidade['n_linhas']:,}".replace(",", "."))
c2.metric("Colunas", qualidade["n_colunas"])
c3.metric("Células nulas", f"{qualidade['total_celulas_nulas']:,}".replace(",", "."))
c4.metric("Duplicatas", qualidade["n_duplicatas"])

if qualidade["problemas"]:
    cor = {"alta": "🔴", "média": "🟡", "baixa": "🟢"}
    with st.expander(f"⚠️ {len(qualidade['problemas'])} problema(s) detectado(s)", expanded=True):
        for p in qualidade["problemas"]:
            st.write(f"{cor.get(p['gravidade'], '⚪')} **{p['coluna']}** — {p['detalhe']} "
                     f"*(tipo: {p['tipo']}, gravidade: {p['gravidade']})*")
else:
    st.success("Nenhum problema grave de qualidade detectado. ✅")

# ---------------------------------------------------------------------------
# 3. EDA automática (gráficos gerados conforme os tipos de coluna)
# ---------------------------------------------------------------------------
st.subheader("3. Análise exploratória automática")
figuras = graficos_automaticos(df)
if figuras:
    cols = st.columns(2)
    for i, (titulo, fig) in enumerate(figuras):
        with cols[i % 2]:
            st.plotly_chart(fig, width="stretch")
else:
    st.write("Não foi possível gerar gráficos automáticos para este dataset.")

# ---------------------------------------------------------------------------
# 4. Interpretação da IA
# ---------------------------------------------------------------------------
st.subheader("4. Interpretação inteligente")

with st.expander("🔒 O que é enviado para a IA? (transparência e segurança)"):
    perfil_preview = build_profile(df)
    st.caption("Apenas este PERFIL ESTATÍSTICO é enviado — nunca os dados brutos. "
               "Isso protege dados sensíveis e reduz o custo de tokens.")
    st.json(perfil_preview, expanded=False)

if st.button("✨ Gerar análise inteligente", type="primary"):
    perfil = build_profile(df)
    correlacoes = correlacoes_fortes(df)
    with st.spinner("Analisando..."):
        try:
            resultado = gerar_insights(
                perfil, qualidade, correlacoes,
                api_key=api_key or None, modelo=modelo,
            )
        except RuntimeError as e:
            st.error(str(e))
            st.stop()

    st.markdown(resultado["texto"])

    # Rodapé com transparência de custo (essencial num projeto com LLM)
    st.markdown("---")
    if resultado["modo"] == "ia":
        m1, m2, m3 = st.columns(3)
        m1.metric("Tokens de entrada", f"{resultado['tokens_entrada']:,}".replace(",", "."))
        m2.metric("Tokens de saída", f"{resultado['tokens_saida']:,}".replace(",", "."))
        m3.metric("Custo estimado", f"US$ {resultado['custo_usd']:.5f}")
        st.caption(f"Gerado por **{resultado['modelo']}** · "
                   "o custo é minúsculo porque enviamos só o perfil, não os dados.")
    else:
        st.caption("📐 Gerado em **modo demo** (regras, sem custo). "
                   "Adicione uma chave de API na barra lateral para usar o Claude.")
