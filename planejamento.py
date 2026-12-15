"""Estimativas de locais candidatos para ampliar a cobertura de unidades de saúde."""

from dataclasses import dataclass

import numpy as np
import pandas as pd

from riscos import haversine_km


@dataclass(frozen=True)
class ResultadoPlanejamento:
    sugestoes: pd.DataFrame
    demanda: pd.DataFrame
    pesos: np.ndarray
    distancias_antes_km: np.ndarray
    distancias_depois_km: np.ndarray


def _coordenadas_validas(dados):
    coordenadas = dados[["latitude", "longitude"]].apply(pd.to_numeric, errors="coerce")
    validas = (
        np.isfinite(coordenadas["latitude"])
        & np.isfinite(coordenadas["longitude"])
        & coordenadas["latitude"].between(-90, 90)
        & coordenadas["longitude"].between(-180, 180)
    )
    return dados.loc[validas].copy().assign(
        latitude=coordenadas.loc[validas, "latitude"],
        longitude=coordenadas.loc[validas, "longitude"],
    )


def calcular_pesos(
    acidentes,
    peso_morte=5.0,
    peso_ferido_grave=2.0,
    peso_ferido_leve=0.5,
    peso_chuva=1.5,
    peso_baixa_visibilidade=1.3,
    peso_periodo_noturno=1.2,
    peso_ceu_claro=1.0,
):
    """Calcula a prioridade relativa de cada ocorrência com os dados históricos disponíveis."""
    mortes = pd.to_numeric(
        acidentes.get("mortos", pd.Series(0, index=acidentes.index)), errors="coerce"
    ).fillna(0).to_numpy()
    graves = pd.to_numeric(
        acidentes.get("feridos_graves", pd.Series(0, index=acidentes.index)), errors="coerce"
    ).fillna(0).to_numpy()
    leves = pd.to_numeric(
        acidentes.get("feridos_leves", pd.Series(0, index=acidentes.index)), errors="coerce"
    ).fillna(0).to_numpy()

    pesos = (
        1
        + mortes * peso_morte
        + graves * peso_ferido_grave
        + leves * peso_ferido_leve
    )

    clima = acidentes.get(
        "condicao_metereologica", pd.Series("", index=acidentes.index)
    ).fillna("").astype(str)
    chuva = clima.isin(["Chuva", "Garoa/Chuvisco"]).to_numpy()
    baixa_visibilidade = clima.isin(
        ["Nevoeiro/Neblina", "Vento", "Granizo", "Neve"]
    ).to_numpy()
    ceu_claro = clima.isin(["Céu Claro", "Sol"]).to_numpy()
    pesos *= np.where(chuva, peso_chuva, 1.0)
    pesos *= np.where(baixa_visibilidade, peso_baixa_visibilidade, 1.0)
    pesos *= np.where(ceu_claro, peso_ceu_claro, 1.0)

    fase_dia = acidentes.get(
        "fase_dia", pd.Series("", index=acidentes.index)
    ).fillna("").astype(str)
    pouca_luz = fase_dia.isin(["Amanhecer", "Anoitecer", "Plena Noite"]).to_numpy()
    pesos *= np.where(pouca_luz, peso_periodo_noturno, 1.0)
    return pesos.astype(float)


def distancias_ate_rede(acidentes, unidades, bloco=512):
    """Devolve a distância em linha reta de cada ocorrência à unidade mais próxima."""
    demanda = _coordenadas_validas(acidentes)
    rede = _coordenadas_validas(unidades)
    if demanda.empty:
        raise ValueError("Não há ocorrências com coordenadas válidas.")
    if rede.empty:
        raise ValueError("Não há unidades de saúde com coordenadas válidas.")

    lat = demanda["latitude"].to_numpy(dtype=float)
    lon = demanda["longitude"].to_numpy(dtype=float)
    lat_rede = rede["latitude"].to_numpy(dtype=float)
    lon_rede = rede["longitude"].to_numpy(dtype=float)
    resultado = np.empty(len(demanda), dtype=float)
    for inicio in range(0, len(demanda), bloco):
        fim = min(inicio + bloco, len(demanda))
        distancias = haversine_km(
            lat[inicio:fim, None],
            lon[inicio:fim, None],
            lat_rede[None, :],
            lon_rede[None, :],
        )
        resultado[inicio:fim] = distancias.min(axis=1)
    return demanda, resultado


