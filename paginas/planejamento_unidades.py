import numpy as np
import pydeck as pdk
import streamlit as st

from planejamento import planejar_unidades
from utils import filtro_tipos_unidade, load_hospitals

df = st.session_state["df_filtrado"]
hospitais = load_hospitals()

st.title("Planejamento de unidades de saúde")
st.caption(
    "Simule quantas novas unidades de urgência poderiam melhorar o acesso às ocorrências "
    "registradas. Os pontos são estimativas para discussão, não locais aprovados para construção."
)

tipos = filtro_tipos_unidade()
hospitais = hospitais[hospitais["ds_tipo_unidade"].isin(tipos)].copy()
if hospitais.empty:
    st.warning("Selecione ao menos um tipo de unidade de saúde para comparar o acesso.")
    st.stop()

acidentes = df.dropna(subset=["latitude", "longitude"]).copy()
locais_distintos = acidentes[["latitude", "longitude"]].drop_duplicates().shape[0]
if acidentes.empty:
    st.warning("Não há ocorrências com coordenadas válidas nos filtros atuais.")
    st.stop()
max_quantidade = max(1, min(15, locais_distintos))


@st.cache_data
def calcular_planejamento(acidentes, hospitais, quantidade, pesos):
    return planejar_unidades(
        acidentes,
        hospitais,
        quantidade,
        peso_morte=pesos["morte"],
        peso_ferido_grave=pesos["ferido_grave"],
        peso_ferido_leve=pesos["ferido_leve"],
        peso_chuva=pesos["chuva"],
        peso_baixa_visibilidade=pesos["baixa_visibilidade"],
        peso_periodo_noturno=pesos["periodo_noturno"],
        peso_ceu_claro=pesos["ceu_claro"],
    )


with st.sidebar.expander("Pesos de prioridade", expanded=True):
    st.caption(
        "Os pesos aumentam a prioridade de ocorrências graves ou registradas em condições "
        "que podem dificultar o atendimento. O impacto de distância é medido em quilômetros."
    )
    peso_morte = st.slider("Peso por vítima fatal", 0.0, 10.0, 5.0, 0.5)
    peso_ferido_grave = st.slider("Peso por ferido grave", 0.0, 5.0, 2.0, 0.5)
    peso_ferido_leve = st.slider("Peso por ferido leve", 0.0, 2.0, 0.5, 0.1)
    peso_chuva = st.slider("Multiplicador para chuva ou garoa", 1.0, 3.0, 1.5, 0.1)
    peso_baixa_visibilidade = st.slider(
        "Multiplicador para baixa visibilidade ou vento", 1.0, 3.0, 1.3, 0.1
    )
    peso_periodo_noturno = st.slider(
        "Multiplicador para noite e transição de luz", 1.0, 2.0, 1.2, 0.1
    )
    peso_ceu_claro = st.slider(
        "Multiplicador para céu claro ou sol", 0.5, 2.0, 1.0, 0.1
    )

quantidade = st.number_input(
    "Quantidade de novas unidades para simular",
    min_value=1,
    max_value=max_quantidade,
    value=min(3, max_quantidade),
    step=1,
    help=(
        f"Escolha de 1 a {max_quantidade} unidades. O cálculo pode sugerir menos pontos "
        "se não houver redução adicional mensurável."
    ),
)

try:
    resultado = calcular_planejamento(
        acidentes,
        hospitais,
        int(quantidade),
        {
            "morte": peso_morte,
            "ferido_grave": peso_ferido_grave,
            "ferido_leve": peso_ferido_leve,
            "chuva": peso_chuva,
            "baixa_visibilidade": peso_baixa_visibilidade,
            "periodo_noturno": peso_periodo_noturno,
            "ceu_claro": peso_ceu_claro,
        },
    )
except ValueError as erro:
    st.error(str(erro))
    st.stop()

sugestoes = resultado.sugestoes.copy()
if sugestoes.empty:
    st.info("Os dados atuais não indicaram pontos que reduzam a distância de acesso.")
    st.stop()

media_antes = float(np.average(resultado.distancias_antes_km, weights=resultado.pesos))
media_depois = float(np.average(resultado.distancias_depois_km, weights=resultado.pesos))
antes_10_km = int((resultado.distancias_antes_km <= 10).sum())
depois_10_km = int((resultado.distancias_depois_km <= 10).sum())
periodo = (
    f"{df['data_inversa'].min():%d/%m/%Y} a {df['data_inversa'].max():%d/%m/%Y}"
)

st.subheader("O que a simulação indica")
c1, c2, c3 = st.columns(3)
c1.metric(
    "Distância média ponderada até uma unidade",
    f"{media_depois:.1f} km",
    delta=f"{media_depois - media_antes:+.1f} km após incluir as propostas",
    delta_color="inverse",
    help=(
        f"Antes: {media_antes:.1f} km. Distância geodésica em linha reta, ponderada "
        "pela gravidade, clima e período do dia."
    ),
)
c2.metric(
    "Ocorrências a até 10 km",
    f"{depois_10_km:,}".replace(",", "."),
    delta=f"{depois_10_km - antes_10_km:+,}".replace(",", "."),
    help="Contagem simples das ocorrências que ficam a até 10 km de uma unidade selecionada.",
)
c3.metric("Pontos sugeridos", len(sugestoes))
if len(sugestoes) < quantidade:
    st.info(
        f"Foram solicitados {quantidade} pontos, mas apenas {len(sugestoes)} "
        "trouxeram uma redução adicional mensurável no recorte atual."
    )
st.caption(
    (
        f"Recorte analisado: {len(resultado.demanda):,} ocorrências com coordenadas, "
        f"{len(hospitais):,} unidades selecionadas e dados da PRF de {periodo}."
    ).replace(",", ".")
)

st.subheader("Pontos para avaliação")
st.write(
    "Cada proposta parte de uma coordenada onde já houve uma ocorrência. A ordem indica "
    "quanto aquele ponto reduz a distância ponderada depois das propostas anteriores."
)

tooltip_hospital = (
    "<b>"
    + hospitais["nome_hospital"].fillna("Unidade de saúde")
    + "</b><br/>"
    + hospitais["ds_tipo_unidade"].fillna("-")
    + "<br/>"
    + hospitais["municipio"].fillna("-")
)
hospitais["tooltip_html"] = tooltip_hospital
sugestoes["tooltip_html"] = (
    "<b>Ponto candidato " + sugestoes["ordem"].astype(str) + "</b><br/>"
    + sugestoes.get("municipio", "-").fillna("-").astype(str)
    + " · "
    + sugestoes.get("nome_corredor", "-").fillna("-").astype(str)
    + "<br/>Redução ponderada média: "
    + sugestoes["reducao_ponderada_media_km"].map(lambda km: f"{km:.2f} km")
)

camadas = [
    pdk.Layer(
        "ScatterplotLayer",
        data=resultado.demanda,
        get_position=["longitude", "latitude"],
        get_fill_color=[210, 70, 70, 110],
        get_radius=250,
        radius_min_pixels=3,
        radius_max_pixels=8,
        pickable=False,
    ),
    pdk.Layer(
        "ScatterplotLayer",
        data=hospitais,
        get_position=["longitude", "latitude"],
        get_fill_color=[40, 105, 190, 210],
        get_line_color=[255, 255, 255, 220],
        get_radius=500,
        radius_min_pixels=5,
        radius_max_pixels=12,
        stroked=True,
        pickable=True,
    ),
    pdk.Layer(
        "ScatterplotLayer",
        data=sugestoes,
        get_position=["longitude", "latitude"],
        get_fill_color=[120, 65, 160, 240],
        get_line_color=[255, 255, 255, 255],
        get_radius=900,
        radius_min_pixels=8,
        radius_max_pixels=18,
        stroked=True,
        pickable=True,
    ),
]
mapa = pdk.Deck(
    layers=camadas,
    initial_view_state=pdk.ViewState(
        latitude=resultado.demanda["latitude"].mean(),
        longitude=resultado.demanda["longitude"].mean(),
        zoom=7,
        pitch=0,
    ),
    tooltip={
        "html": "{tooltip_html}",
        "style": {"backgroundColor": "white", "color": "black"},
    },
)
st.pydeck_chart(mapa, height=520)
st.caption(
    "Vermelho: ocorrências consideradas. Azul: unidades de saúde selecionadas. "
    "Roxo: pontos candidatos na ordem sugerida."
)

colunas = [
    coluna
    for coluna in ["ordem", "municipio", "nome_corredor", "latitude", "longitude"]
    if coluna in sugestoes
]
tabela = sugestoes[colunas + ["distancia_rede_atual_km", "reducao_ponderada_media_km"]].rename(
    columns={
        "ordem": "Ordem",
        "municipio": "Município de referência",
        "nome_corredor": "Rodovia de referência",
        "latitude": "Latitude",
        "longitude": "Longitude",
        "distancia_rede_atual_km": "Distância da rede atual (km)",
        "reducao_ponderada_media_km": "Redução média ponderada (km)",
    }
)
st.dataframe(
    tabela,
    use_container_width=True,
    hide_index=True,
    column_config={
        "Latitude": st.column_config.NumberColumn("Latitude", format="%.4f"),
        "Longitude": st.column_config.NumberColumn("Longitude", format="%.4f"),
        "Distância da rede atual (km)": st.column_config.NumberColumn(
            "Distância da rede atual (km)", format="%.2f"
        ),
        "Redução média ponderada (km)": st.column_config.NumberColumn(
            "Redução média ponderada (km)", format="%.2f"
        ),
    },
)

with st.expander("Como interpretar e quais são os limites desta estimativa"):
    st.markdown(
        "- A prioridade combina distância em linha reta, vítimas fatais e feridas, "
        "condição meteorológica e fase do dia registradas pela PRF.\n"
        "- Chuva, garoa, baixa visibilidade, vento e períodos com pouca luz podem receber "
        "pesos maiores. Céu claro e sol têm um peso próprio, ajustável na barra lateral.\n"
        "- Os locais candidatos vêm de coordenadas de acidentes; não há dados de população, "
        "disponibilidade de terrenos, capacidade dos serviços, trânsito ou rotas viárias.\n"
        "- O clima é o registrado pela PRF no momento do acidente, não uma previsão nem "
        "uma medição meteorológica atual.\n"
        "- A distância é geodésica em linha reta, não distância por estrada nem tempo de viagem. "
        "As propostas exigem validação territorial, operacional e de saúde pública antes de "
        "qualquer decisão."
    )
