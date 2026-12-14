"""Interface Streamlit: explora uma partida de futebol (dados StatsBomb + LLM Gemini)."""
import pandas as pd
import plotly.express as px
import streamlit as st

from app.core.agent import criar_agente, perguntar
from app.core.data import DataSourceError, get_raw_match_data
from app.core.events import montar_fatos_partida
from app.core.llm import (
    ESTILOS_NARRACAO,
    LLMFalhaError,
    LLMNaoConfiguradoError,
    analisar_jogador,
    narrar_partida,
    resumir_partida,
)
from app.core.players import tabela_estatisticas

st.set_page_config(page_title="Análise de Partida", page_icon="⚽", layout="wide")

METRICAS = {
    "passes": "Passes",
    "passes_certos": "Passes certos",
    "finalizacoes": "Finalizações",
    "finalizacoes_no_alvo": "Finalizações no alvo",
    "gols": "Gols",
    "assistencias": "Assistências",
    "desarmes": "Desarmes",
    "interceptacoes": "Interceptações",
}
NOMES_ESTILO = {"formal": "Formal", "humoristico": "Humorístico", "tecnico": "Técnico"}
NOMES_CARTAO = {"Yellow Card": "Amarelo", "Red Card": "Vermelho", "Second Yellow": "Segundo amarelo"}


# Funções auxiliares           
def limpar(nome: str)  -> str:
    """O StatsBomb escreve N''Golo; aqui mostramos N'Golo."""
    return nome.replace("''", "'")


@st.cache_data(show_spinner="Baixando e processando a partida...")
def carregar_partida(match_id: int):
    """Baixa a partida uma vez e guarda em cache (fatos + tabela de jogadores)."""
    eventos = get_raw_match_data(match_id)["events"]
    return montar_fatos_partida(eventos), tabela_estatisticas(eventos)


@st.cache_resource(show_spinner=False)
def agente_da_partida(match_id: int):
    """Cria o agente ReAct uma vez por partida e reaproveita nas perguntas."""
    return criar_agente(get_raw_match_data(match_id)["events"])


def gerar_com_llm(chave: str, funcao, *args):
    """Chama o LLM e guarda o texto, para não gastar cota a cada clique."""
    try:
        with st.spinner("Gerando texto com o Gemini..."):
            st.session_state[chave] = funcao(*args)
    except LLMNaoConfiguradoError as erro:
        st.error(f"LLM não configurado: {erro}")
    except LLMFalhaError as erro:
        st.error(f"O LLM falhou: {erro}")


def tabela_de_eventos(fatos: dict)  -> pd.DataFrame:
    """Junta gols e cartões em uma tabela única, ordenada pelo tempo de jogo."""
    linhas = []
    for g in fatos["gols"]:
        if g["tipo"] == "gol_contra":
            detalhe = "Gol contra"
        elif g["tipo"] == "penalti":
            detalhe = "Pênalti"
        else:
            detalhe = f"Assistência: {limpar(g['assistencia'])}" if g["assistencia"] else ""
        linhas.append({"Período": g["periodo"], "Minuto": g["minuto"], "Evento": "Gol",
                       "Time": g["time"], "Jogador": limpar(g["jogador"]), "Detalhe": detalhe})
    for c in fatos["cartoes"]:
        linhas.append({"Período": c["periodo"], "Minuto": c["minuto"], "Evento": "Cartão",
                       "Time": c["time"], "Jogador": limpar(c["jogador"]),
                       "Detalhe": NOMES_CARTAO.get(c["cartao"], c["cartao"])})
    tabela = pd.DataFrame(linhas, columns=["Período", "Minuto", "Evento", "Time", "Jogador", "Detalhe"])
    return tabela.sort_values(["Período", "Minuto"]).reset_index(drop=True)


# Barra lateral: escolha da partida           
with st.sidebar:
    st.header("Partida")
    match_id = int(st.number_input("ID da partida (StatsBomb)", min_value=1, value=8658, step=1))
    st.caption("Exemplo: 8658 = final da Copa de 2018 (França x Croácia).")

try:
    fatos, tabela = carregar_partida(match_id)
except DataSourceError as erro:
    st.error(str(erro))
    st.stop()

tabela["nome"] = tabela["jogador"].map(limpar)
time_a, time_b = fatos["times"]
st.title(f"{time_a} {fatos['placar'][time_a]} x {fatos['placar'][time_b]} {time_b}")

aba_resumo, aba_eventos, aba_jogador, aba_comparar, aba_agente = st.tabs(
    ["Resumo e narração", "Eventos", "Jogador", "Comparar jogadores", "Agente"]
)

# Aba 1: resumo e narração (LLM)           
with aba_resumo:
    col_resumo, col_narracao = st.columns(2)
    with col_resumo:
        st.subheader("Resumo")
        if st.button("Gerar resumo", key="btn_resumo"):
            gerar_com_llm(f"resumo_{match_id}", resumir_partida, fatos)
        st.markdown(st.session_state.get(f"resumo_{match_id}", "Clique em *Gerar resumo*."))
    with col_narracao:
        st.subheader("Narração personalizada")
        estilo = st.selectbox("Estilo", list(ESTILOS_NARRACAO), format_func=NOMES_ESTILO.get, key="estilo")
        chave_narracao = f"narracao_{match_id}_{estilo}"
        if st.button("Gerar narração", key="btn_narracao"):
            gerar_com_llm(chave_narracao, narrar_partida, fatos, estilo)
        st.markdown(st.session_state.get(chave_narracao, "Escolha o estilo e clique em *Gerar narração*."))

    st.subheader("Estatísticas dos times")
    st.dataframe(pd.DataFrame(fatos["estatisticas_times"]).T)

# Aba 2: eventos com filtros           
with aba_eventos:
    eventos_tabela = tabela_de_eventos(fatos)
    col_tipo, col_time = st.columns(2)
    tipos = col_tipo.multiselect("Tipo de evento", ["Gol", "Cartão"], default=["Gol", "Cartão"])
    time_filtro = col_time.selectbox("Time", ["Todos", *fatos["times"]], key="filtro_time")

    filtrado = eventos_tabela[eventos_tabela["Evento"].isin(tipos)]
    if time_filtro != "Todos":
        filtrado = filtrado[filtrado["Time"] == time_filtro]
    if filtrado.empty:
        st.info("Nenhum evento com esses filtros.")
    else:
        st.dataframe(filtrado, hide_index=True)

# Aba 3: perfil de um jogador
with aba_jogador:
    time_escolhido = st.selectbox("Time", fatos["times"], key="time_jogador")
    elenco = tabela[tabela["time"] == time_escolhido].sort_values("minutos", ascending=False)
    jogador = st.selectbox("Jogador", list(elenco["jogador"]), format_func=limpar, key="jogador")
    linha = elenco[elenco["jogador"] == jogador].iloc[0]

    c1, c2, c3, c4, c5, c6 = st.columns(6)
    c1.metric("Minutos", int(linha["minutos"]))
    c2.metric("Passes", int(linha["passes"]))
    c3.metric("Precisão de passes", f"{linha['precisao_passes_pct']}%")
    c4.metric("Finalizações", int(linha["finalizacoes"]))
    c5.metric("Desarmes", int(linha["desarmes"]))
    c6.metric("Gols", int(linha["gols"]))

    dados_grafico = pd.DataFrame({"Estatística": list(METRICAS.values()),
                                  "Valor": [int(linha[m]) for m in METRICAS]})
    st.plotly_chart(px.bar(dados_grafico, x="Estatística", y="Valor", text="Valor",
                           title=f"Estatísticas de {limpar(jogador)}"))

    chave_analise = f"analise_{match_id}_{jogador}"
    if st.button("Gerar análise com IA", key="btn_analise"):
        estatisticas = {k: (v.item() if hasattr(v, "item") else v)
                        for k, v in linha.drop("nome").to_dict().items()}
        gerar_com_llm(chave_analise, analisar_jogador, estatisticas)
    if chave_analise in st.session_state:
        st.markdown(st.session_state[chave_analise])

