# Correção de leitura do planejamento — 03/12/2026

Causa do 503: o coletor grava planejamento/atual em estados_operacionais após a otimização de armazenamento. A API consultava somente versoes. O registro histórico havia sido removido pela retenção, conforme o modelo novo, e a leitura retornava Documento ausente.

Correção: leitura somente leitura que prioriza estados_operacionais e mantém fallback para versoes quando a tabela ou registro atual não existe. Documento atual inválido não é mascarado por histórico antigo. As validações de formato da página permanecem.

Sete testes passaram: formato novo, formato antigo, precedência do atual, tabela operacional vazia, ausência, versão inválida e JSON incompatível. Nenhuma escrita na leitura. Publicação somente de conteudo.py (alteração da chamada de planejamento) e leitura_operacional.py; demais alterações locais de conteudo.py preservadas e não publicadas.

Verificação oficial: /api/v1/planning voltou a HTTP 200 com oito clãs, quatro guerras de Liga, zero pendências e guerra comum notInWar. Coletor executado manualmente apenas para diagnóstico/atualização da consulta; nenhum motor de pontos acionado.
Backup API: /opt/winning-wars-api/backups_deploy/20261203T113343Z-planejamento-leitura
Pacote local: ../planejamento_leitura.zip
