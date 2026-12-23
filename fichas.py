r"""Monta fichas.json: o que dá para pesquisar por nome em cada parte do site. Uso: python -X utf8 fichas.py

Lê os dados tratados dos projetos vizinhos e guarda só totais por jogador, seleção ou clube.
  cruzeiro: quem entrou em campo em jogo oficial de 2024 a 2026 (lances e escalações da API-Football)
  copa:     quem entrou em campo na Copa de 2022, e as 32 seleções (StatsBomb Open Data)
  base:     clubes da Copinha, sem nome de garoto (ogol)
"""
import json
import re
import unicodedata
from pathlib import Path

import pandas as pd

AQUI = Path(__file__).resolve().parent
API = AQUI.parent / "Contratacoes_Cruzeiro" / "dados" / "tratados" / "boavista_api"
SB = AQUI.parent / "StatsBomb_Open_Data" / "dados" / "consumo"
COPINHA = AQUI.parent / "Base_Copinha" / "dados" / "tratados"
CRUZEIRO, ANOS = 135, (2024, 2025, 2026)
COMP = {71: "Série A", 73: "Copa do Brasil", 629: "Mineiro", 11: "Sul-Americana", 13: "Libertadores"}
MESMO = {414662: 414405}                                                # Keny Arroyo aparece com dois códigos
NOMES = {6052: "Álvaro Barreal", 10229: "Cássio", 10089: "Fabrício Bruno", 237179: "Fabrizio Peralta", 6608: "Gabriel Rojas", 2486: "Helibelton Palacios", 16776: "José Cifuentes",
         368096: "João Costa", 13409: "Juan Dinenno", 414405: "Keny Arroyo", 522246: "Kauã Moraes", 507692: "Kauã Prates", 465165: "Kaique Kenji", 297749: "Luciano Rodríguez",
         37161: "Luis Sinisterra", 306178: "Léo Aragão", 69142: "Mateo Gamarra", 51572: "Matías Viña", 439566: "Néiser Villarreal", 360306: "Otávio", 610497: "Rayan Lelis",
         1432: "Yannick Bolasie", 504950: "Zé Lucas", 36312: "Chico da Costa", 465169: "Murilo Rhikman", 25398: "William"}   # código: nome por extenso
APELIDOS = {10174: "gabigol", 309792: "kaiki bruno", 360306: "otávio costa", 25398: "william furtado", 9896: "papagaio"}
APELIDO_CLUBE = {"Atlético Mineiro": "atlético-mg galo", "Atlético Paranaense": "athletico-pr", "Atlético Goianiense": "atlético-go", "América Mineiro": "américa-mg"}
PAIS = {"Argentina": "Argentina", "Australia": "Austrália", "Belgium": "Bélgica", "Brazil": "Brasil", "Cameroon": "Camarões", "Canada": "Canadá", "Costa Rica": "Costa Rica",
        "Croatia": "Croácia", "Denmark": "Dinamarca", "Ecuador": "Equador", "England": "Inglaterra", "France": "França", "Germany": "Alemanha", "Ghana": "Gana", "Iran": "Irã",
        "Japan": "Japão", "Mexico": "México", "Morocco": "Marrocos", "Netherlands": "Holanda", "Poland": "Polônia", "Portugal": "Portugal", "Qatar": "Catar",
        "Saudi Arabia": "Arábia Saudita", "Senegal": "Senegal", "Serbia": "Sérvia", "South Korea": "Coreia do Sul", "Spain": "Espanha", "Switzerland": "Suíça",
        "Tunisia": "Tunísia", "United States": "Estados Unidos", "Uruguay": "Uruguai", "Wales": "País de Gales"}
FASES = ["1ª fase", "2ª fase", "3ª fase", "oitavas de final", "quartas de final", "semifinal", "final"]


def slug(t: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", unicodedata.normalize("NFKD", t).encode("ascii", "ignore").decode().lower()).strip("-")


def com_slug(lista: list[dict]) -> list[dict]:
    vistos = {}
    for x in lista:
        s = slug(x["n"]); vistos[s] = vistos.get(s, 0) + 1
        x["id"] = s if vistos[s] == 1 else f"{s}-{vistos[s]}"
    return lista


def cruzeiro() -> list[dict]:
    p = pd.read_parquet(API / "partidas.parquet")
    p = p[((p.mandante_id == CRUZEIRO) | (p.visitante_id == CRUZEIRO)) & p.temporada.isin(ANOS)]
    casa = p.mandante_id == CRUZEIRO
    p = p.assign(comp=p.liga_id.map(COMP), sofridos=p.gols_v.where(casa, p.gols_m), feitos=p.gols_m.where(casa, p.gols_v))[["fixture_id", "temporada", "comp", "feitos", "sofridos"]]
    assert p.comp.notna().all()
    e = pd.read_parquet(API / "eventos.parquet"); e = e[e.fixture_id.isin(p.fixture_id)].copy()
    s = pd.read_parquet(API / "escalacoes.parquet"); s = s[s.fixture_id.isin(p.fixture_id) & (s.team_id == CRUZEIRO)].copy()
    s["pid"] = s.player_id.fillna(0).astype(int).replace(MESMO)
    s.loc[(s.pid == 631010) & (s.numero == 12), "pid"] = 25398          # 3 jogos do William (camisa 12) estão no código de um xará da base
    s.loc[s.pid == 0, "pid"] = -s[s.pid == 0].player.map(lambda t: 1 + sum(map(ord, t)))   # sem código: um por nome
    for c in ("player_id", "assist_id"):
        e[c] = e[c].fillna(0).astype(int).replace(MESMO)
    sub = e[e.tipo == "subst"]                                          # dos dois times: em 2 jogos a API trocou o time das substituições
    e = e[e.team_id == CRUZEIRO]
    trocou = set(zip(sub.fixture_id, sub.player_id)) | set(zip(sub.fixture_id, sub.assist_id))
    m = pd.read_parquet(API / "jogadores_partida.parquet", columns=["fixture_id", "team_id", "player_id", "player", "games_minutes"])
    m = m[m.fixture_id.isin(p.fixture_id) & (m.team_id == CRUZEIRO) & (m.games_minutes.fillna(0) > 0)]
    m["pid"] = m.player_id.fillna(0).astype(int).replace(MESMO)
    m.loc[m.pid == 0, "pid"] = -m[m.pid == 0].player.map(lambda t: 1 + sum(map(ord, t)))
    atuou = set(zip(m.fixture_id, m.pid))
    s["na_troca"] = [k in trocou for k in zip(s.fixture_id, s.pid)]
    s["atuou"] = [k in atuou for k in zip(s.fixture_id, s.pid)]
    s = s[s.titular | s.na_troca | s.atuou]                             # reserva que está numa troca, ou que tem minutos, entrou em campo
    assert not s.duplicated(["fixture_id", "pid"]).any()
    gol = e[(e.tipo == "Goal") & e.detalhe.isin(["Normal Goal", "Penalty"]) & ~((e.minuto == 120) & e.acrescimo.notna())]
    conta = lambda d, c: d.groupby(["fixture_id", c]).size()
    chave = pd.MultiIndex.from_arrays([s.fixture_id, s.pid])
    s["gols"] = conta(gol, "player_id").reindex(chave).fillna(0).astype(int).values
    s["pen"] = conta(gol[gol.detalhe == "Penalty"], "player_id").reindex(chave).fillna(0).astype(int).values
    s["ast"] = conta(gol, "assist_id").reindex(chave).fillna(0).astype(int).values
    contra = e[(e.tipo == "Goal") & (e.detalhe == "Own Goal")]
    assert s.gols.sum() + len(contra) == p.feitos.sum(), (s.gols.sum(), len(contra), p.feitos.sum())
    s = s.merge(p, on="fixture_id")
    s["sem_sofrer"] = s.titular & ~s.na_troca & (s.sofridos == 0)
    saida = []
    for pid, g in s.groupby("pid"):
        nome = NOMES.get(pid) or max(g.player.value_counts().index[:4], key=lambda t: ("." not in t, g.player.eq(t).sum()))
        anos = [[int(a), len(x), int(x.titular.sum()), int(x.gols.sum()), int(x.pen.sum()), int(x.ast.sum()), int(x.sem_sofrer.sum())] for a, x in g.groupby("temporada")]
        comps = [[int(a), c, len(x), int(x.gols.sum()), int(x.ast.sum())] for (a, c), x in g.groupby(["temporada", "comp"])]
        saida.append({"n": nome, "k": APELIDOS.get(pid, ""), "g": int((g.pos == "G").mean() > .5), "a": anos, "c": comps, "_pid": pid,
                      "_nomes": g.player.unique().tolist()})
    return com_slug(sorted(saida, key=lambda x: slug(x["n"])))


def copa() -> tuple[list[dict], list[dict]]:
    e = pd.read_parquet(SB / "eventos" / "43_106.parquet")
    m = pd.read_parquet(SB / "jogador_partida.parquet", filters=[("competition_id", "==", 43), ("season_id", "==", 106)])
    m = m[m.minutos > 0]
    d = e[e.player_id.notna() & (e.period < 5)]                         # sem a disputa de pênaltis
    n = lambda q: d[q].groupby("player_id").size()
    t, chute = d.type_name, d.type_name == "Shot"
    v = lambda c: d[c].astype("boolean").fillna(False)
    conta = {"gols": n(chute & (d.shot_outcome_name == "Goal")), "pen": n(chute & (d.shot_outcome_name == "Goal") & (d.shot_type_name == "Penalty")),
             "ast": n((t == "Pass") & v("pass_goal_assist")), "chutes": n(chute), "passes_chute": n((t == "Pass") & (v("pass_shot_assist") | v("pass_goal_assist"))),
             "dribles": n((t == "Dribble") & (d.dribble_outcome_name == "Complete")),
             "roubadas": n(((t == "Duel") & (d.duel_type_name == "Tackle") & d.duel_outcome_name.isin(["Won", "Success", "Success In Play", "Success Out"]))
                           | ((t == "Interception") & d.interception_outcome_name.isin(["Won", "Success", "Success In Play", "Success Out"]))),
             "defesas": n((t == "Goal Keeper") & d.goalkeeper_type_name.isin(["Shot Saved", "Penalty Saved", "Shot Saved to Post", "Penalty Saved to Post"]))}
    info = d.groupby("player_id").agg(ap=("jogador_apelido", "first"), nome=("player_name", "first"), time=("team_name", "first"), gk=("position_name", lambda s: (s == "Goalkeeper").mean() > .5))
    j = m.groupby("player_id").agg(jogos=("match_id", "nunique"), minutos=("minutos", "sum")).join(info, how="left").join(pd.DataFrame(conta)).fillna({k: 0 for k in conta})
    quem = m.groupby("player_id").agg(ap2=("player_nickname", "first"), nome2=("player_name", "first"), tid=("team_id", "first"))
    times = d.groupby("team_id").team_name.first()                      # quem entrou no fim e não tocou na bola também conta
    j = j.join(quem); j["time"] = j.time.astype(object).where(j.time.notna(), j.tid.map(times)); j["ap"] = j.ap.astype(object).where(j.nome.notna(), j.ap2)
    j["nome"] = j.nome.astype(object).where(j.nome.notna(), j.nome2); j["gk"] = j.gk.fillna(False).astype(bool); assert j[["nome", "time"]].notna().all().all()
    jog = [{"n": r.ap if isinstance(r.ap, str) and r.ap.strip() else r.nome, "k": r.nome, "t": PAIS[r.time], "g": int(r.gk),
            "v": [int(r.jogos), *[int(getattr(r, c)) for c in conta]]} for r in j.itertuples()]
    jog = com_slug(sorted(jog, key=lambda x: slug(x["n"])))
    g = d[(chute & (d.shot_outcome_name == "Goal")) | (t == "Own Goal For")]
    todos = e[e.period < 5]
    gols = todos[((todos.type_name == "Shot") & (todos.shot_outcome_name == "Goal")) | (todos.type_name == "Own Goal For")]
    jogos = e.groupby("team_name").match_id.nunique()
    sofridos = gols.assign(contra=[a for a in gols.adversario]).groupby("contra").size()
    feitos = gols.groupby("team_name").size()
    sel = [{"n": PAIS[k], "v": [int(jogos[k]), int(feitos.get(k, 0)), int(sofridos.get(k, 0))]} for k in jogos.index]
    print("gols na Copa:", int(feitos.sum()), int(sofridos.sum()))
    return jog, com_slug(sorted(sel, key=lambda x: slug(x["n"])))


def base() -> list[dict]:
    d = pd.read_parquet(COPINHA / "copinha_ampliada_jogadores.parquet")
    q = pd.read_parquet(COPINHA / "copinha_ampliada_participacoes.parquet"); q = q[q.ano.between(2017, 2023)]
    d = d[d.tem_perfil & d.ultima_copinha.between(2017, 2023)]
    fora = q.groupby("time").agg(ed=("ano", "nunique"), fase=("fase_maxima", "max"))
    r = d.groupby("time_copinha").agg(n=("link", "nunique"), longe=("chegou_longe_3t", "sum")).join(fora)
    print("base:", len(r), "clubes |", int(r.n.sum()), "garotos |", int(r.longe.sum()), "longe | sem fase", r.fase.isna().sum())
    return com_slug([{"n": k, "k": APELIDO_CLUBE.get(k, ""), "v": [int(x.ed), FASES[int(x.fase)], int(x.n), int(x.longe)]} for k, x in r.sort_index(key=lambda s: s.map(slug)).iterrows()])


if __name__ == "__main__":
    c = cruzeiro(); j, s = copa(); b = base()
    for x in c:
        print(x["n"], "| goleiro" if x["g"] else "|", x["a"], "|", x["_nomes"] if len(x["_nomes"]) > 1 else "")
        x.pop("_nomes"); x.pop("_pid")
    (AQUI / "fichas.json").write_text(json.dumps({"cruzeiro": c, "copa": j, "selecoes": s, "base": b}, ensure_ascii=False, separators=(",", ":")), encoding="utf-8", newline="\n")
    print(len(c), len(j), len(s), len(b), (AQUI / "fichas.json").stat().st_size // 1024, "KB")
