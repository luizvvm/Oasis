import plotly.express as px
import streamlit as st

from utils import GRUPOS_CLIMA, grupo_clima

df = st.session_state["df_filtrado"]

DIAS = ["segunda-feira", "terça-feira", "quarta-feira", "quinta-feira", "sexta-feira", "sábado", "domingo"]


def contagem(serie, nome, top=None):
    c = serie.value_counts()
    if top:
        c = c.head(top)
    return c.rename_axis(nome).reset_index(name="quantidade")


def barras(dados, categoria, cor, rotulo=None, hover=None):
    """Barras verticais. `hover` é uma coluna com o texto do tooltip no lugar do valor do eixo."""
    nome = rotulo or categoria
    fig = px.bar(dados, x=categoria, y="quantidade", color_discrete_sequence=[cor],
                 labels={categoria: nome, "quantidade": "Ocorrências"})
    fig.update_traces(
        customdata=dados[[hover or categoria]],
        hovertemplate=f"{nome}: %{{customdata[0]}}<br>Ocorrências: %{{y}}<extra></extra>",
    )
    st.plotly_chart(fig, use_container_width=True)


periodo = f"{df['data_inversa'].min():%d/%m/%Y} a {df['data_inversa'].max():%d/%m/%Y}"

st.title("Análises")
st.caption(
    "Quando e em quais condições ocorrem os acidentes? "
    "Investigue horários, causas, gravidade e características das vias nos registros selecionados."
)

c1, c2, c3, c4 = st.columns(4)
c1.metric("Total de ocorrências", len(df))
c2.metric("Vítimas fatais", int(df["mortos"].sum()))
c3.metric("Feridos graves", int(df["feridos_graves"].sum()))
c4.metric("Feridos leves", int(df["feridos_leves"].sum()))

tab_temporal, tab_causas, tab_clima, tab_via = st.tabs(
    ["Horários e dias", "Causas e gravidade", "Clima", "Via e municípios"]
)

with tab_temporal:
    col1, col2 = st.columns(2)
    with col1:
        st.markdown("**Total de ocorrências por horário do dia**")
        st.caption(f"Soma de todos os dias do período ({periodo}), não a média por dia.")
        por_hora = df.groupby("hora").size().reindex(range(24), fill_value=0)
        por_hora = por_hora.rename_axis("hora").reset_index(name="quantidade")
        por_hora["faixa"] = por_hora["hora"].map(lambda h: f"{h}:00-{h + 1}:00")
        barras(por_hora, "hora", "#1f77b4", rotulo="Hora", hover="faixa")
    with col2:
        st.markdown("**Total de ocorrências por dia da semana**")
        st.caption(f"Soma de todas as semanas do período ({periodo}).")
        por_dia = df["dia_semana"].value_counts().reindex(DIAS, fill_value=0)
        barras(por_dia.rename_axis("dia_semana").reset_index(name="quantidade"), "dia_semana", "#2ca02c", rotulo="Dia")
    st.markdown("**Ocorrências por fase do dia**")
    barras(contagem(df["fase_dia"], "fase_dia"), "fase_dia", "#9467bd", rotulo="Fase do dia")
    st.markdown(
        "- **Amanhecer:** período do nascer do sol, em que a luz ainda é fraca.\n"
        "- **Pleno dia:** dia claro, com boa visibilidade.\n"
        "- **Anoitecer:** período do pôr do sol, em que a luz vai acabando.\n"
        "- **Plena noite:** noite fechada, sem luz natural."
    )

with tab_causas:
    col1, col2 = st.columns(2)
    with col1:
        st.markdown("**Principais tipos de acidente**")
        barras(contagem(df["tipo_acidente"], "tipo_acidente", 8), "tipo_acidente", "#ff7f0e",
               rotulo="Tipo")
    with col2:
        st.markdown("**Classificação por severidade**")
        fig = px.pie(contagem(df["classificacao_acidente"], "classificacao"),
                     names="classificacao", values="quantidade", hole=0.4,
                     color_discrete_sequence=px.colors.qualitative.Set2)
        st.plotly_chart(fig, use_container_width=True)
    st.markdown("**Top 10 principais causas**")
    top_causas = contagem(df["causa_acidente"], "Causa do acidente", 10)
    st.dataframe(top_causas.rename(columns={"quantidade": "Total de ocorrências"}),
                 use_container_width=True, hide_index=True)

# Abaixo disso a taxa de mortes por condição oscila demais pra ser comparada
MIN_OCORRENCIAS_TAXA = 30
CORES_SEVERIDADE = {
    "Sem Vítimas": "#2ca02c",
    "Com Vítimas Feridas": "#ff7f0e",
    "Com Vítimas Fatais": "#d62728",
}

