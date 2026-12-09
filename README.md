# Projeto Oasis

Painel interativo para explorar acidentes nas rodovias federais do Rio de Janeiro e sua relação com o acesso à rede de saúde. O Oasis reúne registros da Polícia Rodoviária Federal (PRF), unidades cadastradas no Cadastro Nacional de Estabelecimentos de Saúde (CNES/DATASUS) e condições meteorológicas anotadas no momento das ocorrências.

Além de mapas e análises de horário, gravidade e clima, o painel permite simular até 15 pontos candidatos para novas unidades de urgência por vez. A pessoa usuária escolhe a quantidade de pontos e ajusta o peso de vítimas, chuva, visibilidade e período do dia. Um método guloso seleciona, entre coordenadas onde houve acidentes, as opções que mais reduzem a distância geodésica ponderada até as unidades selecionadas.

## Como interpretar as simulações

- As coordenadas sugeridas são referências exploratórias baseadas em ocorrências registradas, não terrenos identificados, locais aprovados ou recomendações oficiais de construção.
- A prioridade reflete os registros de acidentes disponíveis; não há dados de população, capacidade das unidades, trânsito, rotas por estrada, disponibilidade de terrenos ou condições meteorológicas atuais.
- As distâncias são medidas em linha reta. Não representam distância rodoviária nem tempo de atendimento.
- As condições do tempo são as informadas pela PRF para cada ocorrência.
- Os resultados não substituem estudos de viabilidade, avaliação de saúde pública ou planejamento territorial.

O projeto é acadêmico, desenvolvido em Python, Streamlit, Plotly e PyDeck. A publicação como serviço oficial depende de revisão dos dados e métodos, definição de responsável institucional, hospedagem e domínio próprios.


## Como rodar o projeto localmente

Siga os passos abaixo na ordem para configurar o ambiente e iniciar a aplicação.

Recomendo que utilize um venv.

**1. Crie e ative um ambiente virtual (Recomendado)**
Crie um ambiente virtual (venv) antes de instalar as dependências do projeto.

No Windows:
```bash
python -m venv venv
venv\Scripts\activate
```

No Linux / macOS:

```bash
python3 -m venv venv
source venv/bin/activate
```

**2. Instale as dependências**
Abra o terminal na raiz do projeto e instale as bibliotecas necessárias:
```bash
pip install -r requirements.txt
```

**3. Prepare a base de dados**
O arquivo `datatran2026_rj.csv` acompanha o repositório. Para atualizá-lo, o script consulta uma fonte externa e precisa de acesso à internet:
```bash
python data_prep.py
```


**4. Rode a aplicação**
No terminal com o ambiente virtual ativado (o venv) execute:
```bash
streamlit run app.py
```

## Navegação

- **Mapa:** ocorrências, unidades de saúde e áreas com batidas distantes da rede.
- **Análises:** padrões por horário, gravidade, causas, clima, rodovias e municípios.
- **Distância das unidades:** ranking e mapa das ocorrências mais distantes.
- **Planejamento de unidades:** comparação de cenários com pontos candidatos e pesos ajustáveis.

## Testes

Execute os testes da simulação de planejamento com:

```bash
python -m unittest
```