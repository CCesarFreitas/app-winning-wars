# Sequência de vitórias — 03/12/2026

Publicado no planejamento, nos cartões dos oito clãs e no perfil do adversário selecionado.
Campos oficiais: warWinStreak e warWins do perfil /clans/{tag}. Identificados na interface como guerras comuns, fora da CWL; não são contagem das rodadas da Liga.
Endpoint: GET /v1/planning/clan-stats. Tags derivadas exclusivamente do planejamento armazenado, máximo dez (grupo e guerra comum). Consultas paralelas limitadas a quatro, cache em memória por 15 minutos; falhas aguardam um minuto para nova tentativa. Página consulta novamente em quatro segundos enquanto pendente, depois a cada cinco minutos. Resposta do planejamento não espera consultas externas.
Ausente, inválido ou falha: Não disponível; zero preservado como zero. Exibe horário da consulta em Brasília.

Cinco testes passaram (projeção, ausência, zero, falha, cache/renovação e seleção dos clãs). Build TypeScript/Vite passou. Verificação oficial: oito perfis disponíveis, Winning Wars com sequência 82 e total de vitórias 388; planejamento HTTP 200 preservado. Nenhuma pontuação ou reserva alterada.
Backups: /opt/winning-wars-api/backups_deploy/20261203T114521Z-sequencia-clas e /home/opc/backups_web/20261203T114532Z-sequencia-clas.
Pacote local: ../sequencia_clas.zip; implantação: ../deploy_sequencia_clas.py.