with tab_clima:
    st.caption(
        "Condição do tempo registrada pela PRF no momento do acidente. "
        "Use o filtro **Condição meteorológica** na barra lateral para ver só um tipo de tempo "
        "em todas as páginas, inclusive no mapa."
    )
    clima = df.assign(grupo_clima=df["condicao_metereologica"].map(grupo_clima))

    # Comparação direta: tempo seco x chuva
    por_grupo = clima.groupby("grupo_clima").agg(
        ocorrencias=("mortos", "size"), mortos=("mortos", "sum"), graves=("feridos_graves", "sum")
    )
    cols = st.columns(2)
    for col, grupo in zip(cols, ["Tempo seco", "Chuva"]):
        if grupo not in por_grupo.index:
            col.metric(f"{grupo}: mortes a cada 100 acidentes", "-")
            continue
        g = por_grupo.loc[grupo]
        taxa = g["mortos"] / g["ocorrencias"] * 100
        col.metric(
            f"{grupo}: mortes a cada 100 acidentes",
            f"{taxa:.1f}",
            help=f"{int(g['mortos'])} mortes em {int(g['ocorrencias'])} acidentes "
            f"({', '.join(GRUPOS_CLIMA[grupo])}).",
        )

    col1, col2 = st.columns(2)
    with col1:
        st.markdown("**Ocorrências por condição meteorológica**")
        barras(contagem(df["condicao_metereologica"], "condicao"), "condicao", "#17becf", rotulo="Clima")
    with col2:
        st.markdown("**Gravidade: mortos e feridos graves a cada 100 acidentes**")
        st.caption(
            f"Só condições com pelo menos {MIN_OCORRENCIAS_TAXA} acidentes no recorte; "
            "com poucos casos a taxa muda muito com uma única ocorrência."
        )
        taxas = clima.groupby("condicao_metereologica").agg(
            ocorrencias=("mortos", "size"), mortos=("mortos", "sum"), graves=("feridos_graves", "sum")
        )
        taxas = taxas[taxas["ocorrencias"] >= MIN_OCORRENCIAS_TAXA]
        if taxas.empty:
            st.info("Nenhuma condição tem acidentes suficientes no recorte atual.")
        else:
            taxas["Mortos"] = taxas["mortos"] / taxas["ocorrencias"] * 100
            taxas["Feridos graves"] = taxas["graves"] / taxas["ocorrencias"] * 100
            taxas = taxas.sort_values("Mortos", ascending=False).reset_index()
            longo = taxas.melt(
                id_vars=["condicao_metereologica", "ocorrencias"],
                value_vars=["Mortos", "Feridos graves"],
                var_name="vitimas", value_name="por_100",
            )
            fig = px.bar(
                longo, x="condicao_metereologica", y="por_100", color="vitimas", barmode="group",
                color_discrete_map={"Mortos": "#d62728", "Feridos graves": "#ff7f0e"},
                labels={"condicao_metereologica": "Clima", "por_100": "A cada 100 acidentes",
                        "vitimas": ""},
                custom_data=["ocorrencias"],
            )
            fig.update_traces(
                hovertemplate="%{x}<br>%{y:.1f} a cada 100 acidentes"
                "<br>Base: %{customdata[0]} acidentes<extra></extra>"
            )
            st.plotly_chart(fig, use_container_width=True)

    st.markdown("**Severidade dos acidentes em cada condição (%)**")
    sev = (
        clima.groupby(["condicao_metereologica", "classificacao_acidente"]).size()
        .rename("quantidade").reset_index()
    )
    sev["percentual"] = sev["quantidade"] / sev.groupby("condicao_metereologica")["quantidade"].transform("sum") * 100
    ordem = df["condicao_metereologica"].value_counts().index.tolist()
    fig = px.bar(
        sev, y="condicao_metereologica", x="percentual", color="classificacao_acidente",
        orientation="h", color_discrete_map=CORES_SEVERIDADE,
        category_orders={"condicao_metereologica": ordem,
                         "classificacao_acidente": list(CORES_SEVERIDADE)},
        labels={"condicao_metereologica": "Clima", "percentual": "% dos acidentes",
                "classificacao_acidente": "Classificação"},
        custom_data=["quantidade"],
    )
    fig.update_traces(hovertemplate="%{y}: %{x:.1f}% (%{customdata[0]} acidentes)<extra></extra>")
    st.plotly_chart(fig, use_container_width=True)

    st.markdown("**Clima x fase do dia (número de acidentes)**")
    cruzado = (
        df.groupby(["condicao_metereologica", "fase_dia"]).size().unstack(fill_value=0)
        .reindex(index=ordem)
    )
    fases = [f for f in ["Amanhecer", "Pleno dia", "Anoitecer", "Plena Noite"] if f in cruzado.columns]
    cruzado = cruzado[fases + [c for c in cruzado.columns if c not in fases]]
    fig = px.imshow(
        cruzado, text_auto=True, aspect="auto", color_continuous_scale="Blues",
        labels={"x": "Fase do dia", "y": "Clima", "color": "Acidentes"},
    )
    st.plotly_chart(fig, use_container_width=True)

with tab_via:
    st.markdown("**Traçado da via**")
    tracado = contagem(df["tracado_via"].str.replace(";", ", "), "tracado", 6)
    barras(tracado, "tracado", "#8c564b", rotulo="Traçado")
    st.markdown("**Municípios com maior volume de ocorrências**")
    top_mun = contagem(df["municipio"], "Município", 10)
    st.dataframe(top_mun.rename(columns={"quantidade": "Total de acidentes"}),
                 use_container_width=True, hide_index=True)

COLUNAS_TABELA = {
    "data_inversa": "Data",
    "horario": "Horário",
    "nome_corredor": "Rodovia",
    "km": "Km",
    "municipio": "Município",
    "tipo_acidente": "Tipo de acidente",
    "classificacao_acidente": "Classificação",
    "causa_acidente": "Causa",
    "condicao_metereologica": "Clima",
    "mortos": "Mortos",
    "feridos": "Feridos",
}

with st.expander("Exibir base de dados em tabela"):
    st.dataframe(
        df[list(COLUNAS_TABELA)].rename(columns=COLUNAS_TABELA),
        use_container_width=True,
        hide_index=True,
        column_config={"Data": st.column_config.DateColumn("Data", format="DD/MM/YYYY")},
    )
