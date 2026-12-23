# O que os números dizem sobre o futebol

Site para o torcedor: https://felipesoares-dados.github.io

A pessoa escolhe onde pesquisar, e cada parte só mostra o que é dela:

| Parte | O que dá para pesquisar | Fonte |
|---|---|---|
| Cruzeiro | Jogadores que entraram em campo em jogos oficiais de 2024 a 2026, e assuntos | API-Football, ogol |
| Copa de 2022 | Jogadores que entraram em campo e as 32 seleções | StatsBomb Open Data |
| Base e Copinha | Clubes na Copinha de 2017 a 2023, sem nome de garoto, e assuntos | ogol |
| Outras ligas | Três perguntas respondidas, sem pesquisa por nome | API-Football, StatsBomb Open Data |

## Arquivos
- `respostas.py`: as partes do site e as perguntas, em linguagem simples.
- `fichas.py`: calcula `fichas.json` (totais por jogador, seleção e clube) com os dados locais dos projetos.
- `modelo.html`: visual e busca.
- `gerar.py`: junta tudo em `index.html`.

Para mudar um texto: editar `respostas.py` e rodar `python -X utf8 gerar.py`.