def planejar_unidades(
    acidentes,
    unidades,
    quantidade,
    peso_morte=5.0,
    peso_ferido_grave=2.0,
    peso_ferido_leve=0.5,
    peso_chuva=1.5,
    peso_baixa_visibilidade=1.3,
    peso_periodo_noturno=1.2,
    peso_ceu_claro=1.0,
    bloco_candidatos=96,
):
    """Seleciona locais observados que mais reduzem a distância ponderada à rede atual.

    A busca gulosa limita candidatos a coordenadas registradas de acidentes. Cada novo
    ponto é escolhido pela redução marginal na soma ponderada das distâncias geodésicas.
    """
    demanda, distancias_antes = distancias_ate_rede(acidentes, unidades)
    if quantidade < 1:
        raise ValueError("A quantidade de unidades precisa ser maior que zero.")

    pesos = calcular_pesos(
        demanda,
        peso_morte=peso_morte,
        peso_ferido_grave=peso_ferido_grave,
        peso_ferido_leve=peso_ferido_leve,
        peso_chuva=peso_chuva,
        peso_baixa_visibilidade=peso_baixa_visibilidade,
        peso_periodo_noturno=peso_periodo_noturno,
        peso_ceu_claro=peso_ceu_claro,
    )
    if not np.isfinite(pesos).all() or (pesos < 0).any() or pesos.sum() <= 0:
        raise ValueError("Os pesos de prioridade precisam produzir valores válidos.")

    candidatos = demanda.drop_duplicates(
        subset=["latitude", "longitude"], keep="first"
    ).reset_index(drop=True)
    rede = _coordenadas_validas(unidades)
    lat_demanda = demanda["latitude"].to_numpy(dtype=float)
    lon_demanda = demanda["longitude"].to_numpy(dtype=float)
    lat_candidatos = candidatos["latitude"].to_numpy(dtype=float)
    lon_candidatos = candidatos["longitude"].to_numpy(dtype=float)
    lat_rede = rede["latitude"].to_numpy(dtype=float)
    lon_rede = rede["longitude"].to_numpy(dtype=float)

    distancia_atual = distancias_antes.copy()
    disponiveis = np.ones(len(candidatos), dtype=bool)
    escolhidos = []
    soma_pesos = pesos.sum()

    for ordem in range(1, min(int(quantidade), len(candidatos)) + 1):
        melhor_indice = None
        melhor_ganho = 0.0

        for inicio in range(0, len(candidatos), bloco_candidatos):
            fim = min(inicio + bloco_candidatos, len(candidatos))
            indices_bloco = np.flatnonzero(disponiveis[inicio:fim]) + inicio
            if not len(indices_bloco):
                continue
            distancias = haversine_km(
                lat_demanda[None, :],
                lon_demanda[None, :],
                lat_candidatos[indices_bloco, None],
                lon_candidatos[indices_bloco, None],
            )
            ganhos = np.maximum(distancia_atual[None, :] - distancias, 0) @ pesos
            posicao = int(np.argmax(ganhos))
            if ganhos[posicao] > melhor_ganho:
                melhor_ganho = float(ganhos[posicao])
                melhor_indice = int(indices_bloco[posicao])

        if melhor_indice is None:
            break

        lat_local = lat_candidatos[melhor_indice]
        lon_local = lon_candidatos[melhor_indice]
        nova_distancia = haversine_km(
            lat_demanda, lon_demanda, lat_local, lon_local
        )
        reducao = np.maximum(distancia_atual - nova_distancia, 0)
        registro = candidatos.iloc[melhor_indice]
        sugestao = registro.to_dict()
        sugestao.update(
            {
                "ordem": ordem,
                "distancia_rede_atual_km": float(
                    haversine_km(
                        lat_local,
                        lon_local,
                        lat_rede,
                        lon_rede,
                    ).min()
                ),
                "reducao_ponderada_media_km": float(np.dot(reducao, pesos) / soma_pesos),
            }
        )
        escolhidos.append(sugestao)
        disponiveis[melhor_indice] = False
        distancia_atual = np.minimum(distancia_atual, nova_distancia)

    return ResultadoPlanejamento(
        sugestoes=pd.DataFrame(escolhidos),
        demanda=demanda,
        pesos=pesos,
        distancias_antes_km=distancias_antes,
        distancias_depois_km=distancia_atual,
    )
