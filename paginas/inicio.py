import streamlit as st

from utils import load_data

df = load_data()

# Espaçamento da apresentação do projeto
st.markdown(
    """<style>
    [data-testid="stMainBlockContainer"] { padding-top: 2.5rem; padding-bottom: 0; gap: clamp(0.5rem, 1.3vh, 1rem); }
    [data-testid="stMainBlockContainer"] hr { margin: clamp(0.5rem, 1.3vh, 1rem) 0; }
    [data-testid="stMainBlockContainer"] h1 { padding: 0 0 clamp(0.25rem, 1vh, 0.75rem) 0; }
    [data-testid="stMainBlockContainer"] h3 { padding: clamp(0.25rem, 1vh, 0.75rem) 0; }
    </style>""",
    unsafe_allow_html=True,
)

st.title("Projeto Oasis")
st.subheader("Informação para aproximar a saúde de quem precisa")
st.write(
    "O Projeto Oasis reúne registros de acidentes nas rodovias federais do Rio de Janeiro, "
    "informações sobre hospitais e unidades de pronto atendimento e as condições do tempo "
    "observadas no momento de cada ocorrência. A proposta é tornar esses dados mais fáceis "
    "de explorar e ajudar a identificar onde o acesso à rede de saúde pode merecer atenção."
)
st.write(
    "No painel, é possível acompanhar onde e quando acontecem as batidas, comparar sua "
    "gravidade e as condições da via, e medir a distância em linha reta até as unidades de "
    "saúde cadastradas. A ferramenta também permite testar cenários: escolher quantas novas "
    "unidades de urgência simular e observar quais pontos reduziriam mais a distância "
    "ponderada pelas ocorrências, pela gravidade, pelo clima e pelo período do dia."
)

c1, c2, c3, c4 = st.columns(4)
c1.metric("Ocorrências", f"{len(df):,}".replace(",", "."))
c2.metric("Vítimas fatais", int(df["mortos"].sum()))
c3.metric("Rodovias", df["nome_corredor"].nunique())
c4.metric(
    "Período",
    f"{df['data_inversa'].min():%d/%m} a {df['data_inversa'].max():%d/%m/%Y}",
)

st.markdown("---")
st.markdown("### O que este painel pode ajudar a investigar")
st.markdown(
    "- **Onde o acesso é mais difícil:** compare as ocorrências com a localização das "
    "unidades de saúde e encontre trechos que ficam mais distantes.\n"
    "- **Em que condições acontecem as batidas:** explore horários, gravidade, causas, "
    "características das rodovias e o tempo registrado pela PRF.\n"
    "- **Como priorizar novas análises:** simule pontos candidatos para unidades de urgência "
    "e ajuste o peso atribuído à distância, às vítimas, à chuva, à visibilidade e à luz do dia."
)
st.info(
    "As simulações são exploratórias. Os dados disponíveis não incluem população, trânsito, "
    "rotas por estrada, capacidade de atendimento ou disponibilidade de terrenos. Por isso, "
    "distâncias são estimativas em linha reta e os pontos propostos precisam de avaliação "
    "técnica e territorial antes de qualquer decisão."
)

st.markdown("---")
st.markdown("### Como explorar o projeto")
st.caption("Comece pela pergunta que você quer responder.")

col_mapa, col_analises, col_distancia, col_planejamento = st.columns(4)
with col_mapa:
    st.markdown("**Mapa**")
    st.write("**Onde estão as ocorrências?** Explore os pontos, as concentrações e as áreas mais distantes da rede de saúde.")
    st.page_link("paginas/mapa.py", label="Abrir o mapa")
with col_analises:
    st.markdown("**Análises**")
    st.write("**Quando e em quais condições acontecem?** Compare horários, causas, gravidade, clima e características das vias.")
    st.page_link("paginas/analises.py", label="Abrir as análises")
with col_distancia:
    st.markdown("**Distância das unidades**")
    st.write("**Quais ocorrências ficam mais longe?** Consulte o mapa e o ranking das batidas mais distantes da unidade selecionada mais próxima.")
    st.page_link(
        "paginas/distancia_hospitais.py",
        label="Consultar distâncias",
    )
with col_planejamento:
    st.markdown("**Planejamento de unidades**")
    st.write(
        "**Onde uma nova unidade poderia ajudar?** Escolha uma quantidade e compare "
        "pontos candidatos, com pesos ajustáveis para gravidade, clima e período do dia."
    )
    st.page_link(
        "paginas/planejamento_unidades.py",
        label="Simular pontos candidatos",
    )

st.markdown("---")
st.markdown("### De onde vêm os dados")
st.markdown(
    "- **Acidentes e condições do tempo:** dados abertos da Polícia Rodoviária Federal (PRF), recorte do RJ em 2026.\n"
    "- **Unidades de saúde:** Cadastro Nacional de Estabelecimentos de Saúde (CNES/DATASUS), conforme a base disponível.\n"
    "- **Período da base:** "
    + f"{df['data_inversa'].min():%d/%m/%Y} a {df['data_inversa'].max():%d/%m/%Y}.\n"
    + "- **Filtros:** os grupos de rodovias selecionados acompanham a navegação entre Mapa, Análises e Distância dos hospitais."
)

st.markdown("### Sobre o projeto")
st.write(
    "O Oasis é um projeto acadêmico e aberto, desenvolvido em Python com Streamlit, "
    "Plotly e PyDeck. Seu objetivo é apoiar a leitura dos dados e a conversa sobre "
    "acesso à saúde e segurança viária no Rio de Janeiro; não substitui planejamento "
    "público, avaliação profissional ou serviços de emergência."
)
