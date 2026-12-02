# Layout CWL — 2 de dezembro de 2026

Publicado em /layouts/cwl, acessível pela subaba Layout CWL de Layouts de guerra.

## Comportamento
- Publicação administrativa em lote na aba Layouts, Tipo=CWL, CV18/CV19; imagens pelo fluxo Cloudinary existente.
- Lista suspensa com nome e tag das vilas CV18/CV19 atuais do clã #YVLGUJQY, consultada na Supercell e armazenada em cache por 120 segundos.
- Escolha pública sem login, conforme solicitação expressa. A tag é declarada: não autentica a pessoa. Não há confirmação de instalação no jogo.
- Cada edição usa o mês civil de São Paulo (AAAA-MM), independente da temporada de pontuação. Uma base por vila e uma vila por base. Troca atômica exige o identificador da reserva anterior.
- Concorrência protegida por BEGIN IMMEDIATE e duas restrições UNIQUE. Idempotência pelo pedido UUID. URLs em idiomas diferentes são normalizadas pelo identificador oficial do layout.
- Liberação exige sessão administrativa, motivo e identificador atual da reserva. Base reservada não pode ser excluída antes da liberação.
- Reservas anteriores e eventos auditados permanecem no banco; cada mês começa sem escolhas herdadas.
- Interface consulta novamente a cada 30 segundos enquanto visível, além do botão Atualizar escolhas.

## Armazenamento e rotas
Banco: /opt/winning-wars-api/dados_consulta/layouts_cwl.sqlite3 (incluir nos backups operacionais junto a mural.sqlite3 e historico.sqlite3). Não contém pontos nem senhas.
GET /v1/cwl/layouts: público; lista de membros, layouts e reservas atuais, no-store.
POST /v1/cwl/reserve: público, JSON, origem HTTPS oficial exigida, limite de frequência por IP. Histórico identifica autor como declaracao_publica, não como jogador autenticado.
POST /v1/admin/cwl/release: administrador autenticado.
Nginx: rota exata /api/v1/cwl/reserve com POST, HTTPS e corpo máximo 8k; cwl/release acrescentado à lista de escritas administrativas.

## Validação e publicação
26 testes passaram (reservas, concorrência, troca, repetição, exclusão protegida, liberação antiga, membros inválidos, rotas, publicação e regressão de layouts).
Build TypeScript/Vite concluído. Produção: 21 membros, 0 layouts CWL e 0 reservas na publicação; rota pública 200, corpo inválido 422 e liberação sem login 401. Não foram criadas reservas reais de teste.
Renderização visual final no navegador não foi conferida nesta sessão.
Backup API: /opt/winning-wars-api/backups_deploy/20261202T185946Z-cwl
Backup nginx: /home/opc/backups_web/20261202T190001Z-nginx-cwl.conf
Backup interface: /home/opc/backups_web/20261202T190024Z-cwl
Artefatos locais de implantação: ../cwl_oficial.zip, ../deploy_cwl.py, ../configurar_cwl_nginx.py.

Rollback: restaurar arquivos dos backups correspondentes; manter o banco de reservas para preservar eventos posteriores. Reiniciar somente winning-wars-api.service ao restaurar a API. Validar nginx -t antes de recarregar a configuração.