# Aba 4: comparação entre dois jogadores
with aba_comparar:
    ordenada = tabela.sort_values(["time", "nome"])
    nomes = list(ordenada["jogador"])
    rotulo = {r["jogador"]: f"{r['nome']} ({r['time']})" for _, r in ordenada.iterrows()}
    col_a, col_b = st.columns(2)
    jogador_a = col_a.selectbox("Jogador A", nomes, index=0, format_func=rotulo.get, key="cmp_a")
    jogador_b = col_b.selectbox("Jogador B", nomes, index=len(nomes) // 2, format_func=rotulo.get, key="cmp_b")
    escolhidas = st.multiselect(
        "Estatísticas", list(METRICAS), default=["finalizacoes", "finalizacoes_no_alvo", "desarmes", "interceptacoes"],
        format_func=METRICAS.get,
    )

    if jogador_a == jogador_b:
        st.warning("Escolha dois jogadores diferentes.")
    elif not escolhidas:
        st.info("Escolha ao menos uma estatística.")
    else:
        a = tabela[tabela["jogador"] == jogador_a].iloc[0]
        b = tabela[tabela["jogador"] == jogador_b].iloc[0]
        comparacao = pd.DataFrame(
            [{"Jogador": a["nome"], "Estatística": METRICAS[m], "Valor": int(a[m])} for m in escolhidas]
            + [{"Jogador": b["nome"], "Estatística": METRICAS[m], "Valor": int(b[m])} for m in escolhidas]
        )
        st.plotly_chart(px.bar(comparacao, x="Estatística", y="Valor", color="Jogador",
                               barmode="group", text="Valor"))
        lado_a_lado = pd.DataFrame(
            {a["nome"]: [a["minutos"], f"{a['precisao_passes_pct']}%"] + [int(a[m]) for m in METRICAS],
             b["nome"]: [b["minutos"], f"{b['precisao_passes_pct']}%"] + [int(b[m]) for m in METRICAS]},
            index=["Minutos", "Precisão de passes", *METRICAS.values()],
        ).astype(str)
        st.dataframe(lado_a_lado)


# Aba 5: agente ReAct (LangChain)
with aba_agente:
    st.subheader("Pergunte sobre a partida")
    st.caption("Exemplos: Quem deu mais passes na partida? · "
               "Qual jogador teve mais finalizações no primeiro tempo? · Compare Griezmann e Modric")

    if st.session_state.get("chat_partida") != match_id:  # trocou de partida: zera a conversa
        st.session_state["chat"] = []
        st.session_state["chat_partida"] = match_id
    historico = st.session_state["chat"]

    for msg in historico:
        with st.chat_message(msg["papel"]):
            st.markdown(msg["texto"])
            if msg.get("passos"):
                with st.expander("Ferramentas usadas pelo agente"):
                    st.json(msg["passos"])

    pergunta = st.chat_input("Digite sua pergunta sobre a partida")
    if pergunta:
        historico.append({"papel": "user", "texto": pergunta})
        with st.chat_message("user"):
            st.markdown(pergunta)
        try:
            with st.chat_message("assistant"):
                with st.spinner("O agente está consultando os dados..."):
                    resposta, passos = perguntar(agente_da_partida(match_id), pergunta)
                st.markdown(resposta)
                with st.expander("Ferramentas usadas pelo agente"):
                    st.json(passos)
            historico.append({"papel": "assistant", "texto": resposta, "passos": passos})
        except LLMNaoConfiguradoError as erro:
            st.error(f"LLM não configurado: {erro}")
        except LLMFalhaError as erro:
            st.error(f"O agente falhou: {erro}")
