# ADR.md
ADR-001
Título: Utilização de DuckDB como camada Silver e Gold
 
Status:
Aceito
 
Contexto:
Necessidade de banco analítico embarcado.
 
Decisão:
DuckDB será utilizado...
 
Consequências:
- Sem necessidade de servidor.
- Excelente desempenho analítico.
- Fácil integração com Parquet.
 
---
 
ADR-002
Título: Critérios de detecção de anomalia estatística em despesas
 
Status:
Aceito
(Nota 08/10/2026, ADR-062: esclarecimento — passam a existir dois
Isolation Forests. O de despesas (contamination = 0.05, threshold
< -0.1, nível despesa) permanece inalterado; o de risco (nível
parlamentar, score contínuo, sem threshold) é novo e não usa a
`expense_anomaly` como entrada.)
(Nota 21/10/2026, ADR-064 item 6: o experimento de piso de ruído
revelou que o `expense_anomaly_score` (`a_p`) é a fonte dominante de
variância nos pesos CRITIC — p95 do desvio = 7,0e-3 sob perturbações
benignas (embaralhamento de linhas, troca de `random_state` do IF,
remoção de 312 despesas / 0,032%), com a seed de produção (42)
mantida. Magnitude igual à da anomalia de 16/10, indistinguível de
ruído de cálculo sem controle adicional. Causa medida: além da
`random_state`, o `Isolation Forest` de despesas usa
`max_samples='auto'` — subamostra interna de 256 linhas sorteada por
posição — tornando o `a_p` sensível à ordem das linhas e a `n` mesmo
com a seed fixa.

Decisão de estabilização (pré-condição de ativação, domínio ADR-002;
não altera os 6 critérios, `contamination=0.05` nem o threshold
`-0.1`, mas altera os flags de saída e portanto exige recalibração —
MINOR do ADR-064, item 7 —; `gold.risk_scores` anteriores à fixação
não são comparáveis no componente A, e a comparação 0.2 × novo
(ADR-029) usa o retrato pós-fixação):
A. `random_state` do IF de despesas deixa de ser default embutido no
   código e passa a parâmetro versionado em `config/analytics.yaml`
   (namespace `analytics.anomalias`, lido via `pipeline.config`,
   ADR-008), com `config_sha256` no manifesto (ADR-064, itens 2d–2e).
   Valor inicial: 42. Mudança exige novo ADR.
B. Subamostra de treino do IF determinística por conteúdo, não por
   posição, nesta hierarquia: (i) pré-condição universal — ordem
   canônica das linhas antes do fit (chave estável de deduplicação,
   ex.: `id_despesa` quando estável entre loads); (ii) solução
   primária — `max_samples` explícito `None` no modelo (treino em
   todas as linhas, sem subamostra); (iii) apenas se
   `analytics.anomalias.sample_frac < 1.0` for deliberadamente
   ativado, subamostra por hash determinístico de `id_despesa`,
   nunca por índice de posição. A subamostra efetiva, quando
   existir, integra o `data_fingerprint` via `config_sha256`
   (ADR-064, item 2e).
C. Com A + B, `fact_despesa → expense_outliers → a_p` não tem outra
   fonte de estocasticidade conhecida: embaralhar linhas ou trocar a
   seed passa a produzir desvio ~0 (só ponto flutuante).
D. Verificação antes da comparação de ranking 0.2 × novo (ADR-029):
   repetir o experimento de piso com A–C fixados. As perturbações (i)
   e (ii) têm que colapsar para ~0 (desvio > 1e-9 indica caminho
   estocástico remanescente — investigar antes de prosseguir); (iii)
   permanece como piso legítimo de sensibilidade a mudança de dado e
   continua ancorando `τ_w` ≥ 2 × p95(iii) ≈ 1,4e-2.)

(Nota de status 21/10/2026, ADR-065 aceito na Sprint 29, Onda 3: este
texto não é reescrito; os itens B(ii), C e D(ii) são emendados pelas
medições do ADR-065 (Contexto) — `max_samples=None` é rejeitado pelo
scikit-learn, a troca de seed não colapsa para ~0 enquanto o modelo é
retreinado (o colapso exigido em D(ii) só ocorre com o modelo
congelado) e a ordem de B(i) passa a ser a ordenação por valor do
vetor de treino, supersede a chave `id_despesa` e mantém a substância
de ordem canônica. D(iii) mantém a fórmula com o valor re-medido em
A2/A3 do ADR-065 (sob modelo congelado, p95(iii) ≤ 1e-3 → âncora
≈ 2e-3, `τ_w` ≤ 5e-3). Itens A, B(iii) e D(i) permanecem.)

Contexto:
PROJECT_CONTEXT.md §10 já define 6 critérios (Z-score > 2.5,
Isolation Forest score < -0.1, fornecedor com <3 clientes, empresa
nova, valores idênticos repetidos, despesa em dia sem sessão),
exigindo ≥2 critérios simultâneos. Faltava formalizar por que
contamination=0.05 e threshold de score (-0.1) coexistem no
Isolation Forest sem serem redundantes.
 
Decisão:
Manter os 6 critérios como definidos em PROJECT_CONTEXT.md §10.
contamination=0.05 é hiperparâmetro de treino (calibra a proporção
esperada de outliers no dataset de treino). O threshold de score
(-0.1) é regra de decisão aplicada em inferência sobre novas
despesas, sem necessidade de retreinar o modelo. Os dois parâmetros
atuam em momentos distintos do ciclo de vida do modelo e não são
redundantes.
 
Consequências:
- Nenhuma mudança de comportamento nos critérios existentes.
- O parâmetro de contaminação não deve ser reajustado sem novo ADR,
  pois isso alteraria implicitamente a calibração do threshold.
- Documentar essa distinção em `docs/data/data_dictionary.md`.
 
---
 
ADR-003
Título: Fórmula do Risk Index composto

Status:
Superseded by ADR-062
(Nota 08/10/2026: fórmula de pesos uniformes substituída pelo
ADR-062. Vigência operacional: os pesos 0.2 seguem em produção até a
ativação do `model_version` 1 — Sprint 29, Onda 3, condicionada aos
critérios do ADR-029.)
 
Contexto:
PROJECT_CONTEXT.md §8 e §9 referenciam "risk_index" como média
ponderada de 5 scores, mas os pesos nunca haviam sido definidos.
 
Decisão:
Pesos uniformes (0.2 cada) como baseline da Sprint 0B, com
normalização Min-Max de cada score para [0,1] antes da ponderação:
 
risk_index = 0.2 * norm(supplier_concentration_score)
           + 0.2 * norm(political_exposure_score)
           + 0.2 * norm(supplier_dependency_score)
           + 0.2 * norm(expense_anomaly_score)
           + 0.2 * norm(network_influence_score)
 
Pesos definitivos serão revisados na Sprint 5 com base em validação
empírica e/ou feedback da persona Analista de Controle.
 
Consequências:
- risk_index calculável desde já, sem bloquear a Sprint 5.
- Pesos uniformes são baseline explícito, não definitivo.
- Exige função de normalização documentada na Feature Store.
 
---
 
ADR-004
Título: Estratégia de pseudonimização de CPF de fornecedores PF
 
Status:
Aceito — substitui a redação de PROJECT_CONTEXT.md §17. A camada de
aplicação foi refinada pelo ADR-033 (Sprint 6.5): o hash é aplicado na
Silver, e a Bronze mantém o CPF bruto equivalente-público sob acesso
restrito.
 
Contexto:
PROJECT_CONTEXT.md §17 definia "hash SHA-256 com salt fixo" para
CPFs de fornecedores PF. Salt fixo reutilizado em todos os registros
é vulnerável a força bruta/rainbow table, dado que o espaço de CPFs
válidos é finito e computável.
 
Decisão:
Adotar HMAC-SHA256 com chave secreta (gerenciada via GitHub Secrets
/ .env, nunca hardcoded), em substituição ao salt fixo. Nenhum CPF em
texto claro é persistido nas camadas consumíveis (Silver/Gold/API) —
hash aplicado na Silver (ADR-033 refina a camada: Bronze mantém o
dado bruto equivalente-público sob acesso restrito, sem hash).
 
Consequências:
- Requer atualização de PROJECT_CONTEXT.md §17.
- Requer plano de rotação de chave (ex: anual) com re-hash de dados
  históricos quando a chave for rotacionada.
- Requer gestão adequada de secret (fora do repositório, fora do
  Parquet/DuckDB).
- Join determinístico entre fornecedor PF e despesas continua
  possível, pois HMAC com a mesma chave é determinístico.

---

ADR-005
Título: Organização da documentação e dos artefatos de governança

Status:
Aceito

Contexto:
Os artefatos de referência e documentos auxiliares estavam todos na
raiz do repositório, reduzindo a legibilidade da estrutura inicial.

Decisão:
Manter na raiz apenas `README.md`, `PROJECT_CONTEXT.md`, `ADR.md`,
`BACKLOG.md` e, quando criado, `CHANGELOG.md`. Mover documentos de
apoio para `docs/`, agrupados por domínio (`architecture`, `data`,
`engineering` e `governance`). Mover configurações operacionais de
infraestrutura para `infra/`.

Consequências:
- A raiz passa a expor apenas os documentos de entrada e governança.
- Referências internas devem usar os novos caminhos.
- Conteúdo preexistente em `docs/` é preservado; a organização não
  altera sua semântica.

---

ADR-006
Título: Stack tecnológica e gestão de dependências

Status:
Aceito

Contexto:
Durante a Sprint 0B, a stack tecnológica (PROJECT_CONTEXT.md §4) foi
revisada formalmente. Constatou-se que:
- `pyproject.toml` não declarava dependências — os Dockerfiles
  instalavam pacotes soltos sem versão fixa, e `pip install -e .` não
  trazia pacote algum por falta de `[project.dependencies]`.
- dbt Core estava listado na stack sem implementação. A alternativa
  de removê-lo (substituindo por SQL puro DuckDB) foi avaliada:
  - Prós: menos uma ferramenta para aprender/manter, setup mais simples.
  - Contras: RF-07 exige lineage e data dictionary automáticos, que
    `dbt docs generate` entrega nativamente — remover dbt significaria
    reimplementar essa funcionalidade manualmente.
- Não havia separação entre dependências base, por serviço (API,
  pipeline, dashboard) e de desenvolvimento.

Decisão:
1. Manter dbt Core na stack. O lineage automático e a documentação
   gerada por `dbt docs` justificam o custo de aprendizado, dado que
   RF-07 exige esses entregáveis.
2. Adotar `[project.dependencies]` para pacotes comuns a todos os
   serviços (pydantic, structlog, tenacity, httpx, pandas, numpy,
   pyyaml, python-dotenv) e `[project.optional-dependencies]` para
   grupos por serviço: `api`, `pipeline`, `dashboard`, `analytics`,
   `dev` — cada Dockerfile instala apenas seu grupo.
3. Fixar versões mínimas de todos os pacotes (ex: FastAPI >=0.110,
   Streamlit >=1.35, Airflow ==2.9.3, DuckDB >=1.0, dbt-core >=1.7,
   scikit-learn >=1.4, NetworkX >=3.2).

Consequências:
- Dependências centralizadas e versionadas — mesmo pacote com mesma
  versão em todos os ambientes.
- Dockerfiles mais simples: um `pip install -e ".[grupo]"` substitui
  múltiplos `pip install` soltos.
- dbt exige `profiles.yml` e `dbt_project.yml` a serem criados na
  Sprint 4 — custo de setup postergado, não eliminado.
- Qualquer nova dependência deve ser adicionada ao grupo opcional
  correspondente, não diretamente no Dockerfile.

Addendum (2026-09-05) — exceção pontual à regra de versão mínima:
- `streamlit` passa de `>=1.35.0` para pin exato `==1.62.0` (grupos
  `dashboard` e `dev-dashboard` em `pyproject.toml`).
- Motivo: o deploy reconstrói a imagem do dashboard a cada merge no
  `main`; sem teto de versão, qualquer rebuild pode puxar um
  Streamlit novo, cujos chunks JS têm hashes diferentes. Clientes
  com a página antiga aberta (típico no mobile) recebem então
  `Failed to fetch dynamically imported module` até hard refresh.
  O pin mantém os hashes estáveis entre rebuilds.
- Escopo restrito ao Streamlit; os demais pacotes seguem a regra de
  versão mínima. Reavaliar o pin ao planejar upgrade do Streamlit.

---

ADR-007
Título: Arquitetura de containers e deploy

Status:
Aceito
(Nota 25/11/2026, ADR-067 aceito no hotfix/nginx-cert-reload: a
ativação do certificado renovado no nginx passa a ser definida por este
ADR — reload condicional por hash de `fullchain.pem` + `privkey.pem`,
com `nginx -t` antes do reload. O texto original não é reescrito.)

Contexto:
O projeto precisa de uma estratégia de containerização e deploy que
suporte o ciclo de desenvolvimento local e a implantação em infraestrutura
gratuita (Oracle Cloud Always Free + Streamlit Community Cloud). Durante
a Sprint 0B, os seguintes requisitos emergiram:
- Serviços de pipeline (Airflow webserver + scheduler + PostgreSQL) não
  precisam rodar 24/7 — apenas durante a execução do pipeline diário.
- API e dashboard precisam estar sempre disponíveis.
- Um reverse proxy é necessário para rotear `/api/*` → FastAPI,
  `/` → Streamlit, `/minio/` → MinIO Console.
- O deploy deve ser reproduzível via Docker Compose, sem dependência
  de serviço cloud proprietário.

Decisão:
1. Docker Compose multi-serviço com três perfis:
   - Perfil padrão (default): nginx, api, dashboard, minio — serviços
     core sempre ativos.
   - Perfil `pipeline`: postgres, airflow-webserver, airflow-scheduler
     — ativado apenas durante execução do pipeline (`docker compose
     --profile pipeline up`).
2. Nginx como reverse proxy único na porta 80, roteando:
   - `/api/` e `/docs` → FastAPI (porta 8000)
   - `/` (raiz) → Streamlit (porta 8501)
   - `/minio/` → MinIO Console (porta 9001)
3. Cada serviço tem seu próprio Dockerfile multi-estágio (quando
   aplicável) na raiz do módulo correspondente (`api/Dockerfile`,
   `pipeline/Dockerfile`, `dashboard/Dockerfile`, `nginx/Dockerfile`).
4. Deploy em duas camadas gratuitas:
   - Oracle Cloud A1.Flex (2 OCPU, 12GB): Docker Compose com todos os
     serviços (API + pipeline batch).
   - Streamlit Community Cloud: apenas o dashboard, consumindo a API
     remota.
5. MinIO como storage local em Docker, não como serviço externo —
   dados transitam dentro da rede Docker, sem expor MinIO
   publicamente.

Consequências:
- Perfil `pipeline` reduz consumo de recursos em 99% do tempo (três
  containers a menos ociosos).
- Nginx adiciona um ponto único de configuração de rede — qualquer
  novo serviço exige atualização do `default.conf`.
- Streamlit Community Cloud não consegue rodar o pipeline completo —
  apenas o dashboard. Pipeline sempre executa na Oracle Cloud.
- Para desenvolvimento local, `docker compose up` sobe toda a stack
  sem necessidade de Oracle Cloud.

> **Nota de reconciliação (26/08/2026 — Revisor Técnico/Documentador):**
> o item 4 desta decisão (dashboard no Streamlit Community Cloud) nunca
> foi implementado. Da Sprint 0B até a Sprint 10, o dashboard sempre
> rodou no mesmo Docker Compose da VPS Oracle, junto com API/nginx/MinIO
> — nunca houve deploy separado. O ADR-036 (Sprint 10) formaliza o
> estado real: dashboard em `/app/` atrás do mesmo Nginx, sem camada
> Streamlit Community Cloud. Mantido aqui como registro histórico da
> intenção original em Sprint 0B; a decisão vigente de deploy é
> ADR-007 (itens 1–3, 5) + ADR-036.

---

ADR-008
Título: Estratégia de configuração externa

Status:
Aceito

Contexto:
O RNF de manutenibilidade (PROJECT_CONTEXT.md §1.3) exige "zero
hardcode — configuração externa via `config/*.yaml`/`.env`". Durante
a Sprint 0B, foi identificado que:
- Os arquivos `config/sources.yaml` e `config/pipeline.yaml` existiam
  vazios (apenas comentários), sem schema definido.
- O `.env.example` continha 5 variáveis, mas não havia validação de
  tipos ou valores obrigatórios.
- Cada Dockerfile passava variáveis de ambiente manualmente via
  `environment:` no `docker-compose.yml`, sem camada de validação.
- Módulos Python futuros precisarão carregar config de forma
  consistente — cada desenvolvedor implementar seu próprio loader
  geraria divergência.

Decisão:
1. Adotar `pydantic-settings` como camada única de configuração — um
   `Settings` class por domínio carrega de `.env` + variáveis de
   ambiente com validação de tipo.
2. Manter `config/*.yaml` para configuração estática e versionada
   (fontes de dados, parâmetros de pipeline, thresholds analíticos),
   carregados via `pyyaml` com schema Pydantic.
3. `.env` exclusivamente para segredos e variáveis de ambiente locais
   (CPF_HMAC_SECRET_KEY, MINIO_ROOT_PASSWORD, DUCKDB_DATABASE_PATH,
   LOG_LEVEL) — nunca versionado.
4. Criar `pipeline/config.py` como o loader centralizado que unifica
   `.env` + `config/*.yaml` e expõe objetos `Settings` tipados para
   todos os módulos.

Consequências:
- Toda configuração nova deve ser adicionada primeiro a uma class
  `Settings` — sem isso, a config não é carregada. Isso força o
  registro explícito de cada parâmetro.
- `config/pipeline.yaml` e `config/sources.yaml` devem ser
  preenchidos com valores reais antes do início da Sprint 2.
- `pipeline/config.py` é dependência de todos os módulos — qualquer
  refatoração futura deve preservar sua interface.
- Segredos continuam fora do repositório (`.env` no `.gitignore`).

---

ADR-009
Título: Estratégia de ingestão — Batch/Lambda simplificado (streaming descartado)

Status:
Aceito

Contexto:
O projeto consome dados de três fontes federais: Câmara dos Deputados
(API REST), Senado Federal (CSV anual CEAPS) e Portal da Transparência
CGU (API REST com chave). Durante a Sprint 0B, a exploração empírica
das três fontes confirmou que:

- Câmara: API REST com paginação, dados atualizados em batch pela
  própria fonte (não há endpoint de eventos/streaming). Ideal para
  ingestão incremental diária via watermark por `dataDocumento`.
- Senado: dados publicados como CSV anual estático
  (`despesa_ceaps_{ano}.csv`). Não há como consumir em "tempo real" —
  a própria natureza do dado é batch. Requer download completo do
  arquivo e parse (ISO-8859-1, decimal com vírgula, datas DD/MM/AAAA).
- CGU: API REST com autenticação via chave (`chave-api-dados`) e rate
  limit documentado no Swagger oficial (400 req/min diurno,
  700 req/min noturno). Também batch —
  consulta por páginas/ano/mês, sem streaming.

Nenhuma das três fontes oferece dados em streaming, e nenhuma persona
do projeto (jornalista, pesquisador, analista de controle) requer
latência sub-diária.

Decisão:
1. Adotar arquitetura batch com ingestão incremental (Lambda
   simplificado, sem camada de velocidade), executada via Airflow DAG
   com schedule `@daily`.
2. Estratégia por fonte:
   - **Câmara**: ingestão incremental via watermark
     (`dataDocumento`), página a página, com retry via `tenacity`.
   - **Senado**: download do CSV anual completo; deduplicação por
     `COD_DOCUMENTO` (já implementado no pipeline de referência do
     OPS). Execução sazonal (após publicação do CSV do mês anterior).
   - **CGU**: ingestão incremental via watermark (`dataLancamento`),
     página a página, com rate limiting respeitando o limite de 400
     req/min.
3. Descartar Kappa/streaming puro: exigiria broker de mensagens
   (Kafka/Redpanda) sem ganho real — a fonte não é nativamente um
   stream, seria streaming artificial sobre API/CSV batch.
4. Reproductibilidade garantida por `run_id`, `pipeline_version`,
   `execution_timestamp` e `source_version` em toda carga.
5. Caminho de evolução documentado (não implementado no MVP): se o
   escopo evoluir para fontes realmente contínuas (ex: redes sociais),
   a arquitetura permite introduzir camada de streaming (Kafka +
   Spark Structured Streaming) em paralelo ao batch existente
   (Lambda completo), sem reescrever Bronze/Silver/Gold.

Consequências:
- Pipeline é batch diário — não há latência sub-diária para nenhum
  dado.
- Senado exige tratamento especial (CSV anual vs. API incremental);
  o watermark não se aplica — usa-se deduplicação por hash do
  registro.
- CGU exige chave de API armazenada em `.env`/GitHub Secrets,
  seguindo o mesmo padrão do ADR-004 para HMAC.
- Rate limiting da CGU (400 req/min) exige controle explícito no
  extrator — `tenacity` com `wait_exponential` + throttling.
- Reproductibilidade: qualquer execução anterior pode ser reproduzida
  a partir de `run_id` e `pipeline_version`.

---

ADR-010
Título: Dimensão institucional — dim_orgao e dim_unidade_gestora (SIAFI-ready)

Status:
Aceito

Contexto:
O modelo dimensional original (PROJECT_CONTEXT.md §7) não previa
nenhuma entidade formal para os órgãos federais de origem dos dados.
A vinculação institucional (Câmara, Senado, órgãos do Executivo)
ficava implícita no nome da fonte de ingestão (`camara`, `senado`,
`cgu`), sem representação como dado consultável.

Durante a Sprint 1, dois fatores tornaram essa lacuna explícita:
- O código institucional SIAFI do Senado Federal foi identificado
  (UG 020001, Gestão 00001), confirmando que essa informação é
  pública, estável e documentável.
- A API da CGU expõe nativamente `unidadeGestora.codigo` e
  `unidadeGestora.nome` em múltiplos endpoints (cartões, despesas),
  além de um endpoint de referência `/orgaos-siafi` — evidenciando
  que o projeto já lida com dado institucional estruturado sem ter
  onde armazená-lo de forma reutilizável.

A evolução do projeto para além de dashboard — em direção a uma
plataforma de engenharia de dados capaz de integrar futuramente com
SIAFI, Tesouro Nacional e execução orçamentária — reforça a
necessidade de uma dimensão institucional própria, em vez de
metadado espalhado em `config/sources.yaml` ou hardcoded no código.

Decisão:
1. Criar duas dimensões com responsabilidades distintas:

dim_orgao
id_orgao (PK, surrogate)
poder            -- Legislativo, Executivo, Judiciário
instituicao
sigla
ug_siafi         -- nullable, aplica-se quando o próprio órgão tem UG direta
gestao           -- nullable, idem
dim_unidade_gestora
id_unidade_gestora (PK, surrogate)
codigo
gestao           -- nullable, aplica-se apenas quando fonte_origem = 'SIAFI'
nome
id_orgao (FK)
fonte_origem     -- SIAFI | CGU | Tesouro Nacional | outro
-- chave natural: (fonte_origem, codigo)

2. `dim_orgao` representa exclusivamente entidades institucionais
   (Câmara, Senado, Ministérios etc.). `dim_unidade_gestora`
   representa exclusivamente entidades administrativas/orçamentárias,
   ligada a `dim_orgao` por FK. Nenhuma dimensão acumula os dois
   conceitos.

3. `dim_unidade_gestora` é genérica desde a concepção — não acoplada
   exclusivamente ao SIAFI. O campo `fonte_origem` permite que UGs de
   outros sistemas (CGU, Tesouro Nacional, ou sistema futuro) sejam
   representadas na mesma tabela. A chave natural é composta
   (`fonte_origem`, `codigo`), não apenas `codigo`, para evitar
   colisão entre identificadores de sistemas diferentes.

4. O campo `gestao` é específico do modelo SIAFI (par UG+Gestão) e
   deve ser tratado como nullable, aplicável apenas quando
   `fonte_origem = 'SIAFI'`. Deve ser documentado explicitamente
   como tal no `data_dictionary.md`, para não se tornar um campo
   ambíguo (mesmo risco já observado em `numRessarcimento` na
   Câmara e `codTipoDocumento` sempre 0).

5. `fact_despesa` é criada desde a v1 com duas FKs institucionais:
   - `id_orgao` (**NOT NULL**) — sempre resolvido, inclusive para
     Câmara e Senado.
   - `id_unidade_gestora` (**NULLABLE**) — permanece `NULL` para
     todos os registros até que exista requisito funcional para
     análises em nível de Unidade Gestora.

6. Na v1 do MVP:
   - `dim_orgao` é populada normalmente (mínimo: Câmara dos
     Deputados e Senado Federal, com UG/Gestão SIAFI quando
     aplicável).
   - `dim_unidade_gestora` existe apenas na modelagem — schema
     criado, tabela vazia.
   - `id_unidade_gestora` permanece `NULL` para todos os registros
     de `fact_despesa`.

Consequências:
- O grão de `fact_despesa` não muda — continua "uma despesa". O
  benefício da decisão não é preservar o grão (que já era estável),
  e sim evitar evolução estrutural do schema: quando houver
  integração com SIAFI, Tesouro Nacional ou análises por Unidade
  Gestora, basta popular `dim_unidade_gestora` e fazer backfill da
  FK correspondente — sem alterar o esquema da tabela fato ou
  reprocessar Bronze/Silver.
- `dim_orgao` fica pequena por design (dezenas de linhas) — grão
  "órgão institucional", não "unidade gestora". Órgãos do Executivo
  entram em nível agregado, não por campus/unidade.
- Câmara e Senado não têm UG/Gestão SIAFI documentada da mesma forma
  que órgãos do Executivo em todos os casos — `ug_siafi`/`gestao`
  em `dim_orgao` devem ser tratados como nullable.
- `data_dictionary.md` deve documentar explicitamente que `gestao`
  em `dim_unidade_gestora` só se aplica quando `fonte_origem =
  'SIAFI'`, para evitar interpretação incorreta em integrações
  futuras com outras fontes.
- O modelo ER (PROJECT_CONTEXT.md §7) e o dicionário de dados devem
  ser atualizados para incluir as duas dimensões, mesmo com
  `dim_unidade_gestora` inativa, garantindo que a arquitetura já
  reflita a decisão desde a Sprint 1.
- Nenhuma mudança de comportamento em ADRs anteriores — decisão
  aditiva ao modelo dimensional existente (§7).
- `dim_orgao.ug_siafi`/`gestao` é uma denormalização de conveniência
  para órgãos com UG própria direta (ex: Senado). Não é mutuamente
  exclusivo com `dim_unidade_gestora`: quando esta for ativada, o
  mesmo órgão poderá também ter uma linha correspondente lá. As duas
  representações coexistem por design — uma não substitui a outra.  

---

ADR-011
Título: Refinamento da pseudonimização de CPF/CNPJ — tratamento de string vazia e distinção por comprimento

Status:
Aceito — refina ADR-004 (decisão original permanece válida; este ADR
cobre dois casos não tratados na redação anterior)

Contexto:
ADR-004 definiu HMAC-SHA256 para pseudonimização de CPF, mas não
especificou:
1. Como distinguir CNPJ de CPF dentro do campo `cnpjCpfFornecedor`
   (Câmara) / `CNPJ_CPF` (Senado) / `estabelecimento.cnpjFormatado`
   ou `portador.cpfFormatado` (CGU) — campo que mistura os dois
   tipos de documento na mesma coluna, conforme já documentado em
   `data_dictionary.md` §3.1 e §3.3.
2. Como tratar valores vazios (`""`) — a Câmara apresenta taxa de
   nulos de 3.55% a 13.7% (variação por tamanho de amostra, ver
   `data_dictionary.md` nota¹) neste campo especificamente.

Aplicar HMAC-SHA256 literalmente sobre uma string vazia (`""`) produz
um hash determinístico único — o mesmo hash para *todos* os
registros sem fornecedor identificado. Isso criaria, sem intenção,
uma identidade de fornecedor fantasma que agregaria indevidamente
todos os registros nulos em `dim_fornecedor`, contaminando métricas
de concentração de fornecedores (`HHI`, §8) e a própria
`supplier_concentration` (§7) com um "fornecedor" que não existe.

Além disso, CNPJ é dado de pessoa jurídica — não é dado pessoal
sensível sob a LGPD — enquanto CPF é dado pessoal e exige a proteção
já definida em ADR-004. Tratar os dois indistintamente com o mesmo
hash é proteção desnecessária sobre CNPJ (reduz utilidade analítica
sem ganho de compliance) e, pior, mascara a ausência de distinção
formal entre os dois tipos de documento no dado extraído.

Decisão:
1. **String vazia (`""`) ou nula nunca é hasheada.** Permanece como
   `NULL` em todas as camadas (Bronze inclusive, mantendo a regra de
   ADR-004 de nunca persistir dado em texto claro — mas `NULL` não é
   "dado em texto claro", é ausência de dado). Nenhuma identidade de
   fornecedor fantasma é criada.

2. **Distinção CNPJ vs. CPF por comprimento, após sanitização.**
   Sequência obrigatória no momento da extração/Silver:
   a. Remover toda formatação (pontos, barra, hífen) — necessário
      para Senado e CGU, que chegam formatados (`data_dictionary.md`
      §3.2, §3.3); Câmara já chega sem formatação.
   b. Contar dígitos restantes:
      - **14 dígitos → CNPJ.** Mantido em texto claro. Não é dado
        pessoal sensível; manter em claro preserva utilidade
        analítica plena (busca direta por CNPJ, CU-01).
      - **11 dígitos → CPF.** Pseudonimizado via HMAC-SHA256 com
        chave secreta, conforme ADR-004 original.
      - **Qualquer outro comprimento (≠ 11, ≠ 14, e não vazio) →
        anomalia de qualidade de dado.** Não é hasheado nem
        descartado silenciosamente — registrado no Data Quality
        Report (Sprint 3, `pipeline/quality.py`) e sinalizado para
        revisão manual. Zero tratamento implícito de dado malformado.

3. **`dim_fornecedor` precisa de um campo de tipo de documento
   explícito**, não apenas a chave hasheada/clara:

dim_fornecedor
cnpj_cpf_valor       -- CNPJ em claro OU hash HMAC do CPF OU NULL
tipo_documento        -- 'CNPJ' | 'CPF' | 'INVALIDO' | NULL

Isso evita que um consumidor da Gold precise re-inferir o tipo de
   documento pelo formato do valor armazenado (14 dígitos claros vs.
   64 caracteres hex de um hash SHA-256 é diferenciável, mas não deve
   ser responsabilidade do consumidor deduzir isso implicitamente).

Consequências:
- A chave natural de `dim_fornecedor`, hoje definida em
  PROJECT_CONTEXT.md §7 como `cnpj_cpf_hash` (nome que sugeria hash
  universal), precisa ser renomeada/redocumentada como
  `cnpj_cpf_valor` + `tipo_documento`, refletindo que nem todo valor
  ali é hash.
- `data_dictionary.md` deve documentar a regra de sanitização e
  branching por comprimento como regra de qualidade formal, não
  apenas nota de rodapé.
- `pipeline/quality.py` (Sprint 3) deve incluir uma regra Pandera
  explícita para comprimento de documento (11, 14, ou NULL —
  qualquer outro valor é falha de schema, não apenas nulo).
- Nenhuma mudança na chave HMAC nem no plano de rotação definidos em
  ADR-004 — este ADR não reabre a decisão de algoritmo, apenas
  formaliza os casos de borda que a redação original não cobria.
- Reforça RF-06 e o RNF de Segurança/LGPD (§1.3): nenhum CPF em
  claro, e agora também nenhuma identidade de fornecedor fantasma
  criada a partir de dado ausente.

---
---

ADR-012
Título: Separação de fatos por domínio de negócio — fact_emenda e fact_cartao_cpgf (modelo de constelação)

Status:
Aceito

Contexto:
A Sprint 1 identificou que dados da CGU (emendas parlamentares,
cartões CPGF) possuem grão distinto de `fact_despesa` (despesa
parlamentar individual, alimentada por Câmara e Senado):

- Emenda parlamentar tem grão "uma emenda" — não "uma despesa".
- Transação de cartão CPGF tem grão "uma transação de cartão
  corporativo", cujo portador pertence tipicamente ao Poder
  Executivo, não necessariamente a um parlamentar.

Forçar esses dois domínios para dentro de `fact_despesa` exigiria
colunas opcionais e regras condicionais numerosas (ex: campos de
emenda que não existem para despesa comum, portador de cartão sem
`id_parlamentar` correspondente), degradando a clareza semântica da
tabela e dificultando sua evolução — o mesmo tipo de problema que
ADR-010 já havia evitado para a dimensão institucional.

Decisão:
1. Cada domínio de negócio da CGU recebe sua própria tabela fato,
   com grão único e explícito:
   - `fact_despesa` — grão: uma despesa parlamentar (Câmara/Senado).
     Inalterada por este ADR.
   - `fact_emenda` — grão: uma emenda parlamentar.
   - `fact_cartao_cpgf` — grão: uma transação de cartão corporativo.

2. Todas as fatos compartilham as dimensões corporativas já
   definidas na arquitetura: `dim_data`, `dim_orgao`,
   `dim_unidade_gestora`, `dim_fornecedor`. Isso caracteriza um
   modelo de **constelação de fatos** (fact constellation / galaxy
   schema) — múltiplas fatos, dimensões compartilhadas.

3. `dim_parlamentar` é reutilizada quando aplicável ao grão do fato:
   - `fact_emenda.id_parlamentar` — **NOT NULL**. Faz parte da
     identidade do evento — toda emenda tem autor identificável
     (`nomeAutor` na fonte).
   - `fact_cartao_cpgf` **não referencia `dim_parlamentar`** na
     versão inicial da arquitetura. O portador de um cartão CPGF
     pertence estruturalmente ao domínio do Poder Executivo — o
     fato de um portador poder, em casos excepcionais, ser também
     um parlamentar é uma coincidência de dados, não uma relação
     estrutural do grão. Uma FK opcional que reflita apenas essa
     exceção violaria o princípio de que toda FK deve representar
     uma relação natural do domínio modelado, não uma correlação
     externa. Caso um requisito funcional futuro exija cruzar
     transações de CPGF com parlamentares, essa associação deve ser
     implementada por meio de uma tabela de relacionamento (bridge)
     ou camada analítica derivada — nunca por uma FK direta em
     `fact_cartao_cpgf` — preservando o grão original da tabela
     fato.

4. Princípio formal adotado para o projeto, aplicável a qualquer
   fato futura:

   > Cada tabela fato representa um único evento de negócio e um
   > único grão analítico. Fontes distintas podem originar fatos
   > distintas, enquanto as dimensões corporativas são
   > compartilhadas entre todos os fatos.

Consequências:
- Pipeline Bronze/Silver permanece organizado por domínio de origem
  (`pipeline/camara/`, `pipeline/senado/`, `pipeline/transparencia/`)
  — nenhuma mudança na DDD já estabelecida.
- Gold ganha duas tabelas fato novas; nenhuma mudança em
  `fact_despesa` existente.
- `dim_orgao` e `dim_unidade_gestora` (ADR-010) passam a ser
  efetivamente reutilizadas entre múltiplos domínios — validação
  prática de que a decisão de generalizar essas dimensões
  (`fonte_origem` em vez de acoplamento único ao SIAFI) foi
  acertada.
- RF-12 (reprodutibilidade via `run_id`/`pipeline_version`/
  `execution_timestamp`/`source_version`) se aplica a todas as
  novas fatos, sem exceção — detalhado no próximo artefato da
  sprint (estratégia de watermark/versionamento).
- Consultas analíticas que combinem domínios (ex: parlamentar com
  despesa CEAP alta E autor de emendas concentradas) usam as
  dimensões compartilhadas como ponto de junção — nenhuma fato
  referencia outra fato diretamente.
- Novas bases da CGU (ex: contratos, viagens) podem originar novas
  fatos seguindo o mesmo princípio, sem remodelar as existentes.
- PROJECT_CONTEXT.md §7 (Modelo Dimensional) e o modelo ER
  (`docs/architecture/arch_er.md`) devem ser atualizados para
  incluir as duas novas fatos e suas dimensões compartilhadas.
- `fact_cartao_cpgf` permanece com FK apenas para as dimensões que
  pertencem estruturalmente ao seu grão (`dim_orgao`,
  `dim_unidade_gestora`, `dim_fornecedor`, `dim_data`). Qualquer
  cruzamento futuro com `dim_parlamentar` é responsabilidade de uma
  bridge table dedicada (ex: `bridge_cartao_parlamentar`), não da
  fato — mantendo a fato "pura" e evitando FK opcional baseada em
  coincidência de dados em vez de relação de domínio.

---

ADR-013
Título: Fronteira de validação entre Pydantic e Pandera (Bronze/Silver)

Status:
Aceito

Contexto:
`pipeline/contracts.py` e os `schemas.py` por fonte (Pydantic) já
validam estrutura e tipo por registro individual desde a Sprint 1,
na extração. `sprint_rules` exige adicionalmente Pandera na Sprint 3
("validações com Pandera"), sem que a fronteira entre as duas
camadas estivesse definida — risco de sobreposição de
responsabilidade ou de uma delas se tornar redundante.

Decisão:
Manter as duas camadas com responsabilidades complementares, não
substitutas:
1. Pydantic (já implementado) continua validando registro individual
   no momento da extração — tipo, presença de campo obrigatório,
   parsing inicial.
2. Pandera valida o DataFrame agregado no momento da carga Silver —
   schema por tabela (`silver_despesa`, `silver_parlamentar`, etc.),
   cobrindo regras que operam sobre a coluna/lote inteiro e que
   Pydantic não expressa bem: `valor_liquido >= 0`, unicidade
   pós-normalização da chave de negócio, datas em intervalo
   plausível (ex: não anterior a 2015, não futura).
3. Registros que falham no gate Pandera vão para quarentena
   (partição/log separado) — não são descartados silenciosamente,
   nem derrubam a execução do pipeline.

Consequências:
- Nenhuma reversão da decisão da Sprint 1 (`pipeline/contracts.py`
  permanece como está).
- Exige definir, por tabela Silver, o schema Pandera correspondente
  antes da implementação de `pipeline/quality.py`.
- Quarentena de registros inválidos precisa de local de persistência
  definido (ex: `data/silver/_quarantine/`) — detalhar na
  implementação.
- Falhas de parsing (ver ADR-016) são responsabilidade deste gate
  detectar e reportar, não do parser lançar exceção.

---

ADR-014
Título: Deduplicação independente por camada (defesa em profundidade)

Status:
Aceito

Contexto:
A Bronze já deduplica na escrita (read-merge-write, keep-first-seen)
pela chave natural bruta de cada fonte (Sprint 2). Levantou-se a
dúvida se a Silver poderia herdar essa garantia sem dedup próprio.
Dois fatores pesaram contra essa suposição: (1) a chave natural bruta
usada na Bronze não é necessariamente a mesma chave de negócio após
normalização (ex: CNPJ/CPF formatado vs. limpo); (2) o projeto já
identificou um bug real de suposição indevida sobre garantia de
camada anterior — o watermark de cartões usando `max()` lexicográfico
sobre `MM/AAAA` (Sprint 2).

Decisão:
A Silver implementa deduplicação própria e independente, pela chave
de negócio do grão dimensional definido *após* a normalização
(datas parseadas, CNPJ/CPF limpo) — não reaproveita nem assume a
deduplicação da Bronze. Cada camada do medalhão é responsável por
garantir sua própria integridade de grão.

Consequências:
- Cobre overlap entre partições Bronze de execuções diferentes, que
  a dedup da Bronze (por execução/chave bruta) não necessariamente
  cobre.
- Exige definir explicitamente a chave de negócio de dedup por
  tabela Silver na implementação (ex: `silver_despesa`:
  fonte + numDocumento normalizado + data).
- Custo adicional de lógica e testes por camada, aceito como
  trade-off de robustez (padrão consolidado em arquitetura
  medalhão).

---

ADR-015
Título: Persistência estruturada do Data Quality Report

Status:
Aceito

Contexto:
`sprint_rules` exige "Data Quality Report" como entregável da
Sprint 3, sem formato definido. `PROJECT_CONTEXT.md §11` já lista o
endpoint `GET /qualidade/relatorio` (Sprint 6) e o scaffold do
dashboard já reserva `dashboard/pages/09_qualidade.py` (Sprint 7) —
ambos consumidores futuros do relatório.

Decisão:
O Data Quality Report é persistido de forma estruturada em tabela
DuckDB (`data_quality_report`), particionada por `run_id`, contendo
por tabela/execução: contagem de registros válidos/quarentena,
regras Pandera violadas, percentual de nulos por campo crítico e
timestamp de execução. Geração de HTML fica reservada para a Sprint
de documentação automática (RF-07), que poderá consumir esta mesma
tabela — não implementada nesta sprint.

Consequências:
- `GET /qualidade/relatorio` (Sprint 6) e
  `dashboard/pages/09_qualidade.py` (Sprint 7) consomem a tabela
  diretamente, sem necessidade de reprocessamento ou parsing de
  HTML.
- Nenhum artefato HTML é gerado na Sprint 3 — não bloqueia o
  fechamento da sprint, mas deve constar como escopo futuro
  explícito em `BACKLOG.md` (RF-07).
- Schema da tabela `data_quality_report` deve ser adicionado a
  `docs/data/data_dictionary.md` na implementação.

---

ADR-016
Título: Módulo dedicado de normalização multi-fonte

Status:
Aceito

Contexto:
As três fontes de dados divergentes de data e valor monetário
(já documentado em `data_dictionary.md §3`): Câmara usa ISO 8601 e
float nativo; Senado e CGU usam DD/MM/AAAA e string pt-BR (vírgula
decimal, CGU com separador de milhar). Sem um módulo dedicado, a
lógica de parsing seria duplicada nos três `transform.py`
(`camara/`, `senado/`, `transparencia/`).

Decisão:
Criar `pipeline/normalize.py` com funções puras e testáveis
isoladamente (`parse_date_multi_format`, `parse_decimal_ptbr`,
`clean_document_number`, entre outras conforme necessidade),
importadas pelos três `transform.py`. Valores não-parseáveis
resultam em `NULL`/`NaT` + log estruturado — nunca lançam exceção
que interrompa o pipeline; a detecção e o reporte de falhas de
parsing são responsabilidade do gate Pandera (ADR-013), não do
parser.

Consequências:
- Elimina duplicação de lógica de parsing entre as três fontes.
- `pipeline/utils.py` permanece coeso como infraestrutura (retry,
  logging), sem lógica de domínio.
- `pipeline/normalize.py` é dependência direta dos três
  `transform.py` — cobertura de testes unitários isolada é
  pré-requisito antes da integração (Sprint 8 formaliza, mas testes
  básicos devem acompanhar a implementação da Sprint 3).
- Qualquer novo formato de fonte futura (ex: assembleias estaduais)
  reaproveita este módulo, evitando nova duplicação.

---

ADR-017
Título: Política de resolução de autor de emenda (individual vs.
colegiado) — execução diferida para a Sprint 4 por dependência de camada

Status:
Aceito

Contexto:
`fact_emenda` (ADR-012, gold.py:153) exige `id_parlamentar NOT NULL`.
O endpoint `GET /emendas` da CGU só retorna o autor como texto livre
(`autor`/`nomeAutor`, sempre duplicados) — sem ID, partido ou UF do
autor (confirmado via captura real da API, GET /emendas?ano=2024).

A captura real também confirmou que a própria fonte já classifica
estruturalmente o tipo de emenda: o registro de autor
"BANCADA DO MATO GROSSO" veio com `"tipoEmenda": "Emenda de Bancada"`
— campo já contratado em `CguBronzeEmenda.tipo_emenda` e propagado a
`FactEmenda.tipo_emenda`. Detecção por prefixo textual ("BANCADA",
"COMISSÃO") foi descartada como discriminador primário por ser
heurística degradável (falsos negativos como "RELATOR" ou nomes
livres de comissão) quando a fonte já entrega essa informação de
forma estruturada. O prefixo serve, no máximo, como checagem de
consistência (log de divergência), não como decisão.

Uma primeira proposta deste ADR previa a resolução de autor
(matching nome → `dim_parlamentar`) já na Silver (Sprint 3). Revisão
técnica identificou que isso violaria a camada: `dim_parlamentar` é
SCD Type 2 e é artefato do Gold (Sprint 4, ainda não populado nesta
sprint). Resolver contra um "snapshot próprio" da Silver duplicaria
a fonte de verdade sobre identidade de parlamentar, criando risco de
drift entre a cópia simplificada e a dimensão SCD2 real.

Uma amostragem da API (6 anos, 2 páginas por ano, ≈ 180 registros)
confirmou: (1) o `codigo_emenda` embute o ano e não apresentou colisão
real entre anos nos códigos legítimos; (2) existe a anomalia
`codigo_emenda = "S/I"` (código "sem informação"), todas concentradas
em 2020 e sempre em emendas colegiadas ou de relator com
autor="Sem informação" — um marcador de dado ausente, não um código
real, e não uma chave válida de deduplicação.

Decisão:
1. A Sprint 3 entrega `silver_emenda` sem tentativa de resolução de
   autor: `nome_autor` normalizado (uppercase, sem acento) e
   `tipo_emenda` fielmente tipado, seguindo o mesmo padrão das
   demais tabelas Silver (normalize → dedup + gate Pandera →
   persistência). Nenhuma coluna `id_parlamentar` é preenchida ou
   tentada nesta camada.
2. **Chave de negócio da deduplicação de `silver_emenda` é composta
   `(ano, codigo_emenda)`** — não `codigo_emenda` sozinho. A
   configuração já trata `codigo_emenda` como chave natural "por ano"
   (`config/sources.yaml:100`); a chave composta mantém a propriedade
   por-ano à prova de futuras colisões globais e torna explícita a
   anomalia `S/I` (que colide dentro de um mesmo ano, expondo a
   linha como duplicata na dedup em vez de gravar 3 códigos iguais).
3. A resolução de autor → `id_parlamentar` é política definida por
   este ADR, mas **executada na Sprint 4 (Gold)**, quando
   `dim_parlamentar` SCD2 estiver materializada:
   a. `tipo_emenda` é o discriminador primário de autoria colegiada
(valores como "Emenda de Bancada", "Emenda de Comissão" —
       lista a confirmar contra os valores reais do enum da fonte).
      Emendas colegiadas → quarentena com motivo `autor_colegiado`,
      sem tentativa de matching individual.
   b. Para tipo individual, matching exato normalizado do `nome_autor`
      contra `dim_parlamentar.nome`, restrito à linha **vigente no ano
      da emenda** (não `is_current` do momento da execução) —
      respeita o versionamento SCD2.
   c. Nenhum match ou mais de um match (homônimos) → quarentena com
      motivo `autor_nao_resolvido` ou `autor_ambiguo`, respectivamente.
      Nunca grava `id_parlamentar` por critério arbitrário.
   d. Matching fuzzy/similaridade permanece descartado nesta decisão
      pelo risco conhecido de falso positivo silencioso.
   e. Autor individual sem cobertura em `dim_parlamentar` no ano da
      emenda — nome corresponde a um parlamentar que não faz parte do
      universo coberto pelos dados mestres (Câmara + Senado) vigentes
      naquele ano (ex.: mandato exercido em outro órgão, período sem
      snapshot capturado) → quarentena com motivo `autor_fora_cobertura`,
      distinguindo do `autor_nao_resolvido` (há cobertura, mas o nome
      não casou). A cobertura de `dim_parlamentar` exige a Onda 2
      materializada com Câmara **e** Senado (BACKLOG.md); sem isso,
      emendas de senador seriam mascaradas como `autor_nao_resolvido`.
4. `fact_emenda` no Gold recebe apenas emendas com autor individual
   já resolvido sem ambiguidade. Emendas colegiadas ou não resolvidas
   ficam fora do modelo dimensional atual — não descartadas, apenas
   não promovidas — até haver modelagem própria (ex: a dimensão de
   autor agregado) motivada por requisito funcional explícito (nenhum
   CU-01 a CU-08 atual depende de emendas colegiadas).
5. O mecanismo de relatório/quarentena para as categorias
   (`autor_colegiado`, `autor_nao_resolvido`, `autor_ambiguo`,
   `autor_fora_cobertura`) é escopo explícito da Sprint 4, não do
   `data_quality_report` da Silver (ADR-015) — a mecânica concreta (extensão de schema, tabela
   própria, etc.) será desenhada no planejamento arquitetural da
   Sprint 4, não especificada por antecipação aqui. A classificação
   primária por `tipo_emenda` já é produzida e persistida em
   `silver_emenda` (Sprint 3) — ela é o insumo direto deste
   mecanismo, não uma classificação a redescrever no Gold.

Consequências:
- `silver_emenda` (Sprint 3) segue o mesmo padrão de implementação
  das demais tabelas Silver, sem componente especial — reduz o
  escopo da Onda 2 em relação à proposta original deste ADR.
- A garantia `id_parlamentar NOT NULL` de `fact_emenda` só é
  satisfeita no momento da promoção a Gold, não antes — a Silver
  intencionalmente não tenta satisfazê-la.
- `fact_emenda` no Gold recebe apenas emendas com autor individual
  resolvido, mas `tipo_emenda` permanece populado e tipado nessas
  linhas — discrimina formas de emenda individual (ex.: Transferência
  com Finalidade Definida vs. Relator) e segue sendo útil dentro do
  subconjunto promovido; não é removido ou esvaziado pelo deferimento
  da resolução de autor.
- Cria dependência explícita e documentada: a Sprint 4 não pode
  promover `fact_emenda` sem antes implementar a política de
  resolução aqui definida — registrada em `BACKLOG.md` como
  pré-requisito de Sprint 4, não item solto.
- `codigo_emenda = "S/I"` é documentado como anomalia de qualidade
  reconhecida (na amostragem de ≈180 registros, ~3 ocorrências, todas
  em 2020, sempre em emendas colegiadas ou de relator com
  autor="Sem informação") e candidata a regra de gate Pandera de
  unicidade/validade na implementação de `silver_emenda`.
- As linhas removidas pela dedup da Silver (incluindo os casos `S/I`)
  passam a ser persistidas e contabilizadas no Data Quality Report
  (extensão de ADR-015) — ver `BACKLOG.md` Onda 2 — para que o caso
  "dado ausente mascarado" seja distinguível de duplicação real no
  futuro.
- Reabre a possibilidade de matching fuzzy como melhoria futura
  condicional à taxa obtida de `autor_nao_resolvido` no mecanismo de
  qualidade da Sprint 4 — não implementado agora.

Implementação (Onda 2, BACKLOG.md):
- A classificação é centralizada no modelo dbt efêmero
  `em_autor_classificacao` (`pipeline/gold/models/emenda/`), que
  materializa a regra 3.a–3.e deste ADR de forma determinística e é
  consumida por dois modelos Gold (padrão ADR-018):
  - `emenda_autor` — apenas `autor_resolvido` (matching exato com
    exatamente um `dim_parlamentar` vigente no ano da emenda; grava
    `id_parlamentar` e `surrogate_key` da versão casada);
  - `emenda_autor_quarantine` — demais status com motivo explícito
    (`autor_colegiado`/`autor_ambiguo`/`autor_fora_cobertura`/
    `autor_nao_resolvido`).
- `dim_parlamentar` SCD2 (ADR-020) é recomputada deterministicamente do
  histórico de snapshots de `silver_parlamentar` (Câmara + Senado); o
  matching usa a vigência-por-ano `[effective_date, end_date)`
  (`make_date(ano, ...)`), nunca `is_current` do momento da execução.
- Vocabulário de colegiados em `dbt_project.yml` (`emenda_tipos_colegiados`,
  padrão "Emenda de Bancada"/"Emenda de Comissão") — a confirmar contra o
  enum real da fonte (item de seguimento no BACKLOG).
- Cobertos por testes de integração dbt (`tests/pipeline/test_gold_scd2_adr017.py`).
- `fact_emenda` (ADR-012, decisão 4) promovido na Onda 3 a partir de
  `emenda_autor`: `id_parlamentar` NOT NULL (identidade do evento) e
  `surrogate_key` da versão vigente; `id_orgao` derivado da `fonte` da
  versão casada (CD=1/SF=2); `data_sk` em 31/12/ano (fonte só expõe ano);
  complemento não-resolvido em `fact_emenda_quarantine` com motivo.

---

ADR-018
Título: Adoção de dbt Core no Gold com quarentena por construção (sem hooks Pandera)

Status:
Aceito

Contexto:
ADR-006 já havia decidido manter dbt Core na stack, justificado pelo
lineage automático e data dictionary nativo exigidos por RF-07
(`dbt docs generate`), com o custo de setup (`profiles.yml`,
`dbt_project.yml`) explicitamente postergado para o momento em que
houvesse schema real a materializar — ou seja, a Sprint 4.

Silver usa Pandera + `quality.py` para validar antes de escrever,
com quarentena de registros inválidos (ADR-013, ADR-015). Ao avaliar
como preservar esse princípio na fronteira Silver→Gold com dbt,
duas alternativas foram consideradas:

(a) Testes dbt nativos (schema.yml + singular tests) como validação,
    com quarentena expressa via CTE/WHERE dentro do próprio model SQL.
(b) Pandera executando via hook (pre-hook/post-hook) do dbt.

A opção (b) foi descartada: hooks dbt rodam antes/depois da
materialização do model, o que implicaria escrever a tabela Gold e
só then aplicar a validação — reproduzindo o anti-padrão
"escrever, testar depois, decidir o que fazer com a falha", que
contraria o princípio de defesa-em-profundidade estabelecido em
ADR-014.

Decisão:
1. Adotar dbt Core exclusivamente para a camada Gold. Bronze e
   Silver permanecem procedurais em Python (inalterados).
2. Cada entidade Gold é modelada como dois models dbt, sem prefixo
   `gold_` (redundante — o diretório `gold/models/` e o target DuckDB
   já qualificam a camada):
   - `{entidade}.sql` — `SELECT ... FROM {staging} WHERE (regra_valida)`
   - `{entidade}_quarantine.sql` — `SELECT ..., 'motivo' AS
     motivo_quarentena FROM {staging} WHERE NOT (regra_valida)`
   Exemplos: `fact_despesa` / `fact_despesa_quarantine`,
   `dim_parlamentar` / `dim_parlamentar_quarantine`. O sufixo
   qualifica o destino (a tabela que falhou a regra) e não colide
   com a convenção de prefixo do Silver (`quarantine_*`), já que
   vivem em camadas distintas dentro do mesmo DuckDB.
   A regra de validade mora no próprio SQL (quarentena por
   construção), não em um passo de pós-processamento.
3. `schema.yml` + testes de estrutura dbt cobrem uma segunda camada de
   checagens: `not_null`, `unique`, `relationships` (integridade
   referencial fato→dimensão, ADR-022) e testes SQL customizados de
   órfãos.
4. Pandera permanece exclusivo da fronteira Bronze→Silver. Não é
   introduzido no runtime do dbt.
5. Setup mínimo: `profiles.yml` (target DuckDB local), `dbt_project.yml`,
   diretório `gold/models/` com subpastas por domínio (dimensões,
   fatos, analytics). `dbt-duckdb` e `dbt-core` já constam do grupo
   opcional `pipeline` do `pyproject.toml` desde a Sprint 2 (ADR-006).

Consequências:
- Estrutura de arquivos do Gold: par de models `{entidade}.sql` +
  `{entidade}_quarantine.sql` por entidade, mais `schema.yml` — não
  há pasta de hooks Pandera no Gold.
- `dbt docs generate` entrega lineage e data dictionary
  automaticamente (RF-07), sem trabalho manual adicional.
- Curva de aprendizado e setup inicial de dbt, precificados desde
  ADR-006, são absorvidos nesta sprint.
- Qualquer nova entidade Gold deve seguir o par de models
  válido/quarentena — desvio desse padrão exige justificativa
  registrada em revisão técnica.
- dbt é a única forma de escrita regular na camada Gold a partir desta
  sprint; escrita procedural direta ao Gold via Python é descontinuada
  (exceção pontual documentada no ADR-019 para o backfill de
  `pipeline_runs`).

---

ADR-019
Título: Migração de pipeline_runs de Parquet (Bronze) para tabela DuckDB (Gold)

Status:
Aceito

Contexto:
`runs.py` persiste hoje 1 arquivo Parquet por `run_id` no Bronze, com
schema de 1 linha por execução e colunas `watermark_{fonte}`. O
docstring do próprio módulo já previa a migração para DuckDB na
Sprint 4 (`versionamento.md §4`). RF-12 exige reprodutibilidade de
qualquer execução anterior a partir de `run_id` e `pipeline_version`,
e o Data Quality Report do Gold precisa referenciar `run_id` no mesmo
engine em que fatos/dimensões vivem — não é prático fazer join
DuckDB↔Parquet-Bronze em toda consulta de auditoria.

Decisão:
1. Criar tabela `pipeline_runs` no DuckDB Gold, mantendo o grão atual:
   1 linha por `run_id`, com colunas `watermark_{fonte}` (não se
   normaliza para 1 linha por fonte por run nesta sprint).
2. `pipeline_runs` é um model dbt incremental (chave única `run_id`),
   lendo o Parquet do Bronze como dbt source declarado em
   `gold/models/sources.yml`. Essa é a via de sincronização de rotina
   — preserva o princípio do ADR-018 de que dbt é a única forma
   regular de escrita no Gold.
3. Exceção pontual e documentada: `scripts/backfill_pipeline_runs.py`
   — script único, não incremental, executado uma vez para migrar o
   histórico de Parquets já gerado nas Sprints 2/3 (anterior à
   existência do model incremental). Não é caminho de escrita
   rotineiro; após o backfill, toda sincronização passa pelo model
   dbt.
4. Bronze continua recebendo o Parquet por run (não é descontinuado)
   — a tabela DuckDB é a fonte de consulta primária a partir desta
   sprint; o Parquet permanece como registro raw imutável e como
   source do model incremental.
5. Se o futuro exigir granularidade por fonte, trata-se de extensão
   da tabela de relatório, não quebra a chave `run_id` existente.

Consequências:
- Consultas de reprodutibilidade e o Data Quality Report do Gold
  passam a usar `pipeline_runs` via DuckDB diretamente.
- `scripts/backfill_pipeline_runs.py` é executado uma única vez, sob
  responsabilidade explícita do Engenheiro de Dados — não integra o
  `dbt build` de rotina.
- `gold/models/sources.yml` precisa declarar o Parquet do Bronze como
  source, o que exige o dbt ter acesso de leitura ao diretório Bronze
  (path relativo/configurável via `config/pipeline.yaml`).
- `runs.py` permanece escrevendo apenas o Parquet do Bronze; a
  sincronização DuckDB é responsabilidade exclusiva do model dbt
  incremental (ADR-018), evitando escrita dupla em Python.

---

ADR-020
Título: Estratégia SCD Type 2 para dim_parlamentar

Status:
Aceito

Contexto:
PROJECT_CONTEXT.md §7 já define as colunas de auditoria SCD2 exigidas
(`effective_date`, `end_date`, `is_current`, `surrogate_key`) para
`dim_parlamentar`, mas não a estratégia de carga. RF-11 exige
histórico rastreável de mudança de partido/status. A Sprint 4 também
introduz o mecanismo de resolução de autor de emenda (ADR-017), que
depende de consultar `dim_parlamentar` vigente em um ano específico —
ou seja, a estratégia de vigência-por-ano precisa estar definida antes
da Onda 2.

Decisão:
1. Carga via merge/upsert por snapshot: cada execução do pipeline Gold
   compara o snapshot atual (Silver/API Câmara-Senado) contra o
   registro `is_current = true` existente por `id_parlamentar`.
   - Sem mudança em atributos rastreados (partido, situação): não
     gera nova versão.
   - Com mudança: fecha o registro vigente (`end_date` = data da
     execução, `is_current = false`) e insere novo registro
     (`effective_date` = data da execução, `is_current = true`,
     novo `surrogate_key`).
2. Vigência-por-ano (consumo do ADR-017): a versão vigente de um
   parlamentar em dado ano é aquela cujo intervalo `[effective_date,
   end_date)` contém qualquer data daquele ano — necessária para
   resolver autoria de emendas de anos anteriores à execução atual.
3. `surrogate_key` é `BIGINT` autoincremental por versão, nunca
   reaproveitado.

Consequências:
- `dim_parlamentar` requer lookup por intervalo de datas, não apenas
  por chave natural — estratégia de consulta/indexação a decidir na
  implementação.
- ADR-017 (resolução de autor de emenda) passa a ter definição precisa
  de "parlamentar vigente no ano X".
- Primeira carga (bootstrap) não tem snapshot anterior — todos os
  registros entram com `effective_date` = data da primeira execução
  do Gold e `is_current = true`, sem histórico prévio reconstruível a
  partir das fontes disponíveis (limitação conhecida, não bloqueante).

Nota de emenda (Onda 2 — supersessão parcial):
A implementação de `dim_parlamentar` (pipeline/gold/models/dimensions/
dim_parlamentar.sql) diverge deliberadamente da decisão 1 acima: em
vez de carga incremental merge/upsert por snapshot, a dimensão é
**recomputada deterministicamente** do histórico completo de snapshots
de `silver_parlamentar` (append-only, ordenado por data as-of), e
registrada em nota de emenda deste ADR para registrar a decisão e sua
justificativa técnica.

Justificativa técnica (motivo da supersessão):
1. **Precisão de `end_date`**: o merge por snapshot data marca `end_date`
   como **data da execução** do Gold — uma aproximação do momento real da
   mudança. O recompute usa `end_date` = data as-of da observação seguinte
   (window `lead(effective_date)`), medida observacional exata, não
   administrativa. O teste de regressão (tests/pipeline/test_gold_scd2_adr017.py)
   prova o SCD2 pegando a versão que vigia no ano, justamente porque a
   primeira versão fecha em 2019-07-01 (observação seguinte), não "na data
   em que o pipeline rodou".
2. **Robustez a reprocessamento**: merge incremental não refaz versões já
   fechadas em execuções anteriores quando há backfill/reprocessamento da
   Silver — estado divergente (ADR clássico de SCD2 incremental). O recompute
   é idempotente e reproduz o histórico inteiro exatamente a cada execução
   (RF-12), a um custo aceitável para o volume esperado do projeto.
3. **Coerência com o modelo de materialização do Gold**: todas as camadas
   Gold são reconstruídas via `dbt build` na base da Silver, sem camada
   cumulativa que justifique o estado incremental.

Alterações de contrato documentadas:
- `surrogate_key` deixa de ser autoincremental (decidido na decisão 3)
  e passa a ser **composta determinística**:
  `namespace(fonte) + id_parlamentar * 1000 + id_versao`, onde `id_versao`
  é o ordinal de versão computado por window (soma de flag LAG de mudança
  de `(nome, sigla_partido, sigla_uf, situacao_normalizada)` ordenado por
  `data`). Propriedades: idempotente; estável para um histórico estável;
  **não garante estabilidade da numeração sob backfill retroativo** inserido
  no meio do histórico (versões adjacentes renumeram) — limitação aceita
  porque as fontes atuais são append-only sem reconstrução retroativa, e
  registrada aqui como risco observável.
- Contrato de vigência-por-ano (decisão 2) mantido integralmente.

Consequência derivada (implicação prática não bloqueante, Sprint 6):
`surrogate_key` é estável apenas dentro de uma mesma execução completa do
`dbt build`; não deve ser exposto como identificador externo durável (API,
exports, cache). Para referência externa/idempotência entre execuções, usar
a **chave natural composta** `(fonte, id_parlamentar, effective_date)`:
estável sob qualquer re-computação do histórico. A Sprint 6 (API) deve
tratar essa restrição explicitamente ao desenhar endpoints que referenciem
parlamentares — mesma classe de dívida que já custou as Sprints 3 e Onda 2
(Senado); registrada antecipadamente para não virar descoberta tardia.

Status da nota: emendado, aguarda re-aprovação do ADR-020 na revisão da
Onda 2.

---

ADR-021
Título: Escopo das tabelas analíticas (§7) na Sprint 4 — placeholder vs. populado

Status:
Aceito

Contexto:
PROJECT_CONTEXT.md §7 lista tabelas analíticas Gold com duas categorias
distintas de dependência:
- Agregações puras de Silver (GROUP BY/COUNT/SUM), sem ML:
  `supplier_concentration` (HHI direto de `fact_despesa`),
  `supplier_growth`.
- Dependentes de modelos de ML/rede (Isolation Forest, PageRank,
  NetworkX), só existentes a partir da Sprint 5: `politician_similarity`,
  `expense_outliers`, `network_edges`, `network_nodes`, `risk_scores`.

Decidir agora evita `ALTER TABLE` retroativo quando a Sprint 5
começar a popular as tabelas dependentes de ML.

Decisão:
1. Tabelas puramente agregadas (`supplier_concentration`,
   `supplier_growth`) são schema + dados populados na Onda 1 da
   Sprint 4, como models dbt regulares.
2. Tabelas dependentes de ML/rede (`politician_similarity`,
   `expense_outliers`, `network_edges`, `network_nodes`,
   `risk_scores`) são materializadas como schema vazio (placeholder)
   na Sprint 4 — contrato de colunas definido, sem dados — e populadas
   exclusivamente na Sprint 5.
3. Placeholders seguem o mesmo padrão de nomenclatura e diretório dos
   models Gold definitivos, evitando renomeação futura.

Consequências:
- O contrato completo do Gold (§7) fica estável a partir da Sprint 4,
  mesmo com dados parciais.
- Sprint 5 apenas insere/atualiza dados nas tabelas placeholder — não
  cria schema novo.
- Testes dbt (`schema.yml`) das tabelas placeholder validam apenas
  estrutura (tipos, colunas), não conteúdo, até a Sprint 5.

---

ADR-022
Título: Contrato de qualidade Gold — integridade referencial fato-dimensão

Status:
Aceito

Contexto:
Pandera valida a fronteira Bronze→Silver (ADR-013). Faltava contrato de
qualidade formal para a fronteira Silver→Gold, onde o risco muda de
natureza: não é mais "campo malformado", mas "chave estrangeira órfã"
(ex: despesa referenciando `fornecedor_sk` inexistente em
`dim_fornecedor`) — risco inerente a popular fatos a partir de
dimensões carregadas independentemente (Onda 1 vs. Onda 3).

Decisão:
1. Todo model de fato Gold (`fact_despesa`, `fact_cartao_cpgf`,
   futuramente `fact_emenda`) declara em `schema.yml`:
   - `not_null` em toda coluna de chave estrangeira (`*_sk`).
   - `relationships` test contra a dimensão correspondente para cada FK.
2. Registros de fato cuja FK não resolve contra a dimensão vigente não
   são descartados em silêncio: seguem a quarentena por construção do
   ADR-018 — model `{fato}_quarantine.sql` com `motivo_quarentena =
   'fk_orfa:{coluna}'`.
3. Testes singulares SQL cobrem casos não expressáveis por
   `relationships` puro (ex: `id_unidade_gestora` nullable em
   `fact_despesa` mas NOT NULL em `fact_cartao_cpgf` — regra
   condicional por fonte, já registrada como aprendizado do projeto).

3a. Severidade dos testes de integridade referencial: `severity: warn`
    para os singular tests de FK órfã, com contagem de `fk_orfa` por
    tabela de fato reportada no Data Quality Report. Threshold
    configurável (default: FK órfãs > 5% do total no fato dispara alerta
    no relatório) — não bloqueia `dbt build`. Implementação concreta: o
    test genérico customizado `fk_orphan_pct` (macros/) computa a razão
    órfãos/total por fato com o parâmetro `threshold_pct`
    (`var('fk_orfas_threshold_pct')`), cuja FONTE ÚNICA é
    `config/pipeline.yaml` (`data_quality.fk_orfa_threshold_pct`, chave
    registrada em `DataQualitySettings`, ADR-008): o projeto dbt NÃO
    declara o número — cada invocação (DAG Gold futura e testes) injeta
    `--vars` gerado por `pipeline.config.get_dbt_vars()`; var obrigatória,
    sem default no código (falha se ausente, PROJECT_CONTEXT §15); coexiste
    com o `relationships` genérico (inspeção binária por registro), deixando
    a decisão de bloqueio por razão de massa para o alerta `warn`.
    Justificativa: FK órfã é sintoma
    de dimensão ainda não sincronizada (ex: fornecedor novo no fato antes
    da próxima carga de `dim_fornecedor`), não necessariamente erro de
    dado — bloquear penalizaria o pipeline por condição transitória e
    esperada em cargas incrementais.
4. `dbt build` (run + test) é o comando padrão de execução do Gold.
   Falhas de teste com `severity: error` (schema estrutural `not_null`,
   `unique`) bloqueiam a promoção; falhas com `severity: warn`
   (integridade referencial, item 3a) são reportadas no Data Quality
   Report sem bloquear.

Consequências:
- Todo novo fato Gold exige `schema.yml` com `relationships` antes de
  ser considerado completo — checklist de revisão técnica atualizado.
- Volume de quarentena Gold é observável via `{entidade}_quarantine`,
  alimentando o Data Quality Report (mesmo princípio do Silver,
  ADR-015).
- `dbt build` como gate único simplifica CI futura (Sprint 9): um
  comando, falha estrutural = pipeline vermelho, falha referencial =
  alerta observável sem bloqueio.

---

ADR-023
Título: Silver sem caminho de carga — transform.py ausente nas três fontes

Status:
Aceito

Contexto:
O fechamento da Sprint 3 aprovou o item "Pipeline Silver" do
`BACKLOG.md` com base na existência do motor: `silver.py`
(orquestração dedup + gate + persistência), `quality.py` (schemas
Pandera) e os testes (44 na época). Verificação contra o repositório
real revelou que **não há caminho de chamada que transforme Bronze →
Silver**:

1. Não existe `transform.py` em nenhuma fonte (`pipeline/camara`,
   `pipeline/senado`, `pipeline/transparencia`).
2. `carregar_tabela_silver` (`silver.py:226`) só é **definida**, nunca
   invocada — `grep` não encontra chamada em lugar algum.
3. O DAG (`pipeline_dags/pipeline_dag.py:19`) expõe apenas
   `_executar_bronze`; não há task Silver.
4. `extract.py` por fonte produzem apenas registros Bronze
   (`CamaraBronzeDespesa`, `SenadoBronzeDespesa`, `CguBronzeEmenda`,
   `CguBronzeCartao`).
5. O único teste que toca o motor Silver (`test_quality.py`) o
   alimenta **manualmente com DataFrames**, não através de
   transformação de fonte.

Ou seja: a Sprint 3 entregou **contrato (schemas Pydantic/Pandera) +
gate de qualidade + persistência DuckDB**, mas nenhum dado real
percorre o pipeline Silver ainda. O próprio `silver.py` antecipa o
ponto de entrada inexistente no docstring: "os `transform.py` por
fonte são os pontos que chamam estas funções com os DataFrames
Bronze". Causa raiz: fechamento baseado na existência do motor, sem
verificação de que havia um caminho de chamada real.

Consequência transversal: qualquer sprint futura que dependa de
"Silver funcionando" (incluindo a própria Sprint 4/Gold) precisa
tratar essa lacuna como pré-requisito explícito, não implícito — é o
que a Onda 1/Trilha B da Sprint 4 faz (ver ADR-018/019/022).

Decisão:
1. Os três `transform.py` (Câmara, Senado, CGU — emenda + cartão)
   entram como **pré-requisito da Onda 1 da Sprint 4**, absorvendo o
   gap da Sprint 3. A contabilidade é feita por nota corretiva no
   `BACKLOG.md`/`PROJECT_CONTEXT.md`, não por reabertura cerimonial da
   Sprint 3.
2. Interface comum obrigatória para os três módulos (evita três
   implementações divergentes):
   - Chamam `pipeline/normalize.py` (ADR-016) para parsing de datas,
     valores pt-BR e CNPJ/CPF.
   - Constroem o DataFrame Silver unificado por entidade e chamam
     `carregar_tabela_silver(df, tabela, run_id, chaves_dedup=...,
     campos_criticos=...)` (`silver.py:226`).
   - Chaves de negócio por entidade (ADR-014):
     - `silver_despesa` → `["fonte", "cod_documento"]`
     - `silver_emenda` → `["ano", "codigo_emenda"]`
     - `silver_cartao` → chave a confirmar na implementação (o `id`
       nativo da CGU não é propagado à Silver; a dedup da camada
       repassa a chave via `chaves_dedup`, ver ADR-013/schema).
   - Campos críticos para o percentual de nulos reportado no DQ
     Report (ADR-015) também por entidade.
3. `silver_despesa` unifica Câmara e Senado: a tabela recebe a coluna
   `fonte` (`'camara'`/`'senado'`) e as colunas canônicas do schema
   Pandera (`schema_silver_despesa`); mapeamento dos campos divergentes
   entre as duas fontes (ex: `nome_fornecedor`/`fornecedor`) é
   responsabilidade do `transform.py` de cada uma.
4. `pipeline_dag.py` ganha a(s) task(s) Silver **depois** que os
   `transform.py` existirem (item derivado no BACKLOG) — sem isso, o
   gap se repete: motor pronto, nada chamando. A task Bronze
   permanece como hoje.
5. O Gold (dbt, ADR-018) só consome tabelas Silver quando a trilha de
   carga estiver operante; models dbt escritos antes disso (Trilha A:
   `dim_data`, `dim_orgao`) são independentes de `silver_*` populada.

Consequências:
- A Sprint 4 passa a cobrir explicitamente o caminho Bronze → Silver
  → Gold de ponta a ponta para as três fontes.
- `BACKLOG.md`/`PROJECT_CONTEXT.md` recebem nota corretiva sobre o
  item "Pipeline Silver" da Sprint 3 (motor apenas, carga pendente).
- Testes de transformação fonte-a-fonte passam a existir (novos
  `transform_test` por fonte) — o `test_quality.py` atual testa o
  motor, não o caminho.
- Risco residual: chave de dedup de `silver_cartao` a confirmar na
  implementação (ponto 2) — não bloqueia a Onda 1, pois
  `silver_cartao` não alimenta os models da Trilha A.

---

ADR-024
Título: Paridade semântica de `silver_parlamentar` entre Câmara e Senado —
legislatura derivada por calendário e taxonomia normalizada de situação

Status:
Aceito

Contexto:
A Onda 2 cobriu Câmara e Senado na mesma tabela `silver_parlamentar`
(chave dedup composta `(fonte, id_parlamentar, data)`, ADR-020). Revisão
técnica pós-cobertura identificou que o schema unificado partiu do
payload da Câmara e dois campos que alimentam o SCD2 de `dim_parlamentar`
não têm paridade semântica quando o Senado entra:

1. **`id_legislatura` incompatível por fonte — não é bug de mapeamento.**
   A Câmara informa a legislatura **vigente** (`ultimoStatus.idLegislatura`);
   o Senado informa a **primeira do mandato** (`Mandato.`
   `PrimeiraLegislaturaDoMandato.NumeroLegislatura` — mandato de 8 anos,
   duas legislaturas). Campos que medem coisas diferentes no mesmo lugar;
   pior: o fallback hard-coded `0` do Senado chegava à Silver como linha
   **válida** (doc e schema antigos diziam "cai no gate", mas não havia
   `gt(0)`), gerando dimensão com legislatura 0.
2. **`situacao` usa taxonomias diferentes por fonte.** Câmara: situação de
   exercício em `ultimoStatus` (ex: "Exercício", "Licença"); Senado:
   descrição de participação no mandato (ex: "Titular", "Suplente"). Os
   vocabulários não se comparam e não é possível derivá-los por cálculo —
   só por um de-para explícito e documentado.

O propósito do SCD2 é rastrear a troca de partido/status no tempo (RF-11);
um atributo de histórico assimétrico entre Câmara e Senado quebra a
semântica da dimensão.

Decisão:
1. **Legislatura derivada por calendário** (opção (a) da revisão):
   `pipeline/parlamento.py` centraliza o calendário das legislaturas federais
   (54ª–58ª, intervalo contínuo desde 2011; dado estável e público);
   `silver_parlamentar.id_legislatura` é calculada do **calendário a partir
   de `data`** (as-of do snapshot) nos dois transformadores, nunca copiada da
   API.
   - O valor bruto da API é preservado em `id_legislatura_fonte` (auditoria,
     nullable) — inclusive o `0` do Senado deixa de injetar dado falso na
     dimensão e vira só marcador de auditoria.
2. **Gate Pandera com `Check.gt(0)` em `id_legislatura`** (bug
   independente da decisão acima, corrigido já): data fora do calendário
   (ex: ano 2000) → legislatura não resolvida → `id_legislatura=0` →
   **quarentena**, não linha válida. A `data_status` é o as-of e o calendário
   cobre o histórico 2015+ (o gate `nao_anterior_a(2015)` já isola
   o absurdo), reforçando a paridade.
3. **Taxonomia normalizada de `situacao`** com de-para versionado e
   **dois campos**:
   - `situacao_bruta`: valor original da fonte (rastreável, auditável).
   - `situacao_normalizada`: enum comum de `pipeline/parlamento`
     (`ativo`, `licenca`, `afastado`, `fim_mandato`, `nao_mapeado`).
   - De-para por fonte em tabela explícita (`_DE_PARA_SITUACAO` em
     `pipeline/parlamento.py`, chaves `camara`/`senado`), versionada com
     teste; vocabulário não catalogado → sentinela `nao_mapeado` (nunca
     NULL silencioso, auditável pelo bruto).
   - Não estende de-para inline em transformador: vocabulário novo entra em
     `pipeline/parlamento.py` com teste.
4. `schema_silver_parlamentar` (quality.py) reflete:
   - `id_legislatura` `int64` + `gt(0)`.
   - `id_legislatura_fonte` `Int64` nullable (bruto).
   - `situacao_bruta` nullable; `situacao_normalizada` not-null `isin`.

Consequências:
- `silver_parlamentar` ganha `id_legislatura_fonte`, `situacao_bruta` e
  `situacao_normalizada` e perde `situacao` — quebra de schema em tabela
  ainda não consolidada em produção (Onda 2 não materializada no Gold), sem
  impacto operacional.
- O histórico SCD2 de `dim_parlamentar` passa a comparar Câmara e Senado com
  semântica comum de legislatura e de situação — evitando viés
  Câmara×Senado nos atributos rastreados por RF-11.
- `nao_mapeado` é sinal de vocabulário novo a catalogar: o Data Quality
  Report da Silver contabiliza (via `registros_quarentena` do gate `isin`,
  quando a regra captar) — ver ADR-015.
- O de-para depende do vocabulário real das APIs; uma primeira captura real
  pode trazer valores não catalogados → `nao_mapeado`, e devem ser
  adicionados ao de-para com teste na sequência (ação registrada no
  BACKLOG, Onda 2).

---

<!-- Continue with further ADRs -->

ADR-025
Título: Poder Executivo genérico como órgão do portador CPGF e materialização
inaugural de `dim_unidade_gestora`

Status:
Aceito

Contexto:
O `fact_cartao_cpgf` (ADR-012) exige `id_orgao` e `id_unidade_gestora` NOT
NULL no contrato (gold.py:183). Ao implementarmos a Onda 3 do Gold, dois vazios
de projeto vieram à tona:

1. **A CGU não expõe órgão no grão de cartão.** Cada transação nasce com
   `unidadeGestora.codigo`/`nome` (ADR-010/012), mas não há vínculo direto
   órgão→transação; o portador do CPGF é, por natureza, servidor público
   federal do **Poder Executivo**. Não existe "órgão" no grão para casar por
   chave natural — a `dim_orgao` (seed) só tem CD/SF como casos institucionais.
   A tentação de literal `id_orgao = 3` viola o ADR-022.1
   (resolução por sigla, nunca literal de id).
2. **`dim_unidade_gestor` era schema-only (BACKLOG, Onda 2).** Sem requisito
   funcional, nenhuma fonte tinha sido materializada. Com o fato, a fonte
   existe no grão (a própria CGU) e o contrato exige a FK NOT NULL — a dimensão
   passa a ser necessária e populada pelas UGs observadas.

Decisão:
1. **Poder Executivo genérico por construção (ADR-022.1-compliant).** O seed
   `dim_orgao` ganha `3,Executivo,Poder Executivo,EX,,`. A ponte efêmera
   `cartao_unidade` resolve `id_orgao` por JOIN em `dim_orgao.sigla = 'EX'`
   (mesmo padrão do `desp_orgao`/`emenda_autor_orgao` — sem literal de id).
   Se a sigla `EX` sumir da dimensão (lag/dessincronização), `id_orgao` sai
   NULL na ponte e a transação vai à quarentena `orgao_nao_resolvido`
   (ADR-018/022) — nunca NULL silencioso.
2. **Materialização inaugural de `dim_unidade_gestor`** a partir do grão de
   `silver_cartao` (CGU): distinct por `unidade_gestora_codigo`, chave natural
   composta `(fonte_origem='CGU', codigo)` (ADR-010.3 — nunca codigo isolado),
   `gestao` permanece NULL (campo específico do SIAFI) e o `nome` é consolidado
   por `max`. O `id_orgao` da UG resolve pelo mesmo JOIN `EX`. A dimensão
   passa de schema-only para ativa (BACKLOG Onda 2 → Onda 3).
3. **Contrato e quarentena.** `FactCartaoCpgf` (gold.py) já requer
   `id_unidade_gestora` NOT NULL e `id_fornecedor` nullable. A quarentena por
   construção (ADR-018) cobre `orgao_nao_resolvido`,
   `unidade_gestora_nao_resolvida` e `data_nao_resolvida` (fora do horizonte
   de `dim_data`); fornecedor NULL NÃO gera quarentena — o lag fica observado
   pelos `fk_orphan_pct`/`relationships` do fato (ADR-022.3a).

Consideração rejeitada:
- **Literal `id_orgao = 3` na resolução** (ex.: por `WHERE` na ponte ou
  `join` com valor fixo): viola o ADR-022.1 e cria um cabo de dependência
  invisível entre o SQL e a seed. A resolução por sigla `EX` mantém a paridade
  com `desp_orgao`/`emenda_autor_orgao` e degrada graciosamente para a
  quarentena quando a dimensão regride.

Consequências:
- `dim_unidade_gestor` deixa de ser schema-only e vira modelo Gold executado;
  os builds das demais suítes agora criam uma `silver_cartao` vazia e
  selecionam a dimensão (atualizado nos testes `test_gold_despesa.py` e
  `test_gold_scd2_adr017.py`).
- O seed `dim_orgao` passa a ter três linhas; os testes de regressão dos fatos
  existentes observam `[("CD",1),("SF",2),("EX",3)]`.
- Como a UG da transação alimenta a própria dimensão,
  `unidade_gestora_nao_resolvida` só é alcançada em dessincronização entre
  builds (lag da dimensão), não por ausência na fonte — exatamente o cenário
  de ADR-022.1 coberto por teste.
- `id_fornecedor` NULL é comportamento legal do contrato (ADR-012); quando o
  estabelecimento não tem CNPJ/CPF resolúvel na dim, o fato registra NULL e o
  volume/razão é quantificado pelos testes percentuais `fk_orphan_pct`
  (ADR-022.3a).

---

ADR-026
Título: Fronteira de escrita dbt ↔ Python/ML no Gold Layer (Sprint 5)

Status:
Aceito

Contexto:
A Sprint 4 (ADR-021) deixou como placeholder consciente as 5 tabelas Gold
que dependem de ML/NetworkX — `risk_scores`, `expense_outliers`,
`network_edges`, `network_nodes`, `politician_similarity` — e nenhuma
existe no disco ainda (BACKLOG item 217). ADR-018 estabelece dbt como a
única forma regular de escrita no Gold. RF-07 exige lineage automático
via `dbt docs`. `pyproject.toml` já inclui scikit-learn e NetworkX no
grupo `analytics`; o adapter `dbt-duckdb` instalado suporta materialização
`language: python`, tornando viável — mas não obrigatório — rodar ML dentro
do próprio dbt.

Três opções foram avaliadas:
- **A** — Python escreve em schema intermediário `ml_staging` (DuckDB);
  dbt consome como source e materializa o Gold final via CTAS.
- **B** — Python escreve direto nas 5 tabelas Gold, fora do dbt.
- **C** — Os 5 models viram models dbt `language: python`, rodando
  sklearn/NetworkX dentro do próprio DAG do dbt.

Decisão:
Adotar **Opção A**.
1. Python (`pipeline/analytics/`) escreve **exclusivamente** no schema
   `ml_staging` (DuckDB); nenhum outro processo — Airflow direto, scripts
   ad-hoc, dbt — escreve nesse schema (single-writer, mesmo princípio do
   ADR-018 aplicado ao Gold).
2. dbt consome `ml_staging.*` como `source()` (nova entrada em
   `sources.yml` mapeada para `schema: ml_staging`) e materializa
   `risk_scores`, `expense_outliers`, `network_edges`, `network_nodes` e
   `politician_similarity` como models Gold regulares, com `schema.yml`
   e testes nativos (`not_null`, `relationships` contra
   `dim_parlamentar`/`dim_fornecedor` e `fk_orphan_pct` com
   `severity: warn` — ADR-022.3a).
3. Opção C fica registrada como alternativa avaliada e descartada nesta
   sprint — **não** como item de backlog para POC. Reabertura futura
   exige novo ADR de superseding com justificativa própria.

Consequências:
- Preserva ADR-018 (dbt como single-writer do Gold) e RF-07 (lineage
  completo em `dbt docs`) sem exceção.
- Introduz um hop Python→DuckDB→dbt por tabela — custo aceitável em troca
  de testabilidade dbt-nativa.
- Treino e serialização de modelo (Isolation Forest, KMeans/DBSCAN,
  PageRank/NetworkX) permanecem em Python puro, fora do grafo de lineage
  do dbt — apenas o *output* tabular entra no lineage.
- `ml_staging` exige contrato de schema próprio (mínimo: chaves para join
  com dimensões Gold) — detalhado nos ADRs de features/scores desta mesma
  sprint.
- A entrada `ml_staging` no `sources.yml` do dbt passa a existir (hoje
  inexistente).

---

ADR-027
Título: Fórmulas explícitas dos 5 scores individuais de risco (§9)

Status:
Aceito
(Nota 08/10/2026, ADR-062: alteração parcial — o
`supplier_dependency_score` passa de média simples de `dep_f` para
média ponderada por `v_pf / V_p`, e um 6º score (`V`, volume por
pares) é adicionado. As demais fórmulas permanecem intocadas.)

Contexto:
ADR-003 formalizou o `risk_index` composto (média ponderada, pesos 0.2
uniformes) mas remeteu os 5 scores individuais a §9/PROJECT_CONTEXT.md
sem fórmula fechada. Cada índice deve ser documentado matematicamente no
`ADR.md` (§9). A Sprint 5 implementa `risk_scores` — sem fórmula por score,
o mesmo score pode ser calculado com semânticas diferentes entre Onda 3
(rede) e Onda 4 (scores), gerando quebra silenciosa de consistência.
Também fecha o ciclo de rastreabilidade do §9: os scores são features
registráveis na Feature Store (ADR-028) e alimentam o `risk_index`.

Nomenclatura adotada:
- `p`: parlamentar; `P`: conjunto de todos os parlamentares.
- `f`: fornecedor; `F_p`: fornecedores do parlamentar `p` no período.
- `v_{p,f}`: valor gasto por `p` com `f` no período; `V_p = Σ_{f∈F_p} v_{p,f}`.
- Normalização Min-Max: `norm(x) = (x − min_X(x)) / (max_X(x) − min_X(x))`
  no universo `X` do período — refeita por execução da Sprint 5
  (estado transitório para `risk_index` de produção, revisada no ADR-029).

Decisão:
1. **`supplier_concentration_score`** = `hhi_p` já formalizado na Onda 3
   (ADR-021, `supplier_concentration`):
   `hhi_p = Σ_{f∈F_p} (v_{p,f} / V_p)²`.
   Score = `norm(hhi_p)` sobre todos os parlamentares do período.
2. **`political_exposure_score`** mede exposição a fornecedores
   compartilhados: para cada fornecedor `f`, `n_f = |{p ∈ P : v_{p,f} > 0}|`
   (número de parlamentares que usam o fornecedor). Para `p`:
   `exposure_p = média_{f∈F_p} (n_f − 1)`. Score = `norm(exposure_p)`.
   (Fornecedor usado por 1 parlamentar → contribuição 0; quanto mais
   compartilhado, maior a exposição.)
3. **`supplier_dependency_score`** mede o quão dependente o fornecedor é
   de poucos parlamentares (concentração por fornecedor — HHI do lado do
   fornecedor, granularidade pendente no BACKLOG item 173):
   `dep_f = Σ_{p∈P} (v_{p,f} / (Σ_{p'∈P} v_{p',f}))²`.
   Para `p`: `dependency_p = média_{f∈F_p} dep_f`. Score = `norm(dependency_p)`.
4. **`expense_anomaly_score`** usa a definição formal de anomalia (§10,
   ADR-002 — ≥2 dos 6 critérios): `a_p = |{despesas d de p : anomalia(d)}| /
   |{despesas de p}|`. Score = `norm(a_p)`.
   O Isolation Forest entra como um dos 6 critérios (score < −0.1,
   contamination = 0.05), não como score isolado — coerente com ADR-002.
5. **`network_influence_score`** = PageRank no grafo bipartido
   parlamentar↔fornecedor (arestas = valor gasto): `pr_p` = valor de
   PageRank do nó parlamentar (NetworkX, Onda 3). Score = `norm(pr_p)`.

Score agregado final (ver ADR-003):
`risk_index_p = Σ_{i=1..5} w_i · score_i(p)`, `w_i = 0.2` (baseline,
revisão na Sprint 5 — ADR-029).

Consequências:
- `risk_scores` (tabela) tem como grão `(período, id_parlamentar)` e as 5
  colunas `{score}_{tipo}` + `risk_index` — fecham §7/§9.
- Cada score vira feature registrável na Feature Store (ADR-028) com
  `fórmula` apontando para esta seção.
- O `expense_anomaly_score` depende da Onda 2 (Isolation Forest) e o
  `network_influence_score` da Onda 3 (PageRank) — ordem de ondas
  coerente com a Onda 4 (scores) consumindo as anteriores.
- Min-Max por período é dependente do universo de dados de cada carga;
  a estabilização dos pesos/controles é responsabilidade do ADR-029.

---

ADR-028
Título: Contrato da Feature Store — `ml_feature` e `registry.yaml` validável

Status:
Aceito

Contexto:
PROJECT_CONTEXT.md §9 documenta que a normalização Min-Max dos scores
e as features associadas devem registrar-se na Feature Store
(`docs/data/ml_feature.md`). Hoje `feature_store/registry.yaml` é um
scaffold vazio (`features: []`), e `ml_feature.md` apenas lista os
campos (nome, descrição, fórmula, origem, tipo, última atualização,
consumidores) sem contrato validável. Sem schema, o primeiro score
calculado na Sprint 5 (Onda 4) nasceria sem features rastreáveis —
violando o propósito do registro (que feature alimenta qual score e de
onde veio).

A Sprint 5 produz features de natureza variada: agregados puros
(`supplier_concentration.hhi`), derivados de ML (Isolation Forest score,
PageRank), composições (`risk_index`) e funções de normalização
(`norm(x)` Min-Max). O contrato precisa distinguir `feature` (valor cujo
grão não persiste em `ml_staging`/Gold) da `função derivada` (fórmula
reutilizada que produz features).

Decisão:
1. **Schema validável em Pydantic** (`pipeline/features.py` —
   `Feature`, `FeatureRegistry`), validando `feature_store/registry.yaml`
   na carga e em testes; os metadados passam a ter fonte única e
   validável (o YAML é a fonte de verdade, não texto livre do md).
2. **Campo `categoria` obrigatório** — enum `FeatureCategoria`:
   `agregado`, `ml`, `composicao`, `funcao`. O registro aceita os 4;
   só `funcao` não persiste em tabela Gold (fórmula reutilizável, ex:
   `minmax`, `regra_anomalia`) — as demais exigem `tabela` de origem.
3. **Campos mínimos por feature** (fecham `ml_feature.md`):
   - `nome` (snake_case, único no registry).
   - `descricao` (português).
   - `formula` (referência a ADR/seção ou expressão).
   - `origem` (camada/tabela fonte — convenção `bronze_*`, `silver_*`,
     `ml_staging.*`, `fact_*`, `calculado`).
   - `tipo` (tipo Python/duckdb).
   - `categoria` (enum acima).
   - `ultima_atualizacao` (data ISO; `null` até ser calculada).
   - `consumidores` (lista de tabelas/models/features que consomem —
     ex: `risk_scores`, `risk_index`).
4. **`registry.yaml` reescrito em formato policial** — parse YAML→Pydantic
   sem transformação manual (o scaffold `features: []` preservará a
   estrutura flat com lista).
5. **Teste obrigatório** (`tests/pipeline/test_features.py`): o registry
   do repo valida no Pydantic e toda feature de `categoria != funcao`
   possui `tabela` não vazia — evita feature órfã.

Consequências:
- Feature Store vira infraestrutura ativa a partir da Onda 1 —
  `pipeline/features.py` + teste; nada de "registro após o cálculo".
- As 5 fórmulas do ADR-027 e o `norm(x)` entram como primeiras entradas
  do registry (`risk_index` como `composicao`, `norm`/`regra_anomalia`
  como `funcao`).
- O contrato reutiliza o padrão Pydantic do projeto (schemas Bronze/
  Silver/Gold) e valida o YAML também em CI.
- `ml_feature.md` passa a referenciar o contrato em vez de ser a fonte
  dos campos.

---

ADR-029
Título: Revisão dos pesos do `risk_index` — quando ocorre e com quais critérios

Status:
Aceito

Contexto:
ADR-003 fixou pesos uniformes w_i = 0.2 (baseline da Sprint 0B) com
revisão prevista para a Sprint 5 "com base em validação empírica". A
Sprint 5 agora está aberta (ADR-026/027/028), mas os dados reais de
despesa/emendas (Sprint 6.5 — validação end-to-end) ainda **não existem
no ambiente**: o DuckDB de produção nunca foi populado. Revisar pesos "na
sprint 5" literalmente significaria calibrar com dados sintéticos/fixture,
cujo sinal não reflete a população real de parlamentares/fornecedores.

Este ADR decide **quando** a revisão ocorre e **quais critérios** ela usa,
antecipando que uma revisão indisciplinada entre as ondas 3 e 4 mudaria a
escala de cada score sem documentação.

Decisão:
1. **Os pesos 0.2 permanecem o baseline durante toda a Sprint 5.**
   `risk_index` é implementado com pesos configuráveis
   (`config/analytics.yaml` → `risk.pesos`, fonte única ADR-008) — a
   composição usa os pesos de config, não constantes no código.
2. **A revisão de pesos (superseding/amendment do ADR-003-029) é um
   evento pós-Sprint 6.5**, não da Sprint 5: efetiva quando existir
   histórico real de pelo menos 1 ciclo completo de carga (período
   ≥ 12 meses com fact_despesa publicado) no DuckDB Gold. Documentado em
   ADR próprio (amendment de ADR-003) com:
   - distribuições empíricas de cada score (norm Min-Max, §9/ADR-027);
   - análise de sensibilidade: variação do `risk_index` per-parlamentar
     por peso (lado robustez);
   - feedback da persona Analista de Controle (validação de face, ranking
     de risco qualitativo contra casos conhecidos).
3. **Regras de transição de peso registradas no ADR**: pesos só mudam por
   ADR de amendment; uma mudança exige (a) nova normalização Min-Max
   recalculara no mesmo período e (b) dataset de scores versionado —
   reprodução de ranking histórico `risk_index` antes/depois para medir o
   impacto na comparação de perfil de risco ao longo do tempo.
4. Enquanto houver pesos configuráveis, **nenhum peso pode ser alterado
   por operação manual** em produção sem ADR aprovado (mesmo princípio de
   ADR-003 "não reajustar contamination sem ADR"; ADR-002).

Consequências:
- Semanticamente, `w_i = 0.2` deixa de ser "temporário até a Sprint 5" e
  passa a ser "baseline vigente até consolidação pós-Sprint 6.5".
- `config/analytics.yaml` ganha a chave `risk.pesos` (validation Pydantic
  vira checklist de DQ); o teste da Onda 4 garante que `sum(pesos) == 1`.
- A Sprint 5 (Onda 4) entrega `risk_scores` completo e estável com o
  baseline — sem risco de rework por calibração prematura.
- A revisão empírica fica amarrada a dado real (não fixture), em linha com
  o fluxo de ADRs que mitigou o erro do ADR-023 (fechamento sem dado real).

---

ADR-030
Título: Materialização e atualização do grafo NetworkX —
`network_edges`/`network_nodes` (Onda 3)

Status:
Aceito

Contexto:
A Onda 3 da Sprint 5 constrói o grafo bipartido parlamentar↔fornecedor
(aresta = valor gasto; nós = parlamentares e fornecedores, com `PageRank`
e centralidade como features). O output alimenta `network_influence_score`
(ADR-027.5) e `politician_similarity` (§7). Conforme ADR-026, o produto do
ML/rede é escrito em Python em `ml_staging` e materializado como models
dbt Gold (`network_edges`, `network_nodes`). Falta decidir a estratégia de
atualização: **recálculo total por execução** vs. **atualização
incremental**.

Características que constrangem a decisão:
- O grafo é **global**: listas/centralidades/PageRank dependem do grafo
  completo do período — não há subgrafo incremental com semântica idêntica
  sem aproximação (PageRank é computado sobre o grafo inteiro).
- DuckDB embarcado (ADR-001): volume da carga parlamentar+fornecedor é
  pequeno (CD ~594 deputados + SF ~81 senadores + fornecedores; arestas na
  ordem de milhares a dezenas de milhares por período) — recálculo total
  tem custo trivial nessa escala.
- Reprodutibilidade RF-12 exige `run_id` por carga; um recálculo total
  chaveado por `run_id` é deterministicamente reproduzível; incremental
  exigiria versionar quantas arestas mudaram e re-convergir centrais
  globais sem garantia de idempotência simples.

Decisão:
1. **Recálculo total do grafo por execução do pipeline**, chaveado por
   `(run_id, periodo)` nas tabelas `ml_staging.network_edges`/
   `ml_staging.network_nodes` — sem estado incremental persistido entre
   execuções. A DAG da Sprint 5 ganha task Python `executar_ml_rede`
   (após `executar_silver`), que re-le o Gold (`fact_despesa`,
   `dim_parlamentar`, `dim_fornecedor`), reconstrói o grafo completo e
   escreve as duas tabelas de staging.
2. **Models dbt** `network_edges`/`network_nodes` (Gold) fazem clean-slate
   sobre `ml_staging` do run id da execução, sem incrementar — consistentes
   com ADR-026 e com o materializado `table` das demais analytics (§7,
   ADR-021). O build Gold é `dbt build` do run corrente.
3. **Volume como gate futuro**: o parâmetro de corte para reavaliar
   incremental é quando o custo de um recálculo (ou o tempo da DAG) exceder
   limite definido empiricamente — registrado em `config/analytics.yaml`
   (`rede.limite_ares_tas_recorte` — arestas acima do qual o recálculo
   dispara alerta de custo no DQ Report, sem bloquear). Passou do limite
   com notificação → ADR de superseding reavalia incremental (não é
   decisão às cegas).
4. **Sem persistência entre execuções de grafo em memória**: cada execução
   reconstrói em memória exclusivamente no processo da task; nenhuma
   versão anterior de `network_*` é "atualizada" — substituição íntegra via
   `run_id` mais recente.
5. **`politician_similarity`** deriva do mesmo grafo do run corrente
   (comunidades/similaridade), compartilhando o staging — mesmo ciclo de
   vida (recálculo total).

Consequências:
- `network_influence_score` (ADR-027.5) fica deterministicamente
  reproduzível por `run_id` — alinhado à RF-12 e ao padrão idempotente que
  já adotamos no SCD2 e na aggregation (ADR-020, ADR-021).
- Custo por execução aceito: a escala atual torna incremental um
  desperdício de complexidade sem ganho de correção semântica (PageRank
  global); o limite de arestas oferece disjuntor futuro dirigido por dado.
- Tabelas `network_edges`/`network_nodes` entram no lineage do dbt docs
  (RF-07) via ADR-026 — staging Python fora do lineage, resultado dentro.
- A nota de custo no DQ Report serve de insumo objetivo ao futuro ADR de
   superseding (evita a repetição do padrão de fechamento sem dado real —
   lição do ADR-023).

---

ADR-031
Título: Promoção de `data_quality_report` (Silver) à Gold para o
`GET /qualidade/relatorio`

Status:
Aceito

Contexto:
`ADR-015` (Sprint 3) persistiu o Data Quality Report em tabela estruturada
`data_quality_report` na Silver e previu que `GET /qualidade/relatorio`
(Sprint 6) consumiria a tabela "diretamente". `ADR-026` (Sprint 5),
posterior, fixou a fronteira de leitura da API: **read-only sobre o Gold**,
nunca Bronze/Silver/`ml_staging`. Ao abrir a Onda 3 da Sprint 6, constatamos
um buraco: `data_quality_report` não têm model Gold — é apenas source
declarada em `sources.yml` — e o endpoint previsto não teria Gold para ler.
Havia, portanto, tensão entre dois ADRs aceitos: "consumir diretamente"
(ADR-015) vs. "Gold-only" (ADR-026).

Decisão:
1. **Promover `data_quality_report` à Gold** com model dbt regular
   (`pipeline/gold/models/control/data_quality_report.sql`) que consome a
   source `silver.data_quality_report` e a materializa como Gold — o mesmo
   mecanismo da Opção A do ADR-026 (dbt consome source e materializa o Gold;
   precedente forte: `pipeline_runs` já é Gold e lê Bronze parquet no build,
   ADR-019). Nenhuma métrica nova: as colunas do relatório já são
   formalizadas pelo ADR-015 (contagem válidos/quarentena/dedup, regras
   violadas, percentual de nulos críticos, timestamp).
2. **`GET /qualidade/relatorio` lê a Gold**, como todo endpoint da Sprint 6.
   A API continua incapaz de ler a Silver (ADR-026 inalterado).
3. Esta decisão **supersede a interpretação literal de "consumir
   diretamente"** do ADR-015: "diretamente" passa a significar "diretamente
   da Gold promovida, sem reprocessamento nem parsing de HTML" — a fronteira
   de camada é a do ADR-026, mais recente.

Consequências:
- `data_quality_report` entra no lineage do `dbt docs` (RF-07) como os demais
  models Gold; a Silver continua sendo o produtor do relatório
  (`pipeline/silver.py`, single-writer).
- O contrato do endpoint herda as colunas do ADR-015; `regras_violadas`
  (lista serializada em JSON string na Silver) é desserializada no consumo.
- `schema.yml` do novo model declara `not_null` de `run_id`/`tabela`/
  totais; o selo de contrato pipeline→Gold→API (`tests/integration`) passa a
  construir o model no dbt real.
- Silver mantém-se inacessível à API; qualquer outro endpoint futuro que
  precise de dado Silver deve repetir o mesmo padrão de promoção, não
  estreitar a fronteira.

---

ADR-032
Título: Endpoints agent-ready (RF-05) — JSON semântico agregado, não espelho
dos endpoints de negócio

Status:
Aceito

Contexto:
A RF-05/§11 exige endpoints agent-ready (`/agent/parlamentar/{id}`,
`/agent/fornecedor/{cnpj}`, `/agent/anomalias`, `/agent/context`) que
retornem "JSON semântico para consumo por LLMs" — e a CU-07 define
`/agent/context` como "contexto semântico agregado". Ao abrir a Onda 4
constatamos que **não havia decisão sobre a composição desses payloads**:
`docs/architecture/ai_architecture.md` é um stub com as rotas; §11 não
descreve contrato. A matéria-prima está definida em artefatos separados:
Camada Semântica §8 (métricas com fórmula oficial, "nunca recalcular
inline"), §9/ADR-027 (5 scores + risk_index), ADR-028 (Feature Store).
Ondas 1–3 só leram Gold já existente; aqui a composição do payload é
decisão nova — este ADR a formaliza antes de implementar.

Decisão:
1. **Agent-ready ≠ espelho dos endpoints de negócio.** Os 4 endpoints
   retornam JSON aninhado, com rótulos semânticos (nomes legíveis, métricas
   nomeadas conforme a Camada Semântica §8, datas ISO) — desenhado para um
   LLM formular respostas, não para um componente chamar outra API.
2. **Mesma fronteira das Ondas 1–3:** leitura read-only do Gold (ADR-026).
   Métricas da §8 que dependem de fato são **agregados SQL sobre o Gold já
   materializado** (`fact_despesa`, `supplier_concentration`, `risk_scores`,
   `expense_outliers`) — mesmo padrão do `/fornecedores/{cnpj}` da Onda 2.
   Proibido recalcular análise/ML por request (ADR-030); o vocabulário
   segue a §8/§9/ADR-028.
3. **Escopo das métricas:** apenas as computáveis sobre tabelas Gold que
   existem hoje. `taxa_ausencia`/`indice_alinhamento` (§8) ficam **fora** —
   dependem de `fact_presenca`/`fact_votacao`, ainda inexistentes no Gold.
   `hhi` vem de `supplier_concentration` (grão ano×parlamentar); scores de
   `risk_scores` (período mais recente do parlamentar).
4. **Composição dos payloads** (definição exata nos schemas
   `api/schemas/agent.py`, `extra="forbid"`):
   - `/agent/parlamentar/{id}`: perfil vigente do SCD2 (ADR-020) +
     métricas §8 do parlamentar (`total_gasto`, `gasto_medio`,
     `num_transacoes`, `num_fornecedores`, `valor_maximo`, `valor_mediano`,
     `percentil_95`) + `hhi` recente + risco (`risk_index` e os 5 scores do
     período mais recente) + contagem de anomalias + top-5 fornecedores por
     valor.
   - `/agent/fornecedor/{cnpj_cpf_valor}`: perfil (`dim_fornecedor`) +
     agregados (`total_recebido`, `gasto_medio`, `valor_maximo`,
     `num_transacoes`, `num_parlamentares`) + top-5 parlamentares por valor.
     CPF exposto apenas como hash HMAC (ADR-011).
   - `/agent/anomalias`: **resumo agregado**, não a lista crua paginada —
     total, contagem por ano, contagem por critério disparado e top-10 por
     zscore (com nome do parlamentar).
   - `/agent/context`: **agregação sistêmica** (CU-07): métricas globais do
     Gold (total gasto, nº despesas/fornecedores/parlamentares/anomalias),
     períodos com dados, resumo do último relatório de qualidade e da última
     execução do pipeline. É o "retrato" pedido antes de investigar um caso.

Consequências:
- Payloads agent-ready e endpoints de negócio evoluem de forma
  independente: mudar um não quebra o outro (contratos próprios
  `extra="forbid"`).
- Métricas §8 permanecem com fonte única na tabela oficial (§8), mesmo
  quando re-materializadas por request como agregação sobre o Gold —
  nenhuma fórmula é reinventada no repo.
- `fact_presenca`/`fact_votacao` futuras podem ampliar o payload via
  amendment deste ADR, sem mudar a fronteira.
- Suíte: `tests/api/test_agent.py` + selo de contrato estendido validam os
  4 payloads contra o dbt real (200 honesto com staging/agregados vazios,
  bind das colunas de `risk_scores`/`supplier_concentration`/etc.).

---

ADR-033
Título: Pseudonimização de CPF aplicada na Silver (transform), não na Gold
(UDF) nem na Bronze

Status:
Aceito — corretivo do prompt de QA (Sprint 6.5); refina ADR-004/ADR-011.

Contexto:
ADR-004/011 definiram que CPF de fornecedor PF é pseudonimizado com
HMAC-SHA256, mas não fixaram a **camada** onde o hash é aplicado. Na
implementação, o hash acontecia na Gold via um plugin dbt (`pipeline/
gold/hmac_udf.py`, UDF `hmac_sha256_cpf` registrada no `profiles.yml`).
O prompt de QA apontou duas fragilidades dessa materialização no
modelo SQL:

1. Cada `JOIN`/`WHERE` textual comparando a coluna hasheada precisava
   chamar a UDF — re-hash no ponto de consumo, sujeito a inconsistência
   se a chave do ambiente não estivesse presente no build.
2. Os consumidores leem o dado "como está" na Gold; qualquer caminho
   analítico que não chamasse a UDF exporia o CPF cru.

Decisão:
1. **A pseudonimização passa a ocorrer uma única vez, na Silver, dentro
   do `transform.py` de cada fonte** (`pipeline/pseudonymize.py`:
   `pseudonymize_cpf`/`pseudonymize_cpf_column`). O valor hasheado é o
   que chega a `silver_despesa`/`silver_cartao`/`silver_emenda` e,
   portanto, o que o Gold consome.
2. **Gold repassa, nunca re-hasha.** Os models `dim_fornecedor`,
   `desp_fornecedor` e `cartao_fornecedor` fazem JOIN por igualdade
   direta do valor já hasheado; a UDF `hmac_sha256_cpf` e o plugin
   `hmac_udf.py` foram removidos (e o registro correspondente em
   `profiles.yml`).
3. **A chave é lida de `EnvSettings.cpf_hmac_secret_key` com leitura
   preguiçosa** (`_chave_ativa` com fail-fast): só é exigida quando o
   lote contém ao menos um CPF — cargas CNPJ-only não dependem do env.
4. **Bronze permanece com o dado bruto equivalente-público** (CPF de
   fonte pública) e a Silver é a fronteira de pseudonimização; o Gold e
   a API só expõem o hash (ADR-026 read-only preservado).

Condições de acesso ao Bronze (exigência do prompt de QA, BUG-002):
- **Acesso restrito — satisfeito.** O MinIO (object storage da camada
  Bronze) é exposto apenas em `127.0.0.1:9000/9001` (docker-compose.yml),
  nunca em interface pública; a rede interna `observatorio-net` isola o
  acesso entre serviços e `no-new-privileges` reduz privilégios do
  container. Nenhuma rota externa publica o MinIO.
- **Criptografia em repouso — NÃO implementada (dívida consciente).** O
  volume `minio_data` não tem criptografia em repouso configurada. A
  mitigação atual é o próprio pseudonimização na Silver + acesso restrito;
  criptografia em repouso (server-side do MinIO ou disco cifrado) fica
  registrada como item explícito no `BACKLOG.md` (Sprint 6.5).

Consequências:
- Fonte única de hash: a chave é lida uma vez por transform, com
  determinismo para os testes (seed do Gold carrega o hash esperado
  calculado com a mesma chave de teste).
- Remoção do acoplamento dbt↔UDF: builds do Gold não dependem de
  registro de plugin nem de `CPF_HMAC_SECRET_KEY` no ambiente de
  build.
- `dim_fornecedor.cnpj_cpf_valor` continua "CNPJ em claro OU hash do
  CPF OU NULL" (ADR-011) — sem hash-de-hash.
- Chave continua em `EnvSettings.cpf_hmac_secret_key` (ADR-004) com o
  mesmo plano de rotação; rotação exige re-materializar a Silver, não
  o Gold.
- Segurança do Bronze repousa em defesa em profundidade parcial:
  restrição de rede (satisfeita) + pseudonimização na Silver (satisfeita);
  a criptografia em repouso é débito conhecido e rastreado no BACKLOG.

---

ADR-034
Título: Estratégia de execução diária do pipeline — cron na VPS Oracle (sem CD via GitHub Actions)

Status:
Aceito

Contexto:
A Sprint 9 exige que o pipeline seja executado diariamente em
produção (PROJECT_CONTEXT.md §13, sprint_rules — "GitHub Actions
(CI/CD com execução diária)"). Duas opções foram avaliadas:

- Opção A — Schedule no GitHub Actions (`on: schedule`), rodando o
  pipeline completo em runner efêmero do GitHub.
- Opção B — Cron/systemd timer na própria VPS Oracle Cloud, disparando
  `docker compose --profile pipeline` localmente.

ADR-007 já decidiu explicitamente que "Pipeline sempre executa na
Oracle Cloud" e que o perfil `pipeline` (postgres + airflow-webserver
+ airflow-scheduler) é ativado apenas durante a execução do pipeline
diário, não continuamente. A Opção A contradiria essa decisão sem
justificativa nova: runners do GitHub Actions são efêmeros e sem
estado — não têm acesso a `./data` (Bronze/Silver/Gold persistidos em
DuckDB local) nem ao `minio_data` (volume Docker local), exigindo
transporte desses dados a cada execução (upload/download de
artefatos), o que reescreveria a estratégia de persistência já
implementada nas Sprints 2-4 sem ganho real.

Decisão:
1. Adotar a Opção B: `systemd timer` (preferencial sobre `crontab`,
   por integração nativa com logs via `journalctl` e melhor
   tratamento de falhas) na VPS Oracle, agendado para horário fixo
   diário (ex: 03:00 America/Sao_Paulo, fora do horário de pico de
   consultas à API/dashboard).
2. O timer executa uma sequência controlada por script
   (`scripts/run_pipeline_daily.sh`):
   a. `docker compose --profile pipeline up -d postgres
      airflow-webserver airflow-scheduler`
   b. Aguarda o scheduler disparar e concluir o DAG diário
      (`pipeline/dags/pipeline_dag.py`), com timeout configurável.
   c. `docker compose --profile pipeline down` ao término — os
      containers do perfil `pipeline` não ficam residentes,
      preservando o modelo de custo/recursos de ADR-007.
3. Dados persistidos (`./data/bronze`, `./data/silver`, `./data/gold`,
   `minio_data`) sobrevivem ao ciclo up/down, pois são volumes Docker
   montados fora dos containers efêmeros do perfil `pipeline`.
4. GitHub Actions permanece restrito a **CI** (testes, lint, secret
   scanning — Gates 1-4 da Sprint 9), sem responsabilidade de
   execução do pipeline ou de deploy automatizado a cada push. Não há
   CD no sentido estrito: a API/dashboard já rodam continuamente na
   VPS (ADR-007); a "execução diária" exigida pelo roadmap é batch
   agendado, não deploy.

Consequências:
- Nenhuma mudança na estratégia de persistência Bronze/Silver/Gold
  (ADR-001, ADR-007) — dados continuam locais à VPS.
- **O DAG deve declarar `schedule=None`** (sem `schedule_interval`): o
  agendamento é exclusivamente o timer systemd (script despausa + dispara
  o DAG). Com `schedule="@daily"` haveria DOIS relógios independentes
  (systemd + scheduler interno do Airflow) competindo e duplicando
  execuções — falha observada no backfill de 22/08/2026 e corrigida no
  `pipeline/dags/pipeline_dag.py` (ver teste `test_dag_configuracao_basica`).
- `scripts/run_pipeline_daily.sh` e a unit `systemd`
  correspondente (`observatorio-pipeline.timer` /
  `observatorio-pipeline.service`) passam a ser artefatos de infra
  versionados em `infra/`, com provisionamento documentado em
  `infra/cloud-config.yaml` e/ou guia de deploy do README.
- Falhas na execução diária exigem monitoramento externo ao GitHub
  Actions (o timer roda fora do GitHub) — observabilidade via
  `structlog` + logs do `systemd`/`journalctl`; alertas automáticos
  continuam fora do escopo do MVP (backlog futuro, já registrado em
  README §IV).
- GitHub Actions (`pipeline.yml`) precisa ser renomeado/reestruturado
  para refletir seu escopo real de CI (ex: `ci.yml`), evitando o nome
  `pipeline.yml` sugerir execução do pipeline de dados — ajuste a ser
  feito no item 1 da Sprint 9.
- Se o escopo evoluir para múltiplas VPS/réplicas, o cron local deixa
  de ser suficiente e exigiria um orquestrador externo - não é
  necessidade do MVP.

---

ADR-035
Título: Orquestração das ondas de ML no DAG - build Gold em duas fases
(core → analytics) com etapa Python entre elas

Status:
Aceito

Contexto:
O DAG `observatorio_pipeline` encadeava apenas bronze → silver →
gold(dbt). Os pontos de entrada das ondas de ML (`executar_carga_outliers`,
`executar_carga_ml_rede`, `executar_carga_ml_risco`) nunca eram invocados:
a task de Gold garantia o schema `ml_staging` VAZIO antes do build e o dbt
materializava os cinco models que leem `source('ml_staging', ...)` sobre
staging sempre vazio. Resultado observado em produção (ago/2026):
`expense_outliers`, `network_nodes`, `network_edges`,
`politician_similarity` e `risk_scores` nasciam vazias a cada execução -
páginas de Anomalias/Rede/Risco exibiam zero, e o "1 nó" da página de Rede
era o grafo sem arestas. Não era parâmetro de modelo: era fio de
orquestração solto (os docstrings das cargas já diziam "o ponto de entrada
da DAG" - a task é que não existia).

Decisão:
1. Dividir o build do Gold em DUAS fases com seletores dbt explícitos:
   `executar_gold_core` (`dbt build --exclude` dos cinco models analytics -
   dimensões, fatos e agregados puro-SQL como `supplier_concentration`
   permanecem aqui) e `executar_gold_analytics` (`dbt build --select` dos
   cinco models que leem `source('ml_staging', ...)`).
2. Nova task `executar_analytics` ENTRE as duas, chamando
   `pipeline/analytics_stage.executar_etapa_analytics(run_id)` - módulo
   compartilhado também por `scripts/run_e2e_local.py`. Lê o Gold core
   materializado (`fact_despesa`, `dim_data`, `supplier_concentration`)
   em modo read-only e escreve EXCLUSIVAMENTE em `ml_staging`, na ordem de
   dependência Onda 2 → 3 → 4.
3. Fronteira ADR-026 PRESERVADA: Python single-writer de `ml_staging`;
   dbt apenas consome como source; API segue read-only sobre o Gold.
   Nenhuma premissa anterior é violada - este ADR formaliza o fluxo que o
   ADR-026 (Opção A) já presumia ("os scripts de ML rodam como etapa
   separada") e que não havia sido cabeado.
4. Sem fatos promovidos, a etapa encerra sem escrever; os models analytics
   são materializados vazios (mesmo contrato da Fase 1 de test_gold_risk).
5. Guardrail: após o build analytics, `alertar_analytics_vazio` registra
   warning estruturado quando existem fatos no Gold mas alguma tabela
   analítica ficou vazia (sintoma exato do bug original).

Consequências:
- Cadeia passa a ser bronze >> silver >> gold_core >> executar_analytics
  >> gold_analytics; `tests/pipeline/test_dag.py` atualizado para as cinco
  tasks e a nova ordem.
- PageRank/similaridade passam a rodar a cada execução diária (recálculo
  total do ADR-030) - escala atual validada no backfill de ago/2026 (~9 mil
  despesas em segundos); o disjuntor de custo futuro permanece o ADR-030.
- `scripts/run_e2e_local.py` espelha as duas fases + etapa ML, então o E2E
  volta a validar o produto analítico completo, não só o relacional.
- Falha na etapa ML derruba apenas `executar_gold_analytics`; o Gold core
  (fatos/dimensões consumidos pelos endpoints de negócio da API) permanece
  com a última execução íntegra.

---

ADR-036
Título: Landing page institucional na raiz do domínio; Streamlit movido
para `/app/`

Status:
Aceito — amenda o roteamento definido em ADR-007 (decisão #2) e
PROJECT_CONTEXT.md §5/§11

Contexto:
ADR-007 (decisão #2) e PROJECT_CONTEXT.md §5 fixaram `/` (raiz) →
Streamlit como roteamento do Nginx. Na Sprint 10, uma landing page
estática (`site/index.html`) foi adicionada como vitrine institucional
do case para a banca avaliadora, servida pela raiz do domínio
(`observatorio-parlamentar.com.br/`), e o Streamlit foi movido para o
subcaminho `/app/` (`--server.baseUrlPath=/app` no container, WebSocket
via `proxy_http_version 1.1` + `Upgrade`/`Connection` no Nginx). Essa
mudança foi implementada e registrada em CHANGELOG.md, mas nunca
formalizada como ADR nem refletida em PROJECT_CONTEXT.md — divergência
identificada em auditoria de Revisor Técnico (Sprint 10, pós-release).

A landing page é puramente estática: não faz nenhuma chamada a `/api/`
nem a qualquer dado do Gold/Semantic Layer (auditado — nenhuma
ocorrência de `fetch(`, `XMLHttpRequest` ou `/api/` no HTML). Portanto
não fere a decisão de fundo do ADR-007/§5 ("Streamlit como camada de
apresentação exclusiva" refere-se à apresentação de *dados*, não à
existência de uma página de apresentação do projeto em si) — mas o
texto literal dos dois documentos ficou desatualizado.

Decisão:
1. Manter a landing page estática na raiz (`/`), servida diretamente
   pelo Nginx a partir de `/var/www/site` (sem upstream, sem proxy) —
   menor superfície de ataque possível para essa rota.
2. Streamlit passa a viver em `/app/` (com redirect 301 de `/app` para
   `/app/`), mantendo o Nginx como único reverse proxy na porta 443,
   conforme já decidido em ADR-007 (decisão #2 é amendada apenas no
   mapeamento de caminho, não na arquitetura de proxy único).
3. `/api/`, `/docs` e `/openapi.json` continuam roteados para a
   FastAPI sem alteração.
4. Amendar ADR-007 (decisão #2) e PROJECT_CONTEXT.md §5/§11 para
   refletir o novo mapeamento:
   - `/` (raiz) → landing estática (Nginx, sem upstream)
   - `/app/` → Streamlit (porta 8501)
   - `/api/`, `/docs`, `/openapi.json` → FastAPI (porta 8000)
   - `/minio/` → **não exposta** publicamente (ver nota de segurança
     no próprio `nginx/default.conf`; console MinIO restrita a
     `127.0.0.1:9001` + túnel SSH — atualização adicional em relação
     ao ADR-007 original, que prescrevia `/minio/` via proxy)

Consequências:
- Nenhuma mudança de código adicional é necessária — este ADR apenas
  formaliza uma decisão já implementada e testada em produção.
- PROJECT_CONTEXT.md §5 (diagrama de arquitetura) e §11 (se citar
  URLs) devem ser atualizados na próxima rodada de Documentador para
  citar `/app/` em vez de `/` para o dashboard.
- Links/documentação voltados à banca avaliadora (README) devem usar
  `observatorio-parlamentar.com.br/app/` ao referenciar o dashboard.
- Qualquer novo serviço de apresentação (ex: segunda landing page,
  status page pública) deve seguir o mesmo padrão: estático e servido
  direto pelo Nginx quando não precisar de dado dinâmico, evitando
  proxy_pass desnecessário.

---

ADR-037
Título: Deploy automático via GitHub Actions com self-hosted runner na VPS

Status:
Aceito

Contexto:
O projeto necessitava de deploy automático a cada merge na branch principal.
As alternativas avaliadas foram: (1) deploy via SSH-action a partir do
GitHub Actions cloud, (2) webhook simples na VPS, e (3) self-hosted runner
na VPS. A opção (1) esbarra no firewall da Oracle Cloud (Security List não
permite tráfego SSH de IPs externos sem configuração manual da VCN). A
opção (2) exigiria expor um endpoint HTTP na VPS e manter um servidor
webhook customizado. A opção (3) elimina a necessidade de portas externas
e permite que o workflow execute localmente na VPS.

Decisão:
1. Utilizar self-hosted runner (label: self-hosted, linux, arm64) rodando
   como serviço systemd na VPS, executado pelo usuário `opc` (nunca root).
2. O workflow `deploy.yml` dispara exclusivamente no evento `push` para
   `main` (não `pull_request`), garantindo que apenas merges aprovados
   disparam deploy.
3. Branch protection configurada em `develop` e `main` exigindo:
   - Status checks obrigatórios: Gitleaks, Ruff, pytest
   - Review obrigatório (≥1 aprovação)
   - Dismiss stale reviews ativado
   - `main` com enforce_admins (sem bypass para admins)
4. Runner registrado como GitHub App com permissão read-only de código
   (deploy key com write para push, mas o runner apenas faz pull).

Consequências:
- Deploy não depende de portas externas abertas na Oracle Cloud, eliminando
  superfície de ataque de rede.
- Self-hosted runner em repo público tem risco conhecido: workflows maliciosos
  poderiam executar código na VPS. Mitigado por: (a) trigger exclusivo em
  `push` a branches protegidas, (b) branch protection com review obrigatório,
  (c) runner como usuário não-privilegiado (`opc`).
- Runner requer manutenção: atualizações do GitHub Actions Agent devem ser
  monitoradas (o serviço reinicia automaticamente após updates).
- O diretório `observatorio-parlamentar.old` foi removido após validação de
  que nenhum segredo ou dado não versionado foi perdido.

---

ADR-038
Título: Padronização de motor de gráficos no dashboard — Altair + Plotly

Status:
Aceito

Contexto:
O dashboard hoje mistura `st.bar_chart` (default Streamlit, sem tema),
`matplotlib` inline (páginas 06 e 08) e Altair isolado (só página 11,
com estilo duplicado). Resultado: identidade visual inconsistente entre
páginas e nenhum reaproveitamento de tema. Adicionalmente, `ui.py` está
em 62% de cobertura — abaixo da média do projeto (93,53%) — e é o
módulo mais frágil frente ao gate de 80% (`fail_under`, `pyproject.toml`);
qualquer expansão de superfície de código sem teste correspondente arrisca
derrubar o gate.

Decisão:
1. Altair como padrão para gráficos estatísticos (rankings, séries
   temporais, barras) — já em produção na página 11, zero dependência
   nova.
2. Plotly como complemento cirúrgico, restrito a dois casos onde Altair
   é fraco: grafo de rede interativo (página 06) e gráfico radar
   (página 08). Nova dependência: `plotly>=5.22.0` no extra `dashboard`
   do `pyproject.toml` — nunca hardcoded em Dockerfile (ADR-006).
3. `dashboard/charts.py` — novo módulo com builders tematizados,
   consumido por 100% dos gráficos estatísticos do dashboard.
4. ECharts avaliado e descartado: visualmente competitivo, mas wrapper
   JS menos maduro no ecossistema Streamlit — motor duplo (Altair +
   ECharts) aumentaria a superfície de manutenção sem ganho
   proporcional para um projeto solo.
5. `matplotlib` permanece como dependência — **não é substituído**.
   Após a migração dos usos em gráficos (páginas 06 e 08, itens 2 e
   3), seu único uso remanescente é a exportação de tabelas em PDF
   (`ui.py`), fora do escopo de gráficos interativos desta decisão.
6. Página 06 (rede) continua renderizando sobre `network_nodes`/
   `network_edges` já materializados em Gold (ADR-030) — zero
   recálculo por request, tetos de performance do Gate 3/Sprint 7
   preservados; só o motor de renderização muda.

Consequências:
- +1 dependência (`plotly`) no extra `dashboard`.
- `dashboard/charts.py` passa a ser dependência de `ui.py` e de todas
  as páginas 02–07, 11.
- Migração de 100% dos gráficos fora da paleta é entregável
  obrigatório da Onda 2.
- Cobertura de `charts.py` (novo) e da superfície tocada em `ui.py`/
  `06_rede.py`/`08_ml.py` precisa de `AppTest` correspondente.

---

ADR-039
Título: Landing page consome dados agregados via API em runtime
(emenda ao ADR-036)

Status:
Aceito

Contexto:
O ADR-036 fixou a landing como estática (sem `fetch`, sem `/api/`),
justificando isso como redução de superfície de ataque. Na prática,
isso significa que o "Panorama" da landing mostra um retrato manual,
imutável entre re-gerações — hoje desatualizado (`ago/2026 · 8.983
despesas · R$ 4,57 mi`, quando produção já passa de 3,6 mi registros /
R$ 608 mi). Para um projeto cuja proposta de valor é justamente
transparência de dados públicos, uma landing institucional com números
defasados é uma tensão direta com o propósito do produto — e exigiria
disciplina manual recorrente (re-gerar o HTML a cada atualização
relevante do Gold) que não escala e tende a ficar esquecida.

Uma tentativa de implementação (`d0edcc1`, revertida) já provou o
caminho tecnicamente viável: landing e API estão na mesma origem
(`observatorio-parlamentar.com.br/` e `/api/` roteados pelo mesmo
Nginx), então não há problema de CORS; o rate limit já existente em
`/api/` (`10r/s` por IP, burst 20) cobre a rota sem configuração
adicional.

Decisão:
1. A landing passa a buscar dados via `fetch('/api/agregacoes/por-uf')`
   e `/por-partido` no carregamento da página, populando o Panorama
   com números reais do Gold.
2. **Fallback estático obrigatório** — se o fetch falhar (API
   indisponível, erro de rede, timeout), a landing mantém o conteúdo
   estático atual como conteúdo de fallback, nunca uma tela quebrada
   ou vazia. Isso preserva a landing como vitrine funcional
   independentemente do estado da API.
3. Superfície de ataque: a landing passa a depender do endpoint
   `GET /agregacoes/*`, que é **somente leitura, público, já exposto**
   para o dashboard consumir — não abre nenhuma rota nova, nenhum
   método de escrita, nenhuma superfície que já não existisse. O rate
   limit por IP já protege contra abuso. Avaliação: o incremento de
   risco é marginal frente ao ADR-007 original (API já pública), e não
   justifica manter dado desatualizado como troca.
4. Timeout curto no fetch (3s) para não degradar a percepção de
   carregamento da landing caso a API esteja lenta/fora.
5. `ADR-036` item 1 ("landing servida sem upstream, sem proxy")
   permanece verdadeiro para o **HTML/CSS/JS estático em si** — o
   Nginx continua servindo a landing diretamente de `/var/www/site`,
   sem proxy. O que muda é que o **JS da própria página**, já no
   navegador do usuário, faz uma chamada cliente-side à API pública
   — não é o Nginx proxying a landing através da API.

Consequências:
- Landing sempre mostra dados atuais do Gold, sem depender de
  re-geração manual.
- Fallback estático precisa ser mantido sincronizado periodicamente
  mesmo assim (para o caso de API fora do ar por período prolongado)
  — mas deixa de ser a fonte principal, só rede de segurança.
- Landing ganha uma dependência funcional (não crítica, dado o
  fallback) da API estar no ar.
- `site/index.html` deixa de ser 100% estático em sentido estrito
  — precisa de nota clara nisso em qualquer auditoria futura de
  superfície de ataque.
- OG image continua sendo gerada manualmente (esse artefato é para
  preview em redes sociais, não pode ser dinâmico por natureza do
  protocolo Open Graph).

---

ADR-040
Título: Contador global de visitas via backend

Status:
Aceito

Contexto:
A landing page do Observatório Parlamentar precisa de um contador de
visitas para medir audiência. As opções eram: (a) localStorage puro
(sem persistência real, contagem por dispositivo), (b) counter
global via backend com persistência em banco dedicado.

Decisão:
1. Criar endpoint `GET /contador/visitas` no FastAPI que incrementa
   e retorna contagem de visitas por dia.
2. Persistir em DuckDB dedicado (`data/analytics/visitas.duckdb`),
   separado do Gold read-only (ADR-026) — o endpoint de visitas
   pode escrever, o Gold não.
3. Tabela `analytics.visitas` com schema `(data DATE PRIMARY KEY,
   total BIGINT)` — granularidade diária permite série histórica
   futura sem custo extra.
4. Frontend deduplica por sessão usando `localStorage` com chave
   diária (`op_visit_counted_YYYY-MM-DD`) — primeira visita do
   dia incrementa, reloads subsequentes buscam sem incrementar.
5. Fallback silencioso: se a API estiver indisponível, o footer
   simplesmente não exibe o contador (nunca quebra a página).

Consequências:
- Contagem real de audiência (não por dispositivo/dispositivo).
- Depende da API estar disponível na landing (já depende para o
  Panorama dinâmico, ADR-039).
- DuckDB dedicado para escrita evita conflito com o Gold read-only.
- Granularidade diária é suficiente para métricas de audiência;
  se necessária granularidade por visita, schema pode ser expandido
  com coluna `timestamp`.

---

ADR-041
Título: Comparabilidade de período na Batalha Parlamentar

Status:
Aceito

Contexto:
A feature de Batalha Parlamentar (Página 12) compara dois
parlamentares lado a lado. Parlamentares com mandatos de duração
muito diferente distorcem métricas absolutas — um com 8 anos de
dados acumula muito mais gasto que um com 2 anos, mesmo com
comportamento similar.

Decisão:
1. Calcular a interseção temporal entre os períodos de dados de
   cada parlamentar (`janela_inicio`/`janela_fim` do endpoint
   `/agent/parlamentar/{id}`).
2. Exibir duas visões: "Total do mandato" (bruto) e contexto
   das métricas (sempre coerente com o período disponível).
3. Disclaimer visual (`st.warning`) quando a interseção cobrir
   menos de 75% do menor dos dois períodos, informando que
   valores totais não são diretamente comparáveis.
   Denominador = menor período: mede quanto do mandato MENOR
   é coberto pela interseção. Se o parlamentar com menos dados
   não está inteiramente na interseção, a comparação é enviesada.
   Exemplo: A=60 meses, B=36 meses, interseção=36 meses →
   36/36 = 100% (sem disclaimer, B está totalmente coberto).
   Exemplo: A=60 meses, B=42 meses, interseção=30 meses →
   30/42 ≈ 71% (disclaimer, 29% dos dados de B ficam de fora).
4. Utilitário `calcular_sobreposicao()` em `dashboard/comparacao.py`
   como função pura (dataclass `SobreposicaoPeriodo`), testável
   independentemente do Streamlit.
5. Sem alteração de API — os campos `janela_inicio`/`janela_fim`
   já existem no schema `AgentParlamentar` (ADR-032).

Consequências:
- Comparação justa mesmo com mandatos de duração diferente.
- Disclaimer transparente educando o usuário sobre limitações.
- Função pura `calcular_sobreposicao()` é reutilizável para
  futuras análises comparativas.
- Sem nova dependência de API ou dados — usa campos existentes.

---

ADR-042
Título: Separação de schemas por camada (Silver/Gold) no arquivo DuckDB único

Status:
Aceito

Contexto:
Silver e Gold coexistem hoje no schema `main` do arquivo
`data/silver/observatorio.duckdb`, distinguidos apenas por convenção
de nome (`silver_*` vs. `dim_*`/`fact_*`/tabelas analíticas). O
`ml_staging` (ADR-026) já tem schema próprio — o projeto já sabe
fazer isolamento por schema, só não aplicou o mesmo padrão a
Silver/Gold. Padrão de mercado (Databricks Unity Catalog, convenção
usual de projetos dbt via `generate_schema_name`) isola camadas por
schema/catálogo, não por prefixo de nome. Sem isolamento formal: risco
de colisão de nomes conforme o projeto cresce, e nenhuma forma de
aplicar controle de acesso por camada no futuro (ex: permissão
read-only só na Gold).

Decisão:
1. Criar schemas explícitos `silver` e `gold` dentro do mesmo arquivo
   `.duckdb` (sem separar arquivos — mantém a simplicidade
   operacional já validada pelo projeto, incluindo o precedente do
   ADR-040 de usar arquivo dedicado só quando há conflito real de
   escrita).
2. `pipeline/silver.py`: qualificar toda criação/escrita de tabela
   com `silver.` (ou `CREATE SCHEMA IF NOT EXISTS silver` + conexão
   com schema padrão setado).
3. `pipeline/gold/`: configurar `+schema: gold` nos model groups do
   `dbt_project.yml` (dimensions, facts, analytics, control, emenda,
   despesa, cartao), com macro `generate_schema_name` customizada
   para não duplicar prefixo.
4. `sources.yml`: atualizar o source `silver` para `schema: silver`
   (hoje mapeado para `main`).
5. `api/`: qualificar queries de leitura com `gold.` (e
   `ml_staging.` onde aplicável), revisando se a API acessa Silver
   diretamente em algum ponto.
6. Script de migração one-shot: mover as tabelas existentes de
   `main` para os schemas corretos, com backup do arquivo `.duckdb`
   antes de qualquer DDL.
7. Atualizar testes (`AppTest`, integração) que hoje assumem nome de
   tabela sem schema.
8. Atualizar `PROJECT_CONTEXT.md` §5/§6/§7 e `data_dictionary.md`
   para refletir os schemas reais.

Consequências:
- Isolamento lógico correto por camada, alinhado ao padrão de mercado
  e ao próprio `ml_staging`.
- Migração de dados existentes exige backup e execução cuidadosa — é
  o maior risco técnico da sprint.
- Todo ponto que hoje assume tabela sem schema (API, dashboard, dbt
  sources) precisa de revisão — risco de quebra silenciosa se algo
  passar despercebido.
- Não resolve a nomenclatura do arquivo físico
  (`data/silver/observatorio.duckdb` continua guardando Gold e
  `ml_staging` também) — fica registrado como item separado, fora do
  escopo deste ADR.

---

ADR-043
Título: Backfill real de partido/UF histórico da Câmara via SOAP legado

Status:
Proposto

Contexto:
Auditoria em produção (DuckDB, container observatorio-parlamentar-api-1)
identificou quarentena estrutural em gold.desp_parlamento_quarantine para
fonte='camara': 833.401 despesas (58,6% do total silver_despesa Câmara,
1.421.214 linhas), atingindo 337 deputados distintos. Causa raiz: a
extração da Câmara consome apenas `ultimoStatus` (situação vigente) via
API REST, sem histórico de filiações partidárias anteriores — logo
`dim_parlamentar` (SCD2, ADR-020) não cobre janelas de tempo em que o
deputado esteve em partido diferente do atual, e despesas históricas
nessas janelas não encontram versão correspondente na dimensão
(desp_parlamento_classificacao.sql), caindo em quarentena.

A branch fix/senado-foto-backfill-scd2 (não mergeada) resolveu problema
análogo para o Senado via aproximação: snapshots sintéticos que aplicam
o partido/UF *atual* retroativamente para legislaturas sem observação
direta, marcados com partido_uf_aproximado=true. Essa aproximação é
necessária para o Senado porque a fonte não oferece endpoint de histórico
de filiação partidária.

A Câmara, diferentemente, expõe o webservice SOAP legado
Deputados.asmx (ObterDetalhesDeputado?ideCadastro=X&numLegislatura=Y),
que retorna filiacoesPartidarias com data exata de cada filiação. Logo,
para a Câmara não é necessário aproximar — é possível obter o dado real.

Decisão:
1. Implementar cliente SOAP isolado (módulo dedicado em
   pipeline/camara/), consumindo Deputados.asmx para as legislaturas
   54–57, sem propagar dependência de parsing SOAP/XML para o resto do
   pipeline.
2. Backfill cobre todo deputado presente em despesas (não apenas os 337
   já identificados na quarentena atual) — janela incompleta reabre para
   qualquer deputado que troque de partido no futuro se o escopo for
   restrito aos 337 atuais.
3. Toda linha gerada por este backfill recebe partido_uf_aproximado=false
   — dado real, não aproximado. Isso distingue explicitamente a garantia
   de qualidade da Câmara (dado real via SOAP) da aproximação aceita para
   o Senado (ADR equivalente do Senado, a formalizar).
4. dim_parlamentar.sql deve tratar partido_uf_aproximado=false do
   backfill da Câmara com a mesma regra de não geração de versão
   espúria já aplicada à aproximação do Senado.

Consequências:
- Elimina a causa estrutural da quarentena da Câmara (meta: 833.401 → 0,
  ou residual documentado com causa distinta).
- Introduz uma dependência de webservice SOAP legado (menos documentado,
  sem SLA formal) — mitigada por isolamento do módulo (consequência
  aceitável, não deve vazar para o restante do pipeline).
- partido_uf_aproximado passa a ser campo de qualidade que distingue
  fontes: false=dado real (Câmara, pós-backfill), true=aproximação
  (Senado). Qualquer consumidor (dashboard, API) que exiba esse campo
  deve refletir essa distinção ao usuário.
- Backfill cobrindo "todo deputado em despesas" (não só os 337 atuais)
  aumenta o volume de chamadas SOAP, mas resolve o problema
  estruturalmente ao invés de por lista fixa.

---

ADR-044
Título: Cobertura histórica de parlamentares via endpoints de legislatura (Câmara + Senado)

Status:
Aceito — implementado na Sprint 16 (PR #51)

Contexto:
Ambos os extractors (Câmara e Senado) buscam apenas o endpoint "atual"
da API REST, resultando em parlamentares sem cobertura SCD2 histórica:
- Câmara: 219 deputados sem partido/UF pré-2023 (têm despesas, mas
  ausentes do `dim_parlamentar` para legislaturas anteriores)
- Senado: 120.034 despesas (48,1%) em quarentena — 162 senadores fora
  do mandato atual absent from `dim_parlamentar`

Os endpoints históricos existem e foram validados:
- Câmara: `GET /deputados?idLegislatura={N}` (legislaturas 54-57)
- Senado: `GET /senador/lista/legislatura/{N}.json` (legislaturas 54-57)

Numeração de legislatura é idêntica entre Câmara e Senado (54-57).
A API do Senado tem estrutura diferente (`Mandatos` plural, UF dentro
do mandato, não no top-level).

Decisão:
1. Câmara: adicionar parâmetro `idLegislatura` ao `_listar_deputados()`,
   iterando sobre legislaturas 54-57, deduplicando por `id`.
2. Senado: nova função `_listar_senadores_por_legislatura()` que chama
   `/lista/legislatura/{N}.json`, com parsing adaptado para `Mandatos`
   plural e UF dentro do mandato.
3. Reprocessar Bronze completo após mudanças (lição da Sprint 15 —
   schema Bronze exige re-extração manual explícita).
4. Legislaturas 54-57 (2011-2027) cobrem todo o período CEAPS (2015+).
   Não precisa ir além de 54.

Consequências:
- Elimina quarentena `parlamentar_nao_resolvido` para Câmara (~0) e
  reduz significativamente para Senado (<5%).
- Aumenta volume de chamadas à API (4 requests por legislatura por
  fonte), mas APIs públicas sem SLA formal.
- Reprocessamento do Bronze é obrigatório (lição documentada em
  BACKLOG.md §Lições Aprendidas).

---

ADR-045
Título: Menu de navegação mobile do site institucional — overlay fullscreen com JS mínimo

Status:
Aceito — Sprint 17 aberta em 2026-09-05

Contexto:
Em site/index.html, o breakpoint @media(max-width:850px) aplica
nav ul{display:none}, removendo completamente o acesso aos links de
navegação (Dados, Metodologia, O que investigamos) em telas mobile,
sem nenhum substituto. Apenas o botão "Dashboard" permanece visível.
Demais elementos responsivos (métricas, cards, hero) já estão
tratados nos breakpoints existentes (1100px, 800px, 520px) e não
fazem parte deste ADR.

Três abordagens técnicas foram avaliadas para o menu mobile:
- CSS-only (checkbox hack): descartada por dificultar o controle de
  foco e tecla Esc.
- <details>/<summary>: descartada por estilização inconsistente do
  marcador entre navegadores e falta de controle sobre
  transição/overlay.
- JS mínimo com toggle de classe: escolhida por dar controle total
  sobre acessibilidade (foco, Esc, aria-expanded) sem introduzir
  dependência de framework.

Um mockup interativo (overlay fullscreen sobre --green, com os links
do <nav> + CTA Dashboard) foi validado com o responsável pelo produto
antes da formalização deste ADR.

Decisão:
1. Adicionar um botão de menu (ícone hambúrguer) visível apenas no
   breakpoint ≤850px, com aria-label e aria-expanded dinâmicos.
2. Ao ativar, um painel overlay fullscreen (background: var(--green))
   cobre a viewport, exibindo os mesmos itens de <nav><ul> em fonte
   ampliada (19px) mais o CTA Dashboard, replicando a paleta já usada
   em .questions.
3. Comportamento via JS vanilla (sem dependência externa): toggle de
   classe, fechamento por tecla Esc, fechamento ao clicar em um link,
   e foco movido para o primeiro link ao abrir (foco preso enquanto o
   overlay estiver aberto).
4. O conjunto de links do menu mobile replica exatamente o <nav>
   desktop existente (Dados, Metodologia, O que investigamos) — não
   inclui os endpoints adicionais de PROJECT_CONTEXT.md §11
   (Fornecedor, Anomalias), pois esses ainda não têm página
   correspondente no site institucional. Fica registrado como item
   de backlog separado, não bloqueante.
5. Acima de 850px, nada muda — o botão hambúrguer permanece oculto e
   a <nav> desktop funciona como hoje.

Consequências:
- Introduz o primeiro trecho de JavaScript no site institucional (até
  então 100% estático); escopo do script deve ficar restrito ao
  toggle do menu, sem novas dependências.
- Exige teste manual de navegação por teclado (Tab, Esc) antes do
  fechamento da Sprint 17.
- BACKLOG.md e CHANGELOG.md devem ser atualizados ao final da sprint,
  registrando a Onda 17.1 (este ADR) como concluída.
- Não altera os breakpoints de métricas/cards/hero já existentes —
  reduz risco de regressão.

---

ADR-046
Título: Homepage v3 do site institucional — layout do modelo + 100% dados vivos via API

Status:
Aceito — Sprint 18 aberta em 2026-09-05

Contexto:
O responsável pelo produto forneceu um modelo de referência
(index-observatorio-parlamentar-v3.html): identidade própria (DM Sans,
--green #0d5338, --gold #c69a50, --paper #f7f6f1, --max 1440px), hero
com foto do parlamento e página completa (hero, métricas, panorama,
rankings UF/partido, metodologia Bronze/Silver/Gold, perguntas,
footer). O modelo é 100% estático — todos os números são fixos
(8.983 despesas, R$ 4,57 mi, 6 critérios, 5 dimensões, "14 min") — e
o produto exige o oposto: nenhum número estático na inicial.
O site atual (site/index.html) já busca /agregacoes/por-uf e
/agregacoes/por-partido da API, mas mantém textos e números
hardcoded no hero e nas seções.

Decisão:
1. Rebuild completo de site/index.html seguindo a estrutura do
   modelo (hero + métricas + panorama + rankings + metodologia +
   perguntas + footer), preservando o menu mobile acessível da
   Onda 17.2 adaptado ao novo header.
2. Zero números estáticos: cada métrica é preenchida via API, com
   fallback "—" quando a API falhar:
   - Despesas analisadas + valor movimentado: soma de
     GET /agregacoes/por-uf?limite=27 (num_despesas, total).
   - Rankings UF/partido: GET /agregacoes/por-uf e /por-partido
     (top 5 por valor).
   - Última atualização: GET /pipeline/status?limite=1
     (execution_timestamp, relativo + absoluto).
   - Nº de critérios de anomalia: contagem das chaves criterio_* do
     primeiro item de GET /anomalias?limite=1.
   - Nº de dimensões de risco: contagem das chaves *_score (exceto
     risk_index) do perfil de GET /agent/parlamentar/{id} para um
     parlamentar de GET /parlamentares?limite=1.
3. A foto do hero (JPEG 1036×710, ~122KB, embutida em base64 no
   modelo) é extraída para site/hero.jpg referenciado por URL —
   HTML enxuto e imagem cacheável pelo nginx (COPY site/).
4. O nav do modelo lista 10 seções do dashboard (Panorama …
   Metadados, PROJECT_CONTEXT.md §11); o menu mobile passa a
   replicar esses links. Revisa o item 4 do ADR-045: a restrição
   ("só links institucionais") valia para o nav antigo de 3 links;
   com o nav v3 os destinos do dashboard existem e o menu os inclui.
5. Paleta, tipografia (DM Sans) e breakpoints do modelo passam a
   valer; a Sprint 17 é fechada com as Ondas 17.3/17.4 marcadas como
   superseded por este rebuild (registrado no BACKLOG).

Consequências:
- A inicial passa a depender da API em runtime; sem API, métricas e
  rankings exibem "—" em vez de números (estados de loading vazios
  são piores que fallback explícito).
- site/hero.jpg entra no deploy estático (nginx COPY site/).
- Exige teste manual (desktop + mobile ≤800px, teclado) antes do
  fechamento da Sprint 18.
- BACKLOG.md e CHANGELOG.md atualizados ao final da sprint.

---

ADR-047
Título: Janela per-parlamentar em GET /agent/parlamentar/{id} + média anual como métrica comparável na Batalha

Status:
Aceito — Sprint 20 aberta em 2026-09-10

Contexto:
`api/repo.py:obter_agente_parlamentar` calculava `janela_inicio/fim` com
`select min(data_sk), max(data_sk) from fact_despesa` SEM filtro por
parlamentar — a janela era global e idêntica para todos. Consequências
(Onda 20.2): `dashboard/comparacao.py:calcular_sobreposicao` sempre
retornava `pct_cobertura = 1.0`, o aviso de mandatos distintos em
`12_batalha.py` (`pct < 0.75`) nunca disparava, e a média anual
(`total ÷ anos de janela`) dividia pelo tamanho do Gold em vez do
mandato real — comparar um parlamentar com 2 mandatos contra outro com
1 somava lifetimes incomparáveis sem normalização efetiva.

Decisão:
1. A janela passa a ser per-parlamentar: `min/max(data_sk) from
   fact_despesa where id_parlamentar = ?`. Formato do envelope
   (`janela_inicio/fim` em AAAA-MM, `api/schemas/agent.py`) mantido —
   muda só a semântica, de global para individual. Sem versionamento de
   path: é correção de bug de um campo documentado como "janela
   analisada" do parlamentar; consumidores são `08_ml.py`, `12_batalha.py`
   e agentes via ADR-032, todos beneficiados sem adaptação.
2. Na Batalha, a média anual (`total ÷ anos civis da janela per-ID`,
   `ui.py:anos_de_janela`, mínimo 1) é a métrica comparável em destaque;
   o total lifetime segue exibido com a janela explícita de cada lado.
3. O aviso de comparabilidade (`pct_cobertura < 0.75`) volta a funcionar
   com janelas reais; o caption de período comum permanece informativo
   (não bloqueia a comparação — decisão do produto na Sprint 20).
4. `11_analises.py:_render_janela` NÃO muda: usa a série global de
   `GET /agregacoes/no-tempo`, que continua global por definição.

Consequências:
- `janela_*` de parlamentares com histórico parcial passam a refletir o
  próprio histórico (ex.: 2022–2026 em vez de 2015–2026) — ML e Batalha
  exibem captions diferentes do Gold global, o que é o comportamento
  correto e já comunicado no caption ("métricas refletem apenas as
  despesas carregadas nesse período").
- Exige teste de contrato: dois parlamentares com janelas distintas
  retornam `janela_*` distintas; `calcular_sobreposicao` cobre
  contido/parcial/sem-interseção.
- BACKLOG.md e CHANGELOG.md atualizados ao final da sprint.

---

ADR-048
Título: Alvos de deploy — VPS como produção única; Community Cloud fora; HML opt-in

Status:
Proposto — branch docs/adr-048-alvos-deploy (pós-merge do PR #68)

Contexto:
O ADR-007 cita "Oracle Cloud Always Free + Streamlit Community Cloud"
como infra gratuita, mas a decisão só normatiza o Compose na VPS
(nginx → `/api/` FastAPI, `/app/` Streamlit, `/` site estático) — o
Community Cloud nunca recebeu papel, e o dashboard hoje é servido pela
VPS. O `docs/guia_deploy_operacao.md §7` descreve o fluxo
`develop → HML → main`, mas o fluxo observado das Sprints 15–20 foi
`feature → PR direto para main` (sem passar por `develop`/HML). Na
Sprint 20, a replicação para `observatorio-parlamentar-hml/` foi
explicitamente adiada até resolver esta ambiguidade.

Decisão:
1. Produção = VPS Oracle (Compose), único alvo. Streamlit Community
   Cloud está FORA do escopo — remover a menção do contexto do
   ADR-007 como alvo válido (mantida só como histórico).
2. HML (`-p hml`, `data.hml/`, portas 18xxx) segue existindo como
   ambiente de homologação OPT-IN, não gate obrigatório: usa-se quando
   a mudança toca pipeline/Gold/deploy (ex.: rebuilds como o da
   Onda 20.1); mudanças de dashboard/site/API com contrato estável
   seguem `feature → PR → main`, com CI + smoke pós-merge.
3. `develop` deixa de ser branch de passagem obrigatória; espelhos
   `hml/` só por decisão explícita por PR (como a adiada na Sprint 20).

Consequências:
- `docs/guia_deploy_operacao.md §7` precisa de revisão: trocar "ciclo
  de validação" obrigatório por matriz (o que exige HML vs. o que vai
  direto), mantendo o passo-a-passo existente para quando HML aplicar.
- Deploy de `main` na VPS (prod) não muda; nada é desligado.
- PRs de dashboard/site ficam mais rápidos; o risco é coberto pelo
  smoke pós-merge (Seção 5 do guia) + contrato 22/22 no CI.

---

ADR-049
Título: Recorte AAAA-MM em GET /agent/parlamentar/{id} (Batalha mandato x mandato)

Status:
Aceito — Sprint 21, PR #72 mergeado em 2026-09-12

Contexto:
O ADR-047 corrigiu a janela para per-parlamentar e elegeu a média anual
como métrica comparável, mas a comparação lifetime segue incomparável
quando os mandatos diferem. Caso motivador: Marcos Pereira (janela
2019–2026) x Kim Kataguiri (2022–2026) — comparar lifetimes soma
R$ 1,80M x R$ 0,16M sem normalização efetiva; no período comum
(2022-04 a 2026-08) a comparação é honesta.

Decisão:
1. `GET /agent/parlamentar/{id}` ganha `?inicio=AAAA-MM&fim=AAAA-MM`
   (`Query` com pattern, `inicio > fim` → 422). Com recorte, métricas,
   top-5, anomalias, HHI e risco restringem-se ao intervalo;
   `janela_*` segue o histórico completo (lifetime) e o recorte ecoa
   em `recorte_inicio/fim` (`api/schemas/agent.py`, opcionais com
   default None). Envelope retrocompatível, sem versionamento de
   path: sem params, o comportamento é idêntico ao anterior (janela
   per-ID, ADR-047). Consumidores atuais (`08_ml.py`, `12_batalha.py`,
   agentes via ADR-032) não precisam de adaptação.
2. Granularidade dividida (limitação assumida, não bug): métricas,
   anomalias e top usam precisão de mês (`data_sk` entre AAAA-MM-01
   e AAAA-MM-31); HHI (`supplier_concentration.ano`) e risco
   (`risk_scores.periodo`) usam precisão de ano — as tabelas-fonte
   são anuais. Um recorte 2022-04..2026-08 retorna métricas dos meses
   exatos, mas HHI/risco dos anos 2022..2026 cheios.
3. HHI/risco no recorte = linha mais recente DENTRO dele, não
   agregação. Recorte sem despesas: zeros honestos (`num_transacoes`
   0, `total_gasto` None, `top_fornecedores` [], `risco` None) —
   mesma semântica de vazio já praticada; dashboard renderiza "—".
4. Recorte unilateral (só `inicio` ou só `fim`) é válido e aberto do
   outro lado; só o intervalo invertido é 422.
5. Na Batalha (`12_batalha.py`), modos de comparação — "Período
   comum" (padrão), "Ano específico" (anos de interseção) e
   "Histórico completo" — via `?inicio=&fim=`, com cache 300s por
   (id, recorte). O caption do recorte declara as duas proveniências
   (meses exatos vs. anos cheios) e um aviso aparece sempre que o
   recorte não alinha com ano cheio.
6. Testes de contrato exigidos (já na branch):
   `test_agent_recorte_mes_restringe_metricas`,
   `test_agent_recorte_sem_dados_e_valores_nulos`,
   `test_agent_recorte_hhi_risco_no_intervalo`,
   `test_agent_recorte_invalido_422` em
   `tests/integration/test_api_gold_contrato.py`.

Consequências:
- Semântica dupla `janela_*` (lifetime) vs `recorte_*` (slice):
  consumidores devem ler `recorte_*` quando presente — mesma classe
  de misreading do ADR-047; captions do dashboard exibem o recorte
  explicitamente, nunca só a janela.
- A limitação de granularidade (item 2) consta no caption da Batalha
  quando o recorte não começa em janeiro/termina em dezembro.
- `risco: None` em recorte sem linha de risco exige o fallback "—"
  já existente — sem ele a página quebra.
- O escopo anual de `GET /rede/comunidades` é objeto do ADR-050
  (outro endpoint, outro problema).
- BACKLOG.md e CHANGELOG.md atualizados ao fechamento da sprint.

---

ADR-050
Título: Escopo anual em GET /rede/comunidades (?periodo=AAAA)

Status:
Aceito — Sprint 21, PR #72 mergeado em 2026-09-12

Contexto:
Após o rebuild 2015–2026 o grafo materializado (`network_nodes`,
ADR-030) tem ~860 comunidades; o payload integral de
`GET /rede/comunidades` (11,7 MB/39 s) estoura o timeout de 30 s e o
teto de resposta da API, quebrando a página Rede. O Gold já agrega
por `(comunidade_id, periodo)` — o endpoint só não expunha o filtro.
É problema de escalabilidade de payload, não de comparação de
mandatos (única relação com o ADR-049 é a sprint).

Decisão:
1. `GET /rede/comunidades` ganha `?periodo=AAAA` (opcional,
   2000–2100); sem ele, comportamento idêntico ao anterior. O filtro
   é aplicado no SQL (`where nn.periodo = ?`), antes do top-N por
   pagerank — o teto `limite_nos` (Gate 3, auditoria Sprint 7) segue
   enforced na consulta, nunca na exibição.
2. A página Rede (`06_rede.py`) escopa por ano (default: mais
   recente), 50 nós/comunidade; `ApiClient.comunidades(limite_nos,
   periodo)`.
3. Teste de contrato: filtro em `tests/api/test_rede_comunidades.py`
   (já na branch).

Consequências:
- Comparar comunidades entre anos exige N chamadas (uma por ano); o
  endpoint não agrega multi-ano — decisão consciente: o caso de uso
  da página é o retrato anual.
- Payload cai ~12x (11,7 MB → ~658 KB no ano recente), voltando a
  caber no timeout.
- BACKLOG.md e CHANGELOG.md atualizados ao fechamento da sprint.

---

ADR-052
Título: `sigla_partido` anulável em `dim_parlamentar` (teste `not_null` removido)

Status:
Aceito

Contexto:
O teste `not_null_dim_parlamentar_sigla_partido`
(`pipeline/gold/models/emenda/schema.yml`, presente desde a Sprint 9,
PR #7 — nunca exercitado com dado real do Senado até o fix de
schema-qualification da Sprint 20, PR #68/#70) passou a falhar em
14/09/2026 com 128 resultados, todos senadores do Senado, legislatura
57, suplentes/históricos que nunca assumiram mandato.

Checagem individual dos 128 casos contra a API do Senado (três
fontes): identificação (`SiglaPartidoParlamentar`, já extraída),
`GET /senador/{codigo}/filiacoes` (histórico de filiações, hoje
ignorado pela extração) e `mandatos` (amostra 5918/6382/4551). Apenas
5/128 têm partido resolvível via `filiacoes`; os 123 restantes não
têm partido em nenhuma das três fontes — a própria API do Senado
registra o estado como "S/Partido". Partido nulo é, para esse
subconjunto, um fato da fonte, não uma falha de extração.

Decisão:
1. Remover o teste `not_null` de `sigla_partido` em
   `dim_parlamentar` (`emenda/schema.yml`). `sigla_uf` permanece
   `not_null` — o problema é específico de partido, não de vigência
   em geral.
2. Não implementar scraper de `filiacoes`: resgataria 5/128 linhas
   ao custo de 128 chamadas HTTP/dia adicionais e de uma regra nova
   de "qual filiação vale no snapshot" — desproporcional ao ganho.
3. Não estender `dim_parlamentar_quarantine` para cobrir
   `sigla_partido` nulo: os 128 têm identidade e legislatura válidas
   (só falta partido) — quarentená-los removeria parlamentares reais
   de `dim_parlamentar`, quebrando joins downstream (despesas,
   votações, presença) para esse subconjunto sem necessidade.

Consequências:
- `sigla_partido` pode ser `NULL` em `dim_parlamentar` a partir desta
  versão; qualquer consumidor (API, dashboard, analytics) que
  particione ou agrupe por partido deve tratar `NULL` explicitamente
  (ex: rótulo "S/Partido"), não assumir presença.
- `not_null_dim_parlamentar_sigla_partido` não deve ser reintroduzido
  sem novo ADR — reintroduzi-lo sem revisar o caso dos 128 reproduz
  este mesmo incidente.
- Caso a extração do Senado venha a consumir `filiacoes` no futuro
  (fora de escopo aqui), o ganho esperado é de 5 linhas — não
  justifica sozinho a mudança.
- BACKLOG.md e CHANGELOG.md atualizados no mesmo diff (seções
  "Hotfix — `sigla_partido` anulável em `dim_parlamentar`").
- Nota de verificação (15/09/2026): a rebuild pós-merge fechou
  PASS=168/ERROR=0/SKIP=0 (os 8 SKIPs efêmeros também
  desapareceram). Teste removido e nulos ausentes na Silver de
  14/09 co-ocorreram — não isolado se os SKIPs eram fallout do
  teste falho ou puramente data-driven (594 linhas, 0 nulos no
  rebuild). Efeito operacional é o mesmo; mecanismo fica em aberto.

---

ADR-051
Título: Observabilidade — Métricas com Prometheus (Fase 0 + Fase 1)

Status:
Aceito — Sprint 22, PR #78 mergeado em 2026-09-15 (Ondas 0–5, branch sprint/22-observabilidade)

Contexto:
Não confundir com ADR-047 (Sprint 20, janela per-parlamentar de
`GET /agent/parlamentar/{id}` + média anual na Batalha). Este ADR
trata somente de exposição de métricas do pipeline batch e da API.
(Nota de numeração: ADR-052, hotfix `sigla_partido` anulável, foi
mergeado antes da aprovação deste — a ordem numérica não reflete a
ordem cronológica de merge.)
Base verificada em `main` 42c0140 (#75):
- Pipeline batch efêmero (Airflow `@daily`,
  `config/pipeline.yaml`, `pipeline.agendamento.cron`); não há
  processo longa-vida para scrape direto.
- Fronteira de leitura: API e qualquer leitor consultam APENAS o
  DuckDB Gold em modo `read_only` (ADR-026,
  `api/repo.py:_conexao`); Bronze/Silver nunca lidos por
  consumidores.
- Fonte única de threshold FK órfã:
  `config/pipeline.yaml:data_quality.fk_orfa_threshold_pct: 5.0`
  (ADR-008, ADR-022.3a); dbt recebe via `--vars` gerado por
  `pipeline.config.get_dbt_vars()`.
- RNFs vigentes (`PROJECT_CONTEXT.md` §1.3): p95 < 500ms consultas
  simples, taxa sucesso pipeline ≥ 95%, zero hardcode
  (`config/*.yaml`/`.env`), custo Oracle Free Tier, compose puro.
- `api/main.py` hoje só tem `/` e `/health`; sem `/metrics`, sem
  `prometheus_client` no `pyproject.toml`. Não existem
  `observability/` nem `infra/observability/` em `main`.

Decisão:
1. Exporter dedicado em vez de scrape direto no Airflow: criar
   `observability/pipeline_exporter.py` com loop 60s, DuckDB
   `read_only=True` (respeita ADR-026), reaproveitando
   `api/repo.py:listar_execucoes` (`pipeline_runs`) e
   `listar_relatorio_qualidade` (`data_quality_report`) em vez de
   reescrever SQL. Motivo: pipeline é batch efêmero — Prometheus não
   consegue scrapear job que já terminou.
2. Pushgateway descartado: mesma razão + semântica de último-valor
   com timestamp é suficiente para batch diário; evita acoplamento
   push e retenção manual no gateway.
3. Não duplicar threshold: `config/observability.yaml` referencia
   `fk_orfa_threshold_pct` de `config/pipeline.yaml` (leitura cruzada
   em runtime); SLOs próprios desta sprint vivem em
   `observability.yaml`: `slo_taxa_sucesso=0.95`,
   `sla_freshness_horas=24` (alerta em 26h),
   `quarentena_warn_pct=2.0`, `quarentena_critical_pct=5.0`,
   `api_p95_ms=500`. Zero hardcode (ADR-008).
4. Portas reservadas: 9090 Prometheus (bind 127.0.0.1 apenas, nunca
   exposto via Nginx), 9100 node-exporter. API expõe `GET /metrics`
   sem autenticação interna (Nginx bloqueia externo — não publicar
   porta).
5. Cardinalidade sob controle: `run_id` NUNCA como label de série.
   Labels permitidos somente: `tabela`, `fonte`, `status`, `regra`.
   Métricas Fase 0+1: `pipeline_last_run_status{status}`,
   `pipeline_last_run_timestamp_seconds`,
   `pipeline_runs_total{status}`,
   `pipeline_watermark_lag_hours{fonte}` (4 fontes: camara, senado,
   cgu_emenda, cgu_cartao), `dq_total/dq_validos/dq_quarentena/`
   `dq_dedup{tabela}`, `dq_nulos_ratio{tabela}`,
   `dq_regras_violadas{tabela,regra}`, `gold_fact_despesa_total`,
   `gold_file_bytes`, `gold_pipeline_version_info{versao}`,
   `http_requests_total{rota,status}`, `http_latency_seconds`,
   `gold_indisponivel_total`, `gold_tabelas_ok`.
6. Deps mínimas: apenas `prometheus_client` no `pyproject.toml`
   nesta sprint; opentelemetry fica para sprint futura.
7. Infra Fase 1: `docker-compose.yml` ganha `pipeline-exporter` +
   `node-exporter` (arm64) + `cadvisor` (arm64);
   `infra/observability/prometheus.yml` com jobs `api`,
   `pipeline-exporter`, `node`, `cadvisor`, `scrape_interval: 15s`.
   `postgres-exporter`, minio `/minio/v2/metrics/cluster` e
   `AIRFLOW__METRICS__STATSD_ON` / `statsd-exporter`: avaliar custo
   RAM na VPS 12GB; se apertar, registrar como pendência, não
   incluir.

Consequências:
- Métricas com atraso máximo de 60s + 15s scrape — suficiente para
  SLA freshness 24h/alerta 26h, insuficiente para alerting em tempo
  real (fora de escopo por definição).
- Gold lido 2x (`API` + `exporter`) em `read_only` — sem escrita,
  sem quebra ADR-026; mount `:ro` do compose da API mantido.
- Grafana, alertas, logs e traces explicitamente NÃO implementados;
  registrados em BACKLOG como pendentes (não "descartados").
- Qualquer mudança nesta decisão durante Ondas 1-5 paralisa a sprint
  e volta para aprovação antes de prosseguir.

---

ADR-053
Título: Grafana + alertas Prometheus (Sprint 23, Fase 2)

Status:
Aceito — Sprint 23, Ondas 0–4 (branch sprint/23-grafana)
(Nota 30/09/2026, ADR-061: implementação dos alertas
`FreshnessWarn/Critical` absolutos parcialmente supersedida —
SLOs, dashboard e série mantidos.)

Contexto:
Sprint 22 FECHADA (PR #78, ADR-051 Aceito): métricas Fase 0+1 no
Prometheus (scrape 15s, `infra/observability/prometheus.yml`,
`evaluation_interval: 15s`), SLOs em `config/observability.yaml`
(taxa_sucesso 0.95, freshness 24h/alerta 26h, quarentena 2%/5%,
api_p95_ms 500), UI Prometheus em `127.0.0.1:9090` sem Nginx.
Falta visualização (operador hoje lê PromQL cru) e regras de alerta
versionadas. Base verificada em `main` 928cc9e (#78) + fechamento
Sprint 22 (checkpoint local 5926427). RNFs vigentes: zero hardcode
(`config/*.yaml`/`.env`, ADR-008), compose puro, custo Oracle Free
Tier (VPS ~10,9GB RAM), nunca expor observabilidade via Nginx.

Decisão:
1. Serviço `grafana` no compose: imagem `grafana/grafana:13.2` (pin
   de minor — tem estado sqlite, mesmo precedente do `prom/prometheus:v3`;
   `:11`/`:13` puros não existem no Hub; sidecars stateless seguem
   `:latest`), `127.0.0.1:3000:3000`,
   sem Nginx, `restart: unless-stopped`, rede `observatorio-net`,
   `no-new-privileges:true`, volume `grafana-data:/var/lib/grafana` +
   mounts `:ro` do provisioning. Admin via `.env`
   (`GF_SECURITY_ADMIN_USER/PASSWORD`, nunca hardcoded;
   espelhar em `.env.example`).
2. Provisioning como código (sem clique-ops):
   `infra/observability/grafana/provisioning/datasources/prometheus.yml`
   (`url: http://prometheus:9090`, `isDefault: true`) +
   provider de dashboards + 1 dashboard JSON com 4 painéis,
   cada um com linha de régua do SLO:
   latência p95 vs 500ms (`http_latency_seconds`),
   freshness `pipeline_watermark_lag_hours{fonte}` vs 24h/26h,
   quarentena vs 2%/5% (`dq_quarentena/dq_total`),
   DQ por tabela (`dq_regras_violadas{tabela,regra}`,
   `dq_nulos_ratio{tabela}`).
3. Alertas inclusos (escopo aprovado "com alertas"):
   `infra/observability/alerts.yml` + `rule_files` no
   `prometheus.yml` (reusa `evaluation_interval: 15s`).
   Regras espelham os SLOs do `config/observability.yaml`
   (sem duplicar threshold FK — referência a
   `config/pipeline.yaml`, ADR-051 §3):
   freshness warn >24h / critical >26h,
   quarentena warn >2% / critical >5%,
   `http` p95 >0.5s, `gold_indisponivel_total` em alta,
   `pipeline_last_run_status` sem sucesso >26h.
   `for:` 5m–15m (batch diário + loop 60s — evita flapping).
   Sem Alertmanager nesta sprint: alertas avaliados e visíveis
   no Prometheus UI/Grafana; roteamento (email/webhook) fica
   para sprint futura.
4. Portas reservadas: 3000 Grafana (bind 127.0.0.1 apenas).
   Cardinalidade: nenhuma label nova (reusa `tabela,fonte,status,
   regra,rota` do ADR-051; `run_id` segue proibido como label).

Consequências:
- Operador ganha leitura visual + regras versionadas; atraso de
  detecção segue 60s loop + 15s scrape + `for` — suficiente para
  SLAs de 24h, insuficiente para tempo-real (fora de escopo).
- Custo RAM estimado +100–200MB (Grafana) — cabe nos ~10,9GB;
  se apertar, registra-se pendência em vez de incluir mais.
- Logs, traces, roteamento de alertas, minio cluster, statsd e
  opentelemetry seguem pendentes (não descartados).
- Qualquer mudança nesta decisão durante Ondas 1-4 paralisa a
  sprint e volta para aprovação antes de prosseguir.

---

ADR-054
Título: Quarentena silver_cartao — lacuna declarada da fonte + alerta por tabela

Status:
Aceito — Sprint 24, Ondas 0–3 (branch sprint/24-quarentena-adr)

Contexto:
POC empírica de 16/09/2026 (relatório fora do repo,
/tmp/opencode/relatorio_poc_quarentena_cartao.md): `silver_cartao`
tem ~19,7% em quarentena (`not_nullable` em `data_transacao`),
puxando o ratio global para ~17% e mantendo `QuarentenaCritical`
(5% global, ADR-053) permanentemente disparado. Amostra de 59 ids
(10 por competência, 12/2023–06/2026) confrontada com a Bronze bruta
(`bucket bronze/transparencia_cartoes/...`, coluna `data_transacao`)
com o parser real (`parse_date_multi_format`): 59/59 com o literal
`"Sem informação"` — a própria CGU declara esses lançamentos CPGF
como sem data. Crônico em todas as competências: não é regressão de
parsing (hipótese b refutada) nem data em outro campo (hipótese c
refutada — só `mes_extrato`/`execution_timestamp`, que não são data
da transação). Cadeia: `dataTransacao` vazia/imparseável → `None`
(ADR-016, nunca lança) → `NaT` → viola `nullable=False`
(`quality.py:schema_silver_cartao`, NOT NULLs de `fact_cartao_cpgf`,
ADR-010/012).

Decisão:
1. Aceitar como limitação da fonte (NÃO relaxar `not_nullable`):
   ao contrário do `sigla_partido` (ADR-052, estado legítimo
   documentado), pagamento sem data não tem âncora analítica — o
   fato é chaveado por `dim_data`. A quarentena permanece; nada muda
   no extrator/transform (não há bug a corrigir).
2. Alerta por tabela em vez de global único: o 5% global sempre
   gritará por causa do cartão. Manter 2%/5% para as demais tabelas
   e adotar régua própria para `silver_cartao` — warn 20%,
   critical 25% (acima do patamar crônico ~17–20%, captura
   degradação real). Implementação em `infra/observability/alerts.yml`
   (expr com `on(tabela)` / regras separadas) fica para a onda de
   implementação após o aceite deste ADR — nenhum YAML muda nesta onda.
3. Retenção das tabelas `quarantine_*`: crescimento ilimitado
   (`quarantine_silver_cartao` com 4M linhas desde o rebuild de
   22/08). Adotar TTL por `run_id` (manter últimos N runs;
   N a definir na onda de implementação). Isto absorve o item
   "purga/retenção" registrado no Backlog Futuro (branch
   `docs/backlog-quarentena-retencao`) — a entrada standalone será
   removida ao mergear esta sprint.

Consequências:
- `QuarentenaCritical` global deixa de ser ruído permanente; degradação
  real no cartão (>25%) ou nas demais tabelas (>5%) continua alertada.
- Quarentena segue como destino legítimo (não erro): dashboards e
  runbooks devem tratá-la assim.
- Qualquer mudança nesta decisão durante as ondas paralisa a sprint
  e volta para aprovação antes de prosseguir.

---

ADR-055
Título: Freshness real — parser %m/%Y, âncora conservadora, recalibração

Status:
Aceito — Sprint 25, Ondas 0–3 (branch sprint/25-freshness-parser)

Contexto:
Diagnóstico de 19/09/2026 sobre `pipeline_watermark_lag_hours`:
runs diários `success` com 3 watermarks correntes
(camara `09/2026`, senado/cgu_emenda `2026`) e cartão em backfill
por desenho (`mes_inicio 01/2013`, +1 mês/dia) — mas o Prometheus
mostrava só 2 fontes com lag de ~260 dias. Duas causas no instrumento,
não no pipeline:
1. Ponto cego: `_FORMATOS_WATERMARK`
   (`observability/pipeline_exporter.py:57`) não cobre `%m/%Y` —
   camara e cartão (exatamente esse formato) são pulados em silêncio
   (`_parse_watermark` retorna `None`, sem log). Metade das fontes
   invisível: o alerta que não dispara quando devia.
2. Granularidade: `2026` parseia como 1º/jan → lag inflado em ~260
   dias; os alertas Freshness pendentes são meio falsos-positivos.
Gap de teste nomeado: `tests/integration/test_observability_exporter.py`
cobre o contrato das séries (nomes, `run_id` nunca label), mas
**nenhum teste cobre `_parse_watermark`** — o formato real das fontes
(`%m/%Y`, usado por camara e cartão) nunca foi exercitado. É por isso
que o ponto cego sobreviveu à Sprint 22.

Decisão:
1. Fix pequeno e real: adicionar `%m/%Y` a `_FORMATOS_WATERMARK` +
   teste unitário parametrizado com os valores reais observados
   (`09/2026`, `06/2014`, `2026`, `2026-09-15`, `15/09/2026`) —
   incluindo caso ilegível → `None`.
2. Âncora conservadora: `%m/%Y` ancora no dia 1º (`2026` já ancora
   em 1º/jan — mesmo critério). Tratar o dado como o mais
   desatualizado possível dentro da granularidade declarada: para
   freshness, superestimar o lag (falso-positivo ocasional) é mais
   seguro que subestimar (ponto cego). Fim do ano seria otimista
   demais — descartado.
3. Recalibração só depois de (1)+(2) implementados e com as 4 séries
   visíveis por ≥24h: reavaliar thresholds Freshness (24h/26h) contra
   lag real — calibrar contra dado ainda errado está fora de escopo
   desta sprint.

Adendo 19/09 (Onda 2 — auditoria pediu e aprovou): o cartão em
backfill (desde 01/2013, ETA ~5 meses) teria lag absoluto gigante e
correto durante todo o catch-up — threshold único 24h/26h gritaria
sem parar, mesmo progredindo. Mesmo padrão do ADR-054 (quarentena
por tabela): freshness por fonte. Cartão medido por PROGRESSO
(`deriv(lag)[48h] >= 0` por 1h → warn `FreshnessCartaoStalled`;
sem 48h de série a regra não avalia — startup conservador, sem
falso-positivo); demais fontes mantêm 24h/26h absolutos.

Consequências:
- Câmara e cartão voltam a ser observáveis; Freshness passa a medir
  atraso real em vez de artefato de parsing.
- O teste parametrizado trava a regressão: nenhum formato novo de
  watermark entra sem caso de teste.
- Qualquer mudança nesta decisão durante as ondas paralisa a sprint
  e volta para aprovação antes de prosseguir.

---

ADR-056
Título: Observabilidade em ondas — status granular, duração por task,
MTTR/MTBF, Cobertura, Health Index, heatmap, Alertmanager, score DQ agregado

Status:
Aceito — Sprint 26, Ondas 1–8 (branch sprint/26-observabilidade-ondas)

Contexto:
Sprint 22 FECHADA (ADR-051, Fase 0+1: exporter + `/metrics` + Prometheus
15s), Sprint 23 FECHADA (ADR-053, Fase 2: Grafana + 8 regras, sem
Alertmanager), Sprint 24 FECHADA (ADR-054: quarentena do cartão com régua
própria 20%/25% + TTL) e Sprint 25 FECHADA (ADR-055: parser `%m/%Y` +
freshness por progresso para o cartão). Faltava o roadmap de 3 sprints do
framework de 5 níveis (KPIs executivos, execução, performance, qualidade,
confiabilidade/SRE): status granular, duração por task, MTTR/MTBF,
Cobertura, Health Index, heatmap, Alertmanager e score de qualidade
agregado. Decisão explícita do PO: tudo numa sprint só, em ondas.
Base verificada em `main` 3f17eb1 (#84): `status` =
`Literal["success","failed","partial"]` (`pipeline/runs.py`), DAG real com
5 tasks (`executar_bronze/silver/gold_core/analytics/gold_analytics`),
exporter `read_only` com `run_id` nunca label, 11 regras de alerta
(8 ADR-053 + 2 cartão ADR-054 + 1 stalled ADR-055 — o "8" do escopo era
atalho; a contagem real é 11), nenhuma das 8 métricas novas existia.
Fora de escopo por decisão explícita: anomalias estatísticas (volume
esperado×obtido, mudança de distribuição) — candidatas a sobreposição com
`analytics/anomalies`; registradas como pendência, não implementadas.

Decisão:
1. (Onda 1) Status granular = coluna NOVA nullable `status_detalhado`
   (vocabulário de 7: 3 legados + warning/running/cancelled/timeout);
   `status` legado intocado (histórico + 11 regras de alerta preservados).
   Duração = instrumentação PRÓPRIA (`medir_task`, Parquet
   `controle/pipeline_task_runs/`, grão `(run_id,task)`, model dbt
   incremental `gold.pipeline_task_runs` chaveado por `task_run_id`),
   NÃO `task_instance` do Airflow (exporter só lê Gold `read_only`;
   Airflow DB é efêmero, perfil `pipeline`). Labels `task` = 5 task_ids
   reais + sub-spans por fonte — sem reestruturar o DAG (risco
   `schedule=None`/ADR-034). Exporter: `pipeline_task_duration_seconds
   {task}` + `pipeline_task_last_run_status{task,status}` (heatmap precisa
   de status por task); `pipeline_last_run_status{status}` já tolera
   valores novos. As-built: `_garantir_status_detalhado()` (DDL
   idempotente pré-build, precedente `_garantir_*`) + ramo
   Jinja/`DESCRIBE` no `pipeline_runs.sql` (glob 100% legado → NULL, sem
   `Binder Error` — verificado empiricamente); `status_detalhado` e
   `status` do span SEM `accepted_values` (valor novo nunca quebra build);
   `pipeline_task_runs` fora do smoke-check `_TABELAS_GOLD_ESPERADAS`
   (API segue servindo Gold pré-Onda 1).
2. (Onda 2) MTTR/MTBF no exporter, em memória, últimos 30 runs:
   MTTR = média (primeiro `success` após cada `failed` − `failed`);
   MTBF = média (intervalos entre `failed` consecutivos). `partial`
   entra em nenhum dos dois. Indefinido → série omitida, nunca zerada.
   Matemática sobre o `status` LEGADO (estável pré/pós-migração).
3. (Onda 3) Cobertura sobre dias de calendário, janela móvel 7d:
   planejadas = nº de dias; realizadas = runs com ts na janela;
   `nao_realizadas = max(0, planejadas − realizadas)`; `ratio`
   conveniência. Séries `pipeline_execucoes_planejadas_total`,
   `pipeline_execucoes_nao_realizadas_total` (+ `pipeline_cobertura_ratio`).
   Backfill parado conta como falta.
4. (Onda 4) Health 0–100 = 40·Cobertura + 30·Sucesso (`success`=1,
   `partial`=0.5, últimos 30 runs) + 20·Qualidade (`100·(1−max(
   r_outras/0.05, r_cartao/0.25))`, cada grupo no próprio critical
   ADR-054, pior vence) + 10·Performance (média entre tasks de
   `100·clamp(mediana_30/ultima)`). Classes/labels ASCII: `saudavel`
   90–100, `atencao` 70–89, `alerta` 50–69, `critico` 0–49. Séries
   `pipeline_health_index` + `pipeline_health_status{classe}`.
   Qualquer componente ausente → omitido, nunca 0. Thresholds do cartão
   (20%/25%) entram em `config/observability.yaml` como fonte única
   (`alerts.yml` espelha literais — precedente das réguas globais).
5. (Onda 5) Estender `observatorio.json` (1 dashboard, v2): timeline de
   status por task (`state-timeline` sobre `... == 1`), heatmap de
   duração, stat do Health com thresholds nas cores das classes,
   duração+P95 7d por task, MTTR/MTBF. Provisioning como código;
   exprs validadas no Prometheus local (HTTP 200).
6. (Onda 6) Alertmanager `prom/alertmanager:v0.28.0` no compose
   (`127.0.0.1:9093`, sem Nginx, `--cluster.listen-address=` vazio);
   `prometheus.yml` ganha `alerting.alertmanagers`; 3 regras novas
   (`PipelineHealthCritical`, `DQScoreFail`, `TaskFalhou`) somando 14;
   destino default `blackhole` + receiver `slack` como ESTRUTURA PRONTA
   desativada (template comentado; webhook via `.env`
   `SLACK_WEBHOOK_URL`, nunca hardcode). Config validado subindo o
   binário exato (listening, sem erro). Pendente do PO: existe webhook
   Slack? Sem ele, blackhole + estrutura pronta (saída aceita no escopo).
7. (Onda 7) Score agregado do DQ EXISTENTE (nada recriado): por tabela
   do último snapshot — FAIL se ratio > critical (5%/25% cartão), WARN
   se > warn (2%/20%), senão PASS; fronteira estrita (`>` promove, `==`
   não). Séries `pipeline_dq_score_{pass,warn,fail}_total` (nº de tabelas).
8. (Onda 8) Testes de borda (0 runs, 100% sucesso, falha sem recovery,
   janela parcial, fronteiras de classe/régua, clamp) + docs
   (PROJECT_CONTEXT §1.3, BACKLOG FECHADA, CHANGELOG, este ADR Aceito).

Adendo — commit único (decisão do PO durante a execução, substitui o
"commit local + checkpoint por onda" do plano): validação única pós-Onda
8, sem auditorias intermediárias e sem commits até o fim; tudo acumula
na branch. O `main` recebe 1 commit de qualquer forma (squash do PR
único) — os checkpoints intermediários eram seguro de graça, dispensado
conscientemente. Risco aceito: sem ponto de retorno intermediário e sem
backup além da worktree até o fechamento.

Consequências:
- Operador ganha duração por task, MTTR/MTBF, cobertura, Health com
  classe visual, heatmap e roteador de alertas — atraso de detecção
  segue 60s loop + 15s scrape + `for` (suficiente para SLAs de 24h).
- Série omitida ≠ série zerada em MTTR/MTBF/Health: dashboards e runbooks
  devem tratar ausência como "sem dado", nunca como "zero/Crítico".
- As novas séries só existem no Prometheus após o deploy desta sprint
  (exporter novo); regras novas avaliam no-data até lá (sem falso-positivo).
- Anomalias estatísticas seguem pendentes (possível sobreposição com
  `analytics/anomalies`) — não implementadas por decisão de escopo.
- Qualquer mudança nestas decisões volta para aprovação antes de prosseguir.

---

ADR-057
Título: Canal Telegram no Alertmanager (soma com o Slack, critical-only)

Status:
Aceito — branch feat/telegram-alertmanager-adr057

Contexto:
ADR-056 D6 entregou o Alertmanager com destino default `blackhole` e o
Slack como estrutura pronta desativada, pendente de webhook do PO. Sem
webhook, o roteador existe mas nada chega ao operador. WhatsApp foi
avaliado e descartado como canal primário: sem receiver nativo, a via
oficial (Meta Business Cloud via `webhook_configs`) exige conta
Business + templates pré-aprovados, e gateways não-oficiais trazem
risco de ban — inadequados para alerta de produção. Telegram tem
receiver nativo (`telegram_configs`) e ativação trivial (BotFather +
`chat_id`), sem infra extra e sem dependência de workspace.

Decisão:
1. Soma, não substitui: o template Slack comentado permanece (custo de
   manutenção zero; roteamento multi-canal com ativação incremental é a
   narrativa arquitetural — se o projeto virar equipe, o Slack ativa sem
   reengenharia).
2. Telegram recebe só `severity = critical` (pager discipline): `warn`
   no celular vira fadiga — com o cartão rondando os 20% do
   `QuarentenaCartaoWarn`, o risco de flap é real. `warn` segue visível
   no Prometheus UI/Grafana; nada se perde. Promover `warn` depois é um
   adendo de uma linha. Críticos cobertos: `PipelineFailed/Stale`,
   `FreshnessCritical`, `QuarentenaCritical`, `QuarentenaCartaoCritical`,
   `PipelineHealthCritical`, `DQScoreFail`.
3. Segredo fora do repo (ADR-008):    `bot_token_file` =
   `/run/secrets/telegram_bot_token` (arquivo local gitignored
   `secrets/`, chmod 600, montado `:ro` pelo compose) — verificado
   empiricamente que a v0.28.0 aceita o campo (boot limpo, sem
   `envsubst`/shell na imagem, sem imagem custom). `chat_id` é
   versionado (id numérico, não é segredo); placeholder não-zero
   (`0` é rejeitado no load como ausente — achado empírico) até o
   operador trocar pelo real. Contrato trava: nenhum `bot_token`
   inline, rota critical→telegram, mount no compose
   (`test_alertmanager_telegram_sem_segredo_versionado`).
4. Passos de operador (fora do repo, runbook): criar o bot no
   BotFather → adicionar ao grupo → obter `chat_id` (ex: @getmyid_bot)
   → gravar o token em `secrets/telegram_bot_token` → trocar `chat_id`
   no `alertmanager.yml` → restart do serviço. Sem o arquivo, o boot
   segue normal e a falha de envio aparece no log (gap auto-evidente).

Consequências:
- Até o operador concluir o item 4, críticos tentam entrega e falham
  com log (visível) — `warn` segue UI-only; nenhum alerta some em
  silêncio além do já documentado `blackhole` para não-críticos.
- Nenhuma mudança em testes/compose (além do mount)/dashboard/exporter:
  é só roteamento — o diff prova o escopo cirúrgico.
- Qualquer mudança nesta decisão volta para aprovação antes de prosseguir.

---

ADR-058
Título: fact_presenca e fact_votacao (Câmara) — grão, fontes, regra
"só Encerrada conta", normalização de situacaoItem/voto

Status:
Aceito — Sprint 27, Onda 1 (branch sprint/27-pauta-controle)

Contexto:
`PROJECT_CONTEXT.md §7` já especifica `fact_presenca` (grão
parlamentar/sessão, colunas `resultado`, `is_ausencia_injustificada`)
e `fact_votacao` (grão parlamentar/votação, colunas `voto`,
`seguiu_partido`), e `§8` define `taxa_ausencia` e `indice_alinhamento`
sobre essas duas fatos — mas nenhuma das duas tinha modelo dbt
materializado (`pipeline/gold/models/` não continha `fact_presenca.sql`
nem `fact_votacao.sql`).

ADR-032 já registrou essa lacuna: `taxa_ausencia`/`indice_alinhamento`
ficam fora do payload de `/agent/parlamentar` "porque dependem de
`fact_presenca`/`fact_votacao`, ainda inexistentes no Gold", prevendo
que fatos futuras ampliariam o payload via amendment, sem mudar a
fronteira. Este ADR fecha essa dívida (a ampliação do payload agent
fica como amendment futuro, fora desta onda).

Fontes confirmadas (evidência viva do bloco B do POC de pauta, mais
documentação pública):
- `GET /eventos` — descoberta e metadados de sessão.
- Presença: arquivo em lote `eventosPresencaDeputados-{ano}.json`
  (2026 = 58.756 linhas) — semântica **só-presença**: cada linha
  `(idEvento, dataHoraInicio, idDeputado)` significa PRESENTE; não há
  linha de falta nem campo de resultado. Rota REST
  `/eventos/{id}/deputados` é só roster (sem flag) — **não serve**.
- `GET /votacoes`, `GET /eventos/{id}/votacoes`, `GET /votacoes/{id}/votos`
  (nominal: `tipoVoto`, `dataRegistroVoto`, `deputado_.id`), `GET
  /votacoes/{id}/orientacoes` (`orientacaoVoto`, `siglaPartidoBloco`,
  `codTipoLideranca` P/B).

Escopo restrito à Câmara nesta ADR (Senado: grão e nomenclatura próprios,
onda/ADR futura — ver Fora de escopo).

Decisão:
1. **Grão:**
   - `fact_presenca`: 1 linha por `(id_parlamentar, id_evento)`.
   - `fact_votacao`: 1 linha por `(id_parlamentar, id_votacao)`.
2. **Regra "só Encerrada conta":** eventos com `situacao != "Encerrada"`
   nunca alimentam `fact_presenca` (lista de evento futuro/em andamento
   é lista de **esperados**, não comparecimento real). Gate explícito por
   `situacao` via join com `/eventos` antes de qualquer promoção.
   Regra equivalente para `fact_votacao`: `GET /votacoes/{id}` **não tem
   campo de status** — votação listada = resultado registrado =
   encerrada. Gate = linha com `descricao`/`aprovacao` presente **e**
   evento (`idEvento`) com `situacao = "Encerrada"`.
3. **Normalização** — mesmo padrão ADR-024 (par `_bruto` +
   `_normalizada`, sentinela `nao_mapeado`, de-para versionado com
   teste, nunca `NULL` silencioso):
   - `fact_presenca`: fonte só-presença ⇒ `resultado_normalizado`
     ∈ {`presente` (linha existe), `ausente` (derivado: em exercício
     sem linha)}. **"Falta justificada" não existe nesta fonte** —
     `is_ausencia_injustificada` nasce NULL (desconhecido, não `false`).
   - `fact_votacao`: `voto_normalizado` ∈ {`sim`, `nao`,
     `abstencao`, `artigo17`, `nao_mapeado`} + `obstrucao` como
     candidato explícito (valor conhecido de outras votações, não
     observado na amostra 2611313-31, n=396: Sim 346, Não 46,
     Abstenção 3, Artigo 17 = 1). "Ausente" **não** é `tipoVoto` — é
     derivado (sem linha em `/votos`), igual à presença.
4. **`seguiu_partido`:** cruzamento `voto_normalizado` ×
   `orientacaoVoto`, resolvendo o partido do parlamentar no as-of da
   data do evento via `dim_parlamentar` (SCD2, ADR-020) — join por
   `exists`, nunca `inner join` direto pelo id natural.
   `orientacaoVoto` vazio (`''`) = bancada sem orientação ⇒
   `seguiu_partido` NULL; `Liberado` = sem cobrança ⇒ NULL (não
   "alinhado"); `artigo17`/`abstencao`/outros não-binários ⇒ NULL.
   Implementação: comparação sem acento/caixa via `translate()`
   (mesma técnica do macro `nome_normalizado`).
5. **FKs e nullability** (constelação, ADR-012; institucional ADR-010):
   - `fact_presenca.id_parlamentar` → `dim_parlamentar`, NOT NULL
     (via `exists` as-of na data do evento).
   - `fact_presenca.id_orgao` → `dim_orgao`, NOT NULL (sigla `CD`).
   - `fact_presenca.data_sk` → `dim_data`, NOT NULL.
   - `fact_votacao.id_parlamentar` → `dim_parlamentar`, NOT NULL.
   - `fact_votacao.id_orgao` → `dim_orgao`, NOT NULL.
   - `fact_votacao.data_sk` → `dim_data`, NOT NULL.
   - `run_id`, `pipeline_version`, `execution_timestamp`,
     `source_version` em toda linha (RF-12).
6. **Quarentena:** linhas cujo FK não resolve vão para
   `fact_presenca_quarantine`/`fact_votacao_quarantine` (ADR-018/022).
   Motivos: `evento_nao_resolvido`/`votacao_sem_evento`,
   `evento_nao_encerrado`, `parlamentar_nao_resolvido`,
   `data_nao_resolvida`, `orgao_nao_resolvido`. Pontes efêmeras
   `presenca_parlamento_classificacao` /
   `votacao_parlamento_classificacao` centralizam a regra (padrão
   ADR-017: fato consome `resolvido`, quarentena o resto).
7. **Bronze incremental do domínio** (fonte lógica `camara_votacao`,
   fora de FONTES/PipelineRun — precedente dos parlamentares, ADR-020):
   watermark próprio `watermark_camara_votacao` (teto da janela, ISO
   AAAA-MM-DD); janela `[watermark, hoje]` (overlap absorvido pela
   dedup da Silver, ADR-014); sem watermark, bootstrap rolante de 90
   dias (backfill histórico = tarefa explícita do operador);
   append-only por data de execução (`camara_eventos/`,
   `camara_presenca/`, `camara_votacoes/`, `camara_votos/`,
   `camara_orientacoes/`); falha isolada log-only, nunca derruba a run.
   Silver com 5 tabelas (`silver_evento`, `silver_presenca`,
   `silver_votacao`, `silver_voto`, `silver_orientacao`), cada carga
   garantindo a tabela mesmo com Bronze vazio (via
   `garantir_tabela_silver` — `dbt build` completo nunca quebra por
   fonte ausente).

Fora de escopo explícito:
- **Tempo real / streaming de pauta:** gated pelo veredito do POC
  (Onda 0, INCONCLUSIVO em 20/09 — janela aberta). Se POSITIVO,
  tratado em ADR-059 (número reservado), sem mudar nada desta ADR.
- **Senado:** serviço unificado `/dadosabertos/votacao.json`
  (levantamento preliminar não verificado — nota de backlog, não fato
  de implementação). Exige extrator/normalização dedicados no padrão
  ADR-024. Onda/ADR futura.
- **Co-voto / grafo de coesão (frente 4), risk_index × pauta (frente
  3), payload `/agent/parlamentar` (amendment ADR-032):** dependem
  deste ADR; modelagem futura, não desta onda.
- **Endpoints da API para os novos fatos:** nenhum CU exige nesta
  versão; seguem o padrão das demais fatos quando houver requisito.

Consequências:
- `/agent/parlamentar` passa a poder entregar `taxa_ausencia` e
  `indice_alinhamento` via amendment do ADR-032, sem mudar sua
  fronteira read-only sobre o Gold (ADR-026).
- `§8` deixa de ter métrica especificada sem fonte materializada para
  essas duas linhas.
- `pipeline/normalize.py` ganha `%Y-%m-%dT%H:%M` (eventos/votações
  omitem os segundos) + teste; `pipeline/silver.py` ganha
  `garantir_tabela_silver` (reutilizável por qualquer domínio novo).
- Qualquer mudança nesta decisão volta para aprovação antes de prosseguir.

---

ADR-060
Título: Schema `control` para tabelas de controle — `main` vazio por construção

Status:
Aceito — Sprint 27, Onda 3 (branch sprint/27-pauta-controle)

Contexto:
ADR-042 isolou Silver/Gold em schemas próprios, mas manteve a tabela de
controle viva `data_quality_report` no schema `main` (default do DuckDB).
`main` não é schema de domínio — é o destino de todo nome não-qualificado.
Duas evidências de que o default como morada é armadilha, não desenho:
1. O DuckDB de produção acumulou 23 tabelas stale em `main` (cópia
   pré-ADR-042: `fact_despesa` defasado em ~465k linhas), removidas na
   Onda 2 com backup — a migração ADR-042 foi COPY sem DROP e nenhum
   guardrail impedia recriação.
2. `_garantir_silver_cgu_vazio` (`pipeline_dag.py`) criava
   `silver_cartao`/`silver_emenda` sem qualificador — caíam em `main`
   (schema errado pós-ADR-042: o dbt as lê em `silver.*`), ou seja, um
   poluente ativo de `main`, não só resíduo histórico.
O nome lógico correto já existia (`source('control', ...)` em
`sources.yml`, mapeado para o físico errado). O incidente da Sprint 20
(resíduo `main.*` calando a etapa analytics) é o custo medido.

Decisão:
1. Criar o schema de domínio `control`: único morador =
   `control.data_quality_report` (escrita exclusiva pela Silver,
   `pipeline/silver.py:_tabela_com_schema`; fonte do model Gold,
   `sources.yml` source `control`).
2. Mecânica de migração = COPY + DROP, nunca RENAME: POC em DuckDB
   1.4.5 provou que `ALTER TABLE main.x RENAME TO control.x` falha
   (Parser Error) e `SET SCHEMA` não é implementado
   (`T_AlterObjectSchemaStmt`) — `CREATE TABLE control.x AS SELECT *
   FROM main.x` + validação de contagem/colunas + `DROP TABLE main.x`,
   com backup prévio do arquivo.
3. Alinhar o default: profile dbt `dev` passa de `schema: main` para
   `schema: gold` (nada nasce em `main` por omissão); corrigir
   `_garantir_silver_cgu_vazio` para schema-qualificado (`silver.*`,
   com `CREATE SCHEMA IF NOT EXISTS silver`); `_conectar_duckdb`
   passa a garantir `control` junto de `silver`.
4. Guardrail versionado `gold/tests/main_sem_residuos.sql` (singular,
   roda em todo `dbt build` sem `--select` restritivo): ESTADO 1
   (Onda 2) permitia `data_quality_report`; ESTADO 2 = conjunto vazio
   — qualquer tabela em `main` falha o build. Verificado
   falha-com-resíduo/passa-limpo antes do merge.
5. `gold.data_quality_report` e `gold.pipeline_runs` permanecem em
   `gold` — são as cópias promovidas que a API lê (fronteira read-only
   ADR-026/031/019); `control` guarda o bruto, `gold` o promovido.

Consequências:
- `main` vazio é invariante testada, não convenção: regressão vira
  build vermelho, não descoberta tardia (padrão do fechamento sem dado
  real — lição do ADR-023).
- Arquivo físico (`data/silver/observatorio.duckdb` guardando tudo)
  segue fora de escopo (item separado, ADR-042).
- Qualquer nova tabela de controle futura nasce em `control`, nunca
  em `main` — desvio exige amendment deste ADR.
- Qualquer mudança nesta decisão volta para aprovação antes de prosseguir.

---

ADR-061
Título: Freshness granular por fonte (aposenta 24h/26h absolutas)

Status:
Aceito — Sprint 28, Ondas 0–3 (branch sprint/28-freshness-granular)

Relação com ADRs anteriores (explícita para não fragilizar a regra
"não contradizer sem ADR"):
- COMPLEMENTA o ADR-055: executa sua decisão 3 (recalibração adiada
  até as 4 séries visíveis — condição cumprida, visíveis há >24h).
  Parser, âncora conservadora e cartão-por-progresso do ADR-055
  seguem intocados.
- SUPERSEDE PARCIALMENTE o ADR-053: somente a implementação dos
  alertas `FreshnessWarn/Critical` absolutos (24h/26h sobre
  `max(lag)`). Doutrina do SLO, dashboard e série mantidos — nota
  de supersessão parcial registrada no status do ADR-053.
- COMPLEMENTA o ADR-056 (não toca): o Health Index
  (cobertura/sucesso/qualidade/performance, `calcular_health`) não
  consome lag de watermark — aposentar as réguas absolutas não
  altera o Health. Verificado no código.

Contexto:
Dívida do ADR-055, registrada no backlog pós-Sprint 26 e virando
spam real: `FreshnessWarn/Critical` (24h/26h absolutos) vivem
disparados sem incidente — `critical` → Telegram a cada 4h
(`repeat_interval`, ADR-057). Valores de 30/09/2026 com runs
`success` e watermarks correntes: camara `09/2026` (698h),
senado/cgu_emenda `2026` (6530h). Nenhuma fonte tem watermark com
granularidade de horas: camara é mensal (`%m/%Y`), senado/emenda
anual (`%Y`), cartão em backfill (progresso, ADR-055). Régua de
horas sobre dado mensal/anual é categoria errada de medida —
o 24h/26h nunca poderia ficar quieto. A doutrina do SLO
(`freshness_horas: 24`, `config/observability.yaml`) permanece;
o que muda é a medição, que passa a respeitar a cadência de
publicação de cada fonte.

Decisão:
1. Aposentar `FreshnessWarn/Critical` absolutas (24h/26h sobre
   `max(lag)`): nenhuma fonte as satisfaz por construção.
2. `FreshnessAnualStale` (senado, cgu_emenda): dispara quando
   `year(watermark) < year(now)` — `for: 24h`, severity `warn`.
   Promoção objetiva (sem "promovível vago"): `year(now)` menos
   `year(watermark) >= 2` → `FreshnessAnualCritical` (severity
   `critical`). 1 ano de atraso = warn, 2+ = critical.
   Graça de início de ano: a ingestão do Senado é sazonal (CSV
   anual publicado após o mês anterior) — o CSV do ano corrente
   pode legitimamente não existir em janeiro/fevereiro. A regra
   só avalia com `month(now) >= 3` (graça Jan/Fev); ano de
   referência = ano corrente. PromQL com `year()/month()/time()`
   sobre o epoch `time() - lag*3600`, sem série nova.
3. `FreshnessCamaraStale`: meses de atraso contados a partir do
   mês corrente (matemática de calendário: `year*12+month` do
   agora menos o do watermark; dentro do mês diff = 0) —
   `>= 2` warn, `>= 3` critical (`for: 1h`, dado mensal move
   devagar). 1 mês de graça cobre o delay de publicação da fonte.
4. Cartão mantém `FreshnessCartaoStalled` (progresso, ADR-055) —
   intocado.
5. Limiares em `config/observability.yaml` (ADR-008, zero hardcode):
   `freshness_camara_warn_meses_atraso: 2`,
   `freshness_camara_critical_meses_atraso: 3`,
   `freshness_anual_mes_inicio: 3` (graça),
   `freshness_anual_critical_anos_atraso: 2` — com os campos
   espelho no modelo pydantic (`extra="forbid"` exige os dois
   juntos) e teste de correspondência alerts↔yaml na Onda 2.
   Onda 0 não toca o yaml (quebraria o load sem o modelo);
   valores decididos aqui, implementados na Onda 1.

Consequências:
- Telegram silencia com dados correntes (verificado contra 30/09
  antes de mergear); atraso genuíno volta a alertar por fonte.
- O mecanismo "critical repete a cada 4h" (`repeat_interval`)
  permanece: um critical VERDADEIRO continua repetindo — domínio
  de roteamento do ADR-057, fora do escopo desta sprint (desenho
  vigente registrado, não dívida nova).
- Granularidade nova de fonte exige regra própria — e a Onda 2
  trava isso com teste que falha quando uma fonte de
  `pipeline_exporter._FONTES` não aparece em nenhuma expr
  `Freshness*` (critério de aceite anti-recaída).
- Qualquer mudança nesta decisão durante as ondas paralisa a sprint
  e volta para aprovação antes de prosseguir.

---

ADR-062
Título: Revisão do `risk_index` — HHI redefinido, score de volume e camada de ML não supervisionada

Status:
Aceito — Sprint 29, Ondas 0–1 (branch sprint/29-risk-index)
(Nota 15/10/2026, ADR-063: item 4 emendado por partial pooling — ver ADR-063.
Nota 16/10/2026, ADR-063 Rejeitado: emenda não adotada; item 4 original mantido.)

Relação com ADRs anteriores (explícita para não fragilizar a regra
"não contradizer sem ADR"):
- SUPERSEDE o ADR-003 (fórmula do `risk_index`, pesos uniformes 0.2).
  Os pesos 0.2 seguem vigentes em produção até a ativação do
  `model_version` 1 (Sprint 29, Onda 3) — ver Consequências.
- EXECUTA a revisão de pesos prevista no ADR-029 (dado real ≥ 12 meses
  no Gold: 2023–2025). A conformidade com os critérios do ADR-029 está
  no Anexo, item a item, com o que ainda está pendente.
- ALTERA PARCIALMENTE o ADR-027: somente a definição do
  `supplier_dependency_score` (média simples → média ponderada por
  valor) e a lista de scores (5 → 6). As demais fórmulas do ADR-027
  (`political_exposure`, `expense_anomaly`, `network_influence`)
  permanecem intocadas.
- ESCLARECE o ADR-002: passam a existir dois Isolation Forests; o de
  despesas fica inalterado.

Contexto:
O ADR-003 fixou pesos uniformes (0.2) como baseline e o ADR-029
condicionou sua revisão a dado real de pelo menos um ciclo completo no
Gold, hoje satisfeito (2023–2025). Não há rótulo de risco: um modelo
supervisionado treinado contra a `regra_anomalia` (ADR-002) seria
circular — reproduziria a regra que o gerou. Além disso, o HHI aparece
em duas direções (`supplier_concentration_score` e
`supplier_dependency_score`), o que torna os dois correlacionados por
construção se não forem redefinidos. Por fim, a observação empírica de
parlamentares gastando 10x ou mais que outros no mesmo período e UF não
tem sinal correspondente: nenhum score atual compara o parlamentar com
seus pares (a `expense_anomaly` compara cada despesa com o histórico do
próprio parlamentar).

Decisão:
1. Scores (todos com Min-Max para [0,1], universo = parlamentares do
   período de análise; Min-Max do ADR-003 mantido):
   - C (concentração, parlamentar→fornecedores):
       HHI_p = Σ_f (v_pf / V_p)²,   C_p = norm(HHI_p)
   - D (dependência, fornecedor→parlamentares, agregada ao parlamentar):
       HHI_f = Σ_p (v_pf / V_f)²
       D_p = norm( Σ_f (v_pf / V_p) · HHI_f )
     Mesma fórmula em direções opostas. Spearman(C, D) é calculado e
     registrado a cada execução; |ρ| > 0,8 abre revisão de design.
   - E (`political_exposure`), A (`expense_anomaly`) e N
     (`network_influence`, PageRank): definições inalteradas (ADR-027).
   - V (volume por pares): item 4.
   Total: 6 scores.

2. ALTERAÇÃO DECLARADA (ADR-027): D_p passa de média simples de HHI_f
   para média ponderada por v_pf / V_p. Fornecedor grande passa a pesar
   mais. Migração: o D antigo e o novo foram comparados na janela de
   referência (Anexo); rankings históricos mudam e a mudança é
   registrada no CHANGELOG.

3. Índice base (CRITIC, sem rótulo), sobre os 6 scores, na janela de
   referência:
     r_jk = Spearman(s_j, s_k)
     C_j  = σ_j · Σ_k (1 − r_jk)     (1−r, não 1−|r|: correlação negativa
                                       = conflito = mais informação, como
                                       no CRITIC original)
     σ_j  = desvio-padrão amostral (ddof = 1)
     w_j  = C_j / Σ_k C_k
     base_p = Σ_j w_j · s_pj
   σ_j = 0 → w_j = 0 e aviso nos diagnósticos (coluna constante também
   sai da soma de correlação das demais); todos σ_j = 0 → erro
   explícito, nunca fallback silencioso. w_j < `w_min_aviso` (config)
   gera aviso, sem piso forçado.

4. Score de volume V:
     meses_p = dias de sobreposição entre o período e a união dos
               intervalos [effective_date, end_date) de dim_parlamentar
               do id_parlamentar (intervalos contíguos unidos, para que
               troca de partido não conte como saída) / 30,4375
     x_p  = total_gasto_p / meses_p
     g(p) = (casa, UF) no período; se |g| < `n_min_pares` → grupo (casa)
     z_p  = (ln x_p − mediana_g) / (1,4826 · MAD_g)
     V_p  = norm( max(0, z_p) )
   Guardas:
     - x_p ≤ 0 → V_p = 0 (ln indefinido)
     - meses_p < `meses_min` → V_p = 0, marcado como "janela curta"
     - MAD_g = 0 → usa o grupo (casa); se também for 0 → V_p = 0 + aviso
     - norm aplicado após max(0, z), sobre o universo do período;
       max = min → norm = 0
   Valores iniciais (config, a calibrar na fase DS): `n_min_pares` = 10,
   `meses_min` = 3. Valor adotado após calibração: ver Anexo.

5. Camada ML: Isolation Forest sobre [C, D, E, N, V] — sem A, para não
   contar duas vezes o IF de despesas (ADR-002):
     ml_p = norm( −score_samples(IF) )
   contamination = "auto", sem threshold de decisão, `random_state` em
   config (`risk.random_state`).

6. Composição final:
     risk_index_p = (1 − λ) · base_p + λ · ml_p,   λ = `risk.lambda_ml` = 0,25

7. Versionamento (substitui a ideia de congelar por `pipeline_version`,
   que segue 0.1.0 estático):
   - `model_version` próprio, independente de `pipeline_version`.
   - Artefato por `model_version`: pesos CRITIC + parâmetros de V
     (`n_min_pares`, `meses_min`) + IF serializado (joblib) + janela de
     referência + `random_state` + sha256 do conjunto.
   - Armazenamento: MinIO, prefixo `models/risk/{model_version}/`;
     registro (model_version, hash, janela, criado_em, run_id) na tabela
     de diagnósticos.
   - Cada execução grava `model_version` e hash junto dos scores,
     permitindo reproduzir qualquer run.
   - Recalibrar = novo `model_version`, por comando explícito, nunca
     automático. Mudou a janela, o λ ou o método → novo `model_version`.

8. SHAP restrito à camada ML (item 5). Pin exato, grupo opcional próprio
   (ex.: `analytics-explain`), usado só no job batch, fora do grupo
   `api`. Build ARM validado na A1 (aarch64): `shap==0.49.1`,
   `TreeExplainer` sobre IF 200×5 / 50 árvores em 0,2 s, pico ~209 MB.
   Fallback se algum build futuro falhar: permutation importance (só
   scikit-learn).

9. Diagnósticos: tabela dedicada `control.risk_model_diagnostics`, formato
   longo (`run_id`, `model_version`, `execution_timestamp`, `metric`,
   `key`, `value`, `status`), mais log estruturado com `run_id`.
   (`control.data_quality_report` tem grão (run_id, tabela) com
   contagens, incompatível com série longa de métricas.) Métricas por
   execução: Spearman(C,D); Spearman(V, C|D|E|A|N); pesos CRITIC;
   estabilidade (Spearman do ranking, Jaccard top-10%) contra a execução
   anterior no mesmo `model_version`; casos com V = 0 por janela curta.
   Status "revisar" quando |ρ(C,D)| > 0,8. Sem regra Prometheus neste
   ADR (granularidade nova exige regra própria, como no ADR-061).

10. Validação: (a) qualitativa em casos públicos conhecidos
    (PROJECT_CONTEXT §1.4), por categorias, com fonte oficial anexada e
    teste de recall do ranking, sem afirmar nada sobre pessoas;
    (b) estabilidade: Spearman do ranking ≥ 0,90 e Jaccard do top-10%
    ≥ 0,70 entre execuções consecutivas no mesmo `model_version`
    (baselines a calibrar com janelas históricas).

11. Configuração (ADR-008): `risk.pesos` e a validação "> 0, soma 1" de
    `pipeline/config.py` saem; entram em `RiskSettings`: `lambda_ml`,
    `n_min_pares`, `meses_min`, `random_state`, `janela_referencia`,
    `periodo_analise`, `w_min_aviso`, parâmetros do IF e `model_version`
    ativa.

12. Linguagem: `risk_index` é "indicador para investigação"; nunca
    "irregularidade" ou "corrupção".

Esclarecimento ao ADR-002:
Existem dois Isolation Forests. O de despesas (nível despesa,
contamination = 0.05, threshold < −0.1) permanece inalterado. O de
risco (nível parlamentar, score contínuo, sem threshold) é novo. A
distinção é documentada em `docs/data/data_dictionary.md`.

Consequências:
- Pesos derivados dos dados em vez de arbitrados; ranking estável por
  congelamento, com recalibração explícita e rastreável.
- O ranking muda por D (item 2); a mudança é documentada e comparada.
- Nova dependência (`shap`), restrita ao batch.
- "5 scores" vira "6 scores" em PROJECT_CONTEXT (§8, §9, RF-03, CU-05),
  registry da Feature Store e `config/analytics.yaml`.
- ADR-003: Superseded by ADR-062. Vigência operacional: os pesos 0.2
  continuam em produção até a ativação do `model_version` 1 (Onda 3);
  a ativação obedece ao ADR-029 (pesos só mudam por ADR, com
  renormalização no mesmo período e comparação histórica antes/depois).
- Qualquer mudança nesta decisão durante as ondas paralisa a sprint e
  volta para aprovação antes de prosseguir.

Anexo — Calibração (run 47c704df, janela 2023–2025, `n_min_pares` = 8):
Relatório: `reports/risk_calibration/risk_calibration_47c704df.{json,md}`.
O run 8679aa6a (base `n_min` = 10) está SUPERADO e não deve ser citado.

a) Universo: 535 / 529 / 553 parlamentares pontuados (2023 / 2024 /
   2025), zero descartado; 2026 fora (incompleto e ano eleitoral).

b) Pesos CRITIC (pool | 2023 | 2024 | 2025 | amplitude):
     C 0.174 | 0.185 | 0.168 | 0.174 | 0.017
     D 0.174 | 0.174 | 0.174 | 0.179 | 0.005
     E 0.164 | 0.186 | 0.131 | 0.148 | 0.055
     A 0.114 | 0.113 | 0.109 | 0.123 | 0.014
     N 0.231 | 0.232 | 0.236 | 0.244 | 0.012
     V 0.143 | 0.110 | 0.182 | 0.131 | 0.072
   Nenhum peso abaixo de `w_min_aviso` (0,05). E e V são os menos
   estáveis entre anos.

c) Correlações: Spearman(C,D) = 0,217 / 0,156 / 0,191 (guarda de 0,8
   longe). Spearman(V,N) = +0,283 / +0,242 / +0,210;
   Spearman(V,C) = −0,153 / −0,113 / −0,093.

d) D antigo × novo (ADR-027 alterado): Spearman 0,296 / 0,303 / 0,353;
   Jaccard do top-10% 0,241 / 0,165 / 0,287; deslocamento médio de
   posição 146 / 139 / 139; média do score 0,54→0,71 / 0,57→0,72 /
   0,58→0,73. Não é ajuste fino: é outro sinal.

e) O "10x" mora nas caudas, não no corpo: R² de ln(total) com meses →
   +UF → +casa = 0,000→0,065→0,137 (2023), 0,039→0,130→0,147 (2024),
   0,027→0,095→0,095 (2025). Razão residual p90/p10 = 3,94 / 2,09 /
   1,86; p99/p1 = 42,1 / 13,3 / 20,0. 2023 é ano de posse (1º/02):
   49,7% com ano parcial e R² de meses = 0,000, mantido no pool e
   citado como atípico.

f) `n_min_pares`: adotado 8 (= bancada mínima por UF; config-only,
   dentro de "a calibrar"). Grupos (casa, UF) abaixo de 8: Câmara 8 / 9 /
   2 e Senado 27 / 27 / 27 (todos). Fallback para nível de casa em
   27,9% / 26,5% / 16,6% dos parlamentares. Correção de registro: a
   Câmara também cai no fallback (UFs de 8 a 9 cadeiras); nenhum texto
   pode afirmar "Câmara em nível de UF". Sensibilidade do V contra a
   base 8, `n_min` = 10: Spearman 0,936 / 0,948 / 0,903 e Jaccard do
   top-10% 0,742 / 0,767 / 0,556 — o ranking global concorda, mas a
   composição da cauda depende da regra de fallback.

g) Partial pooling: `delta_uf` (R² incremental da UF) = 6,5 / 9,1 / 6,8
   pp, acima do gatilho de 5 pp nos três anos. A UF é a maior
   componente explicada e o fallback a descarta para 17–28% dos
   parlamentares. Encaminhamento: emenda do item 4 em ADR próprio
   (ADR-063, Sprint 29, Onda 2), antes do bootstrap dos pesos e antes do
   `model_version` 1.

h) 499 linhas SCD2 puladas: benignas (`starts_after_horizon`, janela
   2026); `n_without_interval` = 0 nos três anos.

i) Ressalva de interpretação: o CRITIC mede contraste informacional
   (dispersão e independência), não importância de risco. Um peso menor
   (ex.: A = 0,114) não significa que anomalia importe menos. Min-Max em
   scores de cauda pesada faz o σ_j depender do formato da cauda; o
   bootstrap e o CRITIC sobre postos percentuais (Onda 2) testam essa
   sensibilidade.

j) Conformidade com os critérios do ADR-029 (estado na aceitação):
   - Dado real ≥ 12 meses no Gold ......................... ATENDIDO (2023–2025)
   - Renormalização Min-Max no mesmo período ............... ATENDIDO (por ano)
   - Distribuições empíricas de cada score ................. PENDENTE (Onda 2)
   - Sensibilidade do risk_index por peso (robustez) ....... PENDENTE (Onda 2)
   - Dataset de scores versionado + ranking histórico
     `risk_index` antes (0.2) × depois ..................... PENDENTE (Onda 3)
   - Validação de face (casos públicos, Analista de
     Controle) ............................................. PENDENTE (Onda 3)
   A substituição de `risk.pesos` em produção só ocorre com os itens
   PENDENTES atendidos.

Anexo — Robustez dos pesos e sensibilidade (retrato de 20/10/2026;
runs c21c193e e a9212439):
Relatórios: `reports/risk_calibration/risk_calibration_c21c193e.{json,md}`
(estágio `baseline`) e `risk_robustness_a9212439.{json,md}` (estágio
`robustness`). Regra do ADR-062 para o `V` (ADR-063 Rejeitado),
`n_min_pares` = 8.

k) Retrato e reprodutibilidade: Gold reconstruída em 20/10 às 03:55; os
   dois relatórios foram gerados em sequência sobre o mesmo retrato, com
   o mesmo `data_fingerprint` (totals 9c1285c2fc20, pairs a682182f403a,
   groups 79d47e74a015, external c71ecaa19227, intervals 070459fa7a3c;
   1617 parlamentares-ano, 117791 pares, 2342 intervalos SCD2) e o mesmo
   `config_sha256` (9b9e6eff…). O estágio é reprodutível: uma nova
   execução difere apenas em 1e-16 a 1e-14 (ruído de soma do DuckDB), e
   os sorteios do bootstrap são idênticos. O run a2dc3cb2 foi superado.

l) Pesos CRITIC no retrato de 20/10 (pool | 2023 | 2024 | 2025):
     C 0.1743 | 0.185 | 0.168 | 0.174
     D 0.1736 | 0.174 | 0.174 | 0.179
     E 0.1640 | 0.186 | 0.131 | 0.148
     A 0.1142 | 0.113 | 0.109 | 0.123
     N 0.2312 | 0.232 | 0.236 | 0.244
     V 0.1427 | 0.110 | 0.182 | 0.131
   Nenhum peso abaixo de `w_min_aviso`. Estes pesos concordam com os do
   run 47c704df (08/10) com diferença máxima de 4e-5. O run 721888cc
   (16/10) diferiu em até 7e-3 (A = 0.1212): aquele retrato foi um ponto
   fora da curva, de causa ainda não identificada, e a reconstrução de
   20/10 voltou a concordar com 08/10. O `model_version` 1 deve ser
   calibrado sobre um retrato com `data_fingerprint` registrado, como
   este.

m) Bootstrap por parlamentar (1000 sorteios, intervalo de 95%; o
   parlamentar é reamostrado com todas as suas linhas-ano). O peso
   uniforme é 1/6 = 0.1667:
     C 0.1743 [0.1605; 0.1888]  contém 1/6
     D 0.1736 [0.1644; 0.1837]  contém 1/6
     E 0.1640 [0.1519; 0.1765]  contém 1/6
     A 0.1142 [0.0992; 0.1287]  abaixo de 1/6
     N 0.2312 [0.2143; 0.2495]  acima de 1/6 (maior peso em 100% dos
                                sorteios)
     V 0.1427 [0.1307; 0.1555]  abaixo de 1/6
   C, D e E são estatisticamente indistinguíveis do peso uniforme; a
   diferença do N, do A e do V em relação ao uniforme é real, no sentido
   de não ser erro amostral dos pesos.

n) Distribuição empírica de cada score (pool, n = 1617):
     score  zeros   assimetria  p50    p95    p99
     C      0.2%     2.60       0.131  0.483  0.875
     D      0.2%    -0.84       0.745  0.959  0.995
     E      0.7%     2.07       0.128  0.422  0.667
     A      1.9%     3.51       0.104  0.325  0.650
     N      0.2%     1.17       0.234  0.628  0.848
     V     50.2%     2.17       0.000  0.362  0.566
   C, E, A, N e V têm cauda direita pesada; o Min-Max comprime o corpo
   da distribuição em torno dos extremos. O `V` tem metade de zeros por
   construção (`max(0, z)`). O `D` é assimétrico à esquerda.

o) Normalização: CRITIC sobre postos percentílicos (pool) dá C 0.172,
   D 0.150, E 0.180, A 0.153, N 0.198 e V 0.146 (diferença máxima de
   0.039 para o Min-Max). O A sobe de 0.114 para 0.153 e o N cai de
   0.231 para 0.198: parte do contraste que o CRITIC atribui ao N e ao A
   vem do formato da cauda. Concordância entre o índice Min-Max e o
   índice por postos, por ano (2023 | 2024 | 2025): Spearman 0.803 |
   0.826 | 0.776; Jaccard do top-10% 0.385 | 0.309 | 0.231; deslocamento
   médio de posição 70 | 66 | 77. A escolha de normalização muda a
   composição do topo mais do que a escolha dos pesos.

p) Sensibilidade do ranking do índice base (referência = pesos CRITIC
   do pool; índice base de 6 scores, sem a camada de ML). Spearman |
   Jaccard do top-10% por ano (2023 | 2024 | 2025):
     pesos uniformes   0.977 0.982 0.975 | 0.688 0.656 0.723
     pesos por postos  0.989 0.993 0.991 | 0.770 0.860 0.836
     bootstrap         0.999 0.999 0.999 | 0.923 0.938 0.934
     Dirichlet(50)     0.947 0.961 0.951 | 0.662 0.645 0.667
   Intervalo de posição (95%) por parlamentar, largura mediana: bootstrap
   20 | 20 | 22 posições (3,7% | 3,8% | 4,0% do universo); Dirichlet(50)
   141 | 134 | 151 posições (26% | 25% | 27%). Fração dos membros do
   top-10% que permanecem no top em pelo menos 90% dos sorteios:
   bootstrap 0.907 | 0.906 | 0.911; Dirichlet(50) 0.370 | 0.377 | 0.304.

q) Leitura (condicional às perturbações testadas): o ranking global é
   robusto aos pesos e ao erro amostral deles; a composição do top-10%
   é sensível a perturbações de peso da ordem de ±0.05 por score
   (Dirichlet com concentração 50, valor a calibrar) e, mais ainda, à
   normalização. Para uso, isto sugere comunicar o `risk_index` como
   posição relativa ou faixa de prioridade, com o intervalo de posição,
   e não como um corte rígido do top-10%. O `risk_index` segue sendo um
   "indicador para investigação"; nada nesta análise afirma algo sobre
   pessoas.

r) Encaminhamento (não decisório): o efeito da normalização sugere um
   ADR futuro sobre normalização robusta de cauda (por exemplo,
   winsorização ou postos percentílicos). Este anexo não altera o
   Min-Max do ADR-003.

s) Estado dos critérios do ADR-029 (atualiza a matriz do item j):
   - Distribuições empíricas de cada score ............. ATENDIDO (item n)
   - Sensibilidade do risk_index por peso (robustez) ... ATENDIDO para o
     índice base (itens m, o e p); a camada de ML ainda não existe
   - Dataset de scores versionado + ranking histórico
     `risk_index` antes (0.2) × depois .................. PENDENTE (Onda 3)
   - Validação de face (casos públicos, Analista de
     Controle) ......................................... PENDENTE (Onda 3)
   A substituição de `risk.pesos` em produção continua condicionada aos
   itens PENDENTES.

---

ADR-063
Título: Partial pooling no score de volume V — emenda do item 4 do ADR-062

Status:
Rejeitado — Sprint 29, Onda 2 (aceite 15/10/2026; veredito 16/10/2026:
A1 FAIL na Câmara 2023–2024 e A2 FAIL na Câmara; vale a regra do
ADR-062, `n_min_pares` = 8)

Relação com ADRs anteriores (explícita para não fragilizar a regra
"não contradizer sem ADR"):
- EMENDA o ADR-062 somente no item 4 (regra de grupo e escala do `V`).
  Os itens 1–3 e 5–12 do ADR-062 permanecem. As guardas do item 4
  (x_p ≤ 0, `meses_min`, janela curta) permanecem.
- Não toca ADR-003, ADR-027 nem ADR-029. A conformidade com o ADR-029
  continua sendo medida no Anexo do ADR-062.
- Se aceito, o ADR-062 recebe uma nota de status apontando para este
  ADR; o texto original do ADR-062 não é reescrito.

Contexto:
A calibração do run 47c704df (Anexo do ADR-062) mostrou que a UF é a
maior componente explicada do gasto: `delta_uf` = 6,5 / 9,1 / 6,8 pp
(2023 / 2024 / 2025), acima do gatilho de 5 pp. Com `n_min_pares` = 8,
17–28% dos parlamentares ainda caem no fallback de nível de casa, o que
descarta o efeito de UF justamente onde os grupos são pequenos. A
composição da cauda do `V` depende dessa regra: Jaccard do top-10% entre
`n_min` 8 e 10 = 0,74 / 0,77 / 0,56. No Senado, as bancadas por UF são de
3 senadores, e a localização por UF não é estimável com esse N.
O fallback binário joga fora toda a informação de UF abaixo do limiar e
a usa por inteiro acima dele; o encolhimento (partial pooling) usa a
informação de UF na medida em que o N a sustenta.

Decisão:
1. Elegíveis: os mesmos do ADR-062 (x_p > 0, meses_p ≥ `meses_min`,
   casa e UF presentes). Para a casa c e a UF u, no período:
     n_u    = número de elegíveis em (c, u)
     m_u    = mediana de ln x_p em (c, u)
     m_c    = mediana de ln x_p em c

2. Localização encolhida:
     m*_u = (n_u · m_u + k_c · m_c) / (n_u + k_c),   k_c > 0
   n_u grande → m*_u ≈ m_u; n_u pequeno → m*_u ≈ m_c; k_c → ∞ reproduz
   o nível de casa. O peso do dado da UF é λ_u = n_u / (n_u + k_c).

3. Escala pooled por casa:
     s_c = 1,4826 · mediana_{p ∈ c} | ln x_p − m*_u(p) |
   A escala usa todos os elegíveis da casa (N grande), não o MAD de cada
   grupo. s_c = 0 → V_p = 0 para a casa + aviso (substitui a regra
   "MAD_g = 0" do ADR-062).

4. Score:
     z_p = (ln x_p − m*_u(p)) / s_c
     V_p = norm( max(0, z_p) )
   com norm sobre o universo do período, como no ADR-062.

5. `n_min_pares` deixa de governar o `V`. Permanece apenas como
   comparador (regra do ADR-062) nos diagnósticos até a Onda 3.

6. Calibração de k_c (por casa), por validação leave-one-out sobre os
   elegíveis: para cada p, a previsão de ln x_p usa m*_u calculado sem
   p (mediana dos demais da UF, encolhida para a mediana da casa também
   sem p). Erro = | ln x_p − previsão |. k_c é o valor da grade
   `pooling.k_grid` que minimiza o erro absoluto médio agregado nos
   anos da janela de referência; empate → maior k (mais conservador).
   Comparadores medidos no mesmo critério: `casa_only` (k → ∞) e a
   regra do ADR-062 (`n_min_pares` = 8). Os k_c escolhidos entram no
   artefato do `model_version` (item 7 do ADR-062). As medianas e a
   escala são recalculadas por período; só k_c é congelado.

7. Configuração (ADR-008): `pooling.k` (por casa: camara, senado) e
   `pooling.k_grid`, ambos sem default; a execução falha com erro
   explícito se `k` não estiver preenchido.

8. Diagnósticos novos (módulo de calibração e, na integração,
   `control.risk_model_diagnostics`):
   - `uf_share_residual`: R² de z sobre dummies de UF, por casa e ano;
   - erro LOO por esquema (`casa_only`, regra ADR-062, cada k da grade);
   - distribuição de λ_u e número de grupos com λ_u < 0,5.

9. Critérios de aceite (travados antes de ver o resultado):
   A1. `uf_share_residual` com o k escolhido menor que o da regra do
       ADR-062 nos três anos (2023–2025) para a Câmara; no Senado não
       pode piorar.
   A2. Erro LOO do k escolhido ≤ erro de `casa_only` e ≤ erro da regra
       do ADR-062, agregado nos três anos, por casa.
   Informativos (não bloqueiam): Spearman e Jaccard do top-10% do `V`
   novo contra o `V` da regra do ADR-062; pesos CRITIC recalculados;
   nenhum peso abaixo de `w_min_aviso`.
   Se A1 ou A2 falhar, vale a regra do ADR-062 (`n_min_pares` = 8) e
   este ADR passa a Rejeitado, com o resultado registrado.

10. Sequência: o bootstrap dos pesos e o CRITIC sobre postos percentuais
    (BACKLOG, Onda 2) só rodam sobre o `V` final, depois do aceite deste
    ADR e da calibração de k.

11. Linguagem: `risk_index` segue como "indicador para investigação";
    este ADR não altera esse enquadramento.

Alternativas consideradas:
- A. Manter `n_min_pares` = 8 com fallback de casa: rejeitada como
  decisão final por deixar 17–28% dos parlamentares sem efeito de UF e
  por tornar a cauda sensível ao limiar; permanece como comparador.
- B. Esta decisão (partial pooling com k calibrado por LOO).
- C. Normalizar o gasto pela cota mensal da UF: adiada. Exige dado
  externo ainda não validado nem versionado; fica no backlog.

Consequências:
- O `V` usa a informação de UF em todos os grupos da Câmara. No Senado
  (cerca de 3 por UF) espera-se k alto, ou seja, comportamento próximo
  ao nível de casa; esse limite é conhecido e documentado.
- O encolhimento troca variância por viés: não elimina o efeito
  legítimo de UF nos grupos pequenos, apenas reduz o ruído de estimá-lo.
- Um hiperparâmetro novo por casa, calibrado e congelado por
  `model_version`; recalibrar = novo `model_version`.
- O ranking do `V` muda para uma parte relevante dos parlamentares; o
  Jaccard do top-10% contra a regra atual é medido e registrado, e a
  nota de migração entra no CHANGELOG.
- Trabalho da Onda 2 (somente após o aceite): função de localização
  encolhida e escala pooled em `risk_calibration.py`, grade de k com
  validação LOO, diagnósticos novos e testes.

Resultado (veredito, 16/10/2026):
- k_search (run a615ef91): Câmara k = 8 (argmin por ano: 16 / 4 / 4);
  Senado k = 4 (4 / 2 / 4). O full (run 721888cc) roda com k = 8 e 4.
- A1 (`uf_share_residual`, regra → pooled): Câmara 0,0644 → 0,0855
  (2023) e 0,0497 → 0,0516 (2024) — piora; 0,0554 → 0,0532 (2025) —
  melhora. Senado: 0,2429 → 0,0695; 0,5043 → 0,2772; 0,3874 → 0,2654.
  FAIL na Câmara em 2023–2024.
- A2 (erro LOO médio nos três anos): Câmara 0,2706 (regra do ADR-062)
  vs 0,2711 (k = 8) vs 0,2796 (`casa_only`) → FAIL por 0,0005; Senado
  0,5676 (regra) vs 0,5455 (k = 4) → passa.
- Variante fora da amostra (`a1_loo`, informativa): reprova em 2 de 3
  anos na Câmara (passa em 2023, 0,0752 → 0,0684; piora em 2024–2025).
- Conclusão: A1 e A2 falham na Câmara → **ADR-063 Rejeitado**; vale a
  regra do ADR-062 (`n_min_pares` = 8). A causa é estrutural: nos
  grupos grandes da Câmara a regra binária já remove a localização de
  UF por inteiro, e o encolhimento retém parte dela (λ_u < 1). O ganho
  observado está no Senado; a hipótese de ganho no fallback da Câmara é
  interpretação apoiada na simulação sintética e no `a1_loo` — não
  medida nos dados reais.
- Evidência: `reports/risk_calibration/risk_k_search_a615ef91.{json,md}`
  e `risk_calibration_721888cc.{json,md}`.
- Config de cada run: `config/risk_calibration.yaml` (sha256
  `cbdea3ae532649cc3d40ae413983c2168be011c24ca7ca38aa2af4f3edbaf77f`)
  no k_search; `risk_calibration_721888cc.config.yaml` (sha256
  `c3a35a4007fc3591ef95454a3be6834b873dad53452f7fdbb7a3163efda3db35`)
  ao lado do relatório do full.

---

ADR-064
Título: Contrato do `model_version` do risk_index — artefato, registro, ativação e estabilidade

Status:
Aceito — Sprint 29, Onda 3 (21/10/2026, branch sprint/29-risk-index)

Relação com ADRs anteriores (explícita para não fragilizar a regra
"não contradizer sem ADR"):
- DETALHA o item 7 do ADR-062 (versionamento): o ADR-062 define que
  existe um `model_version` com artefato e hash; este ADR define o que
  o artefato contém, onde é registrado, como é ativado e como a
  estabilidade é medida. Não altera fórmulas, scores nem pesos do
  ADR-062 e não reabre o ADR-063 (Rejeitado).
- CUMPRE o critério do ADR-029 de dataset versionado e fixa a
  condição de ativação que o ADR-062 já declara (itens PENDENTES do
  Anexo, item s).
- Não toca o ADR-002 nem o ADR-003; os pesos 0.2 seguem vigentes até a
  ativação.

Contexto:
O Anexo do ADR-062 mostrou que o mesmo código e a mesma configuração
produzem pesos diferentes quando o retrato da Gold muda: o run de
16/10 (721888cc) diferiu em até 7e-3 do de 08/10 e do de 20/10, que
concordam entre si a 4e-5. A investigação do CHANGELOG localizou a
mudança na entrada (só o score A, 599 linhas da janela, mudou).
Duas consequências para o desenho:
1. O artefato precisa registrar a identidade dos dados e das fontes
   de que os pesos dependem, não apenas os pesos.
2. Congelar os pesos não congela os scores: o Min-Max é recalculado
   sobre o universo do período (ADR-062, item 1), então um refresh da
   fonte pode mover os scores e o ranking mesmo com `model_version`
   fixo. O contrato precisa medir isso, não escondê-lo.

Decisão:
1. Identificador. `model_version` = `risk-<MAJOR>.<MINOR>`. MAJOR muda
   quando muda o método (conjunto de scores, composição, regra do V,
   camada de ML); MINOR muda quando só se recalibra (pesos, parâmetros)
   sobre um novo retrato. Cada `model_version` é imutável.

2. Conteúdo do artefato (manifesto `manifest.json` + arquivos), tudo
   com sha256 no manifesto:
   a) pesos CRITIC (pool) e por ano, janela de referência e `n_min_pares`,
      `meses_min`, regra do V, λ (item 6 do ADR-062);
   b) quando existir, o Isolation Forest de risco serializado (joblib)
      com seus parâmetros e `random_state`;
   c) versões das bibliotecas que afetam o resultado (scikit-learn,
      numpy, pandas, duckdb);
   d) identidade do código: commit do repositório e sha256 do módulo
      de calibração;
   e) identidade dos dados de calibração: o `data_fingerprint` completo
      (hashes de totals, pairs, groups, external, intervals e
      contagens) e o `config_sha256`;
   f) identidade das fontes a montante: `run_id` do passo analítico que
      gerou `risk_scores` e `expense_outliers`, `pipeline_version` e
      `source_version`, quando existirem;
   g) ids dos relatórios de calibração e de robustez que sustentam o
      artefato.
   O hash `external` passa a ser decomposto por score (E, A, N), para
   que uma mudança de entrada aponte qual score mudou.

3. Armazenamento. MinIO, prefixo `models/risk/<model_version>/`
   (ADR-062, item 7). Registro em `control.risk_model_registry`:
   `model_version`, `status` (`candidate` | `active` | `retired`),
   `created_at`, `manifest_sha256`, `data_fingerprint` (resumo),
   relatórios de origem, `activated_at` e a referência da decisão que
   autorizou a ativação.

4. Ciclo de vida.
   - Um `model_version` nasce `candidate` por comando explícito; nunca
     é recalibrado nem ativado automaticamente.
   - A ativação exige, juntas: (a) os critérios do ADR-029 atendidos
     (inclui ranking histórico antes (0.2) × depois e validação de
     face); (b) o critério de estabilidade do item 5; (c) aprovação
     humana explícita registrada no registro.
   - Há no máximo um `active`. Reverter = reativar a versão anterior.
   - Cada linha de `risk_scores` grava `model_version` e
     `manifest_sha256`, permitindo reproduzir qualquer execução.

5. Estabilidade entre refreshes. A cada mudança de retrato das fontes
   (detectada por diferença de `data_fingerprint`), roda-se uma
   recalibração em sombra (estágio `baseline`) e registra-se em
   `control.risk_model_diagnostics`:
   - desvio máximo absoluto dos pesos CRITIC em relação aos do
     `model_version` ativo (por score) e o score que mais mudou;
   - estabilidade do ranking do `risk_index` entre os pesos ativos e os
     pesos em sombra sobre os dados novos (Spearman e Jaccard do
     top-10%, limiares do item 10 do ADR-062);
   - quais hashes de entrada mudaram (por score, no `external`).
   Status "revisar" quando o desvio máximo dos pesos excede `τ_w`.
   `τ_w` tem valor inicial provisório de 5e-3 (o tamanho da anomalia de
   16/10) e NÃO pode ficar abaixo do piso de ruído medido (item 6).
   Um refresh que excede `τ_w` bloqueia a ativação de qualquer
   candidato calibrado sobre o retrato anterior e não altera o
   `model_version` ativo.

6. Piso de ruído (pré-condição de `τ_w`). Antes de aceitar um valor de
   `τ_w`, mede-se o desvio dos pesos CRITIC sob perturbações benignas da
   entrada, em cópia da Gold, sem gerar artefato: (i) ordem das linhas
   embaralhada, (ii) `random_state` do passo de anomalias trocado,
   (iii) cerca de 0,03% das despesas removidas ao acaso (o tamanho do
   crescimento observado fora da janela entre 17/10 e 20/10),
   (iv) para o `A` bruto (antes do Min-Max), quantas linhas mudam e se
   a mudança se concentra em poucos parlamentares extremos. O piso é o
   percentil 95 do desvio máximo dos pesos nessas perturbações; `τ_w`
   é fixado em pelo menos duas vezes esse piso. Se alguma perturbação
   benigna já produz desvio da ordem de 7e-3, o passo de anomalias é o
   problema (estabilidade do `A`), e abre-se item próprio no domínio do
   ADR-002 antes de qualquer ativação.

   (Nota 21/10/2026, ADR-064: item 6 executado — piso de ruído medido
   em cópia da Gold de 20/10, n = 20 por perturbação, sem artefato.
   Baseline reproduz os pesos de `c21c193e` a 8e-17. Desvio máximo dos
   pesos CRITIC: (i) ordem das linhas embaralhada, p95 7,0e-3 (máx
   8,7e-3); (ii) `random_state` do Isolation Forest trocado, p95
   8,7e-3; (iii) 312 despesas removidas ao acaso (0,032%), p95 6,7e-3
   (máx 8,7e-3); argmax quase sempre `A` (efeito de renormalização).
   Item 6(iv) executado junto: o `A` bruto moveu-se de forma ampla
   (521/529 parlamentares em 2024, média −0,038; top-5 = 5% do
   movimento), sem concentração em extremos. A cláusula de alerta
   dispara: toda perturbação benigna produz desvio da ordem de 7e-3,
   o mesmo tamanho da anomalia de 16/10 — abre-se item no domínio do
   ADR-002 sobre estabilidade do `A` antes de qualquer ativação. `τ_w`
   efetivo = max(5e-3, 2 × p95) ≈ 1,4e-2; o valor provisório do item 5
   não vale sem essa correção. Caveat: a montagem de entrada do
   experimento (`gold.fact_despesa`) difere do `risk_scores` em 302
   linhas de `a_p` (fora da janela; pesos idênticos); os desvios são
   efeitos causais numa montagem autoconsistente.)

7. Re-calibração. Mudança de janela, de método ou de qualquer
   parâmetro do item 2a gera novo `model_version` (MINOR para
   recalibração, MAJOR para mudança de método), nunca edição de um
   existente. Quando 2026 fechar, a inclusão do ano é uma recalibração
   deliberada.

8. Linguagem. `risk_index` segue "indicador para investigação"; este
   ADR não altera esse enquadramento.

Não faz parte deste ADR: o treino e a explicabilidade da camada de ML
(Isolation Forest sobre [C, D, E, N, V] e SHAP, ADR-062 itens 5 e 8) e
a escolha dos casos públicos. Eles geram artefatos que este contrato
abriga, mas são decididos depois.

Consequências:
- Todo score gravado é rastreável a um artefato imutável e aos retratos
  de dados e fontes que o sustentam; reproduzir uma execução passa a
  ser verificável e não depende de memória do operador.
- O sistema deixa de depender de que as fontes sejam estáveis: mudanças
  de entrada são detectadas, atribuídas a um score e medidas antes de
  qualquer ativação.
- Custo: duas tabelas de controle novas, a decomposição do hash
  `external` por score, um estágio em sombra a cada refresh e o
  experimento de piso de ruído antes de fixar `τ_w`.
- Limite conhecido: os scores continuam dependendo do universo do
  período por causa do Min-Max; a estabilidade do ranking é monitorada,
  não garantida. Um ADR de normalização robusta de cauda (Anexo do
  ADR-062, item r) reduziria essa dependência e permanece como
  encaminhamento futuro.
- Trabalho da Onda 3 (somente após o aceite): registro e manifesto,
  decomposição do fingerprint, estágio em sombra, diagnósticos e testes.

---

ADR-065
Título: Modelo de anomalia de despesas congelado e versionado — estabilização do `a_p`

Status:
Aceito — Sprint 29, Onda 3 (21/10/2026, branch sprint/29-risk-index)

Relação com ADRs anteriores (explícita para não fragilizar a regra
"não contradizar sem ADR"):
- EMENDA a nota de 21/10/2026 do ADR-002 nos itens B(ii), C e D(ii),
  que este ADR corrige com medições (Contexto), e no MECANISMO de B(i):
  a ordem canônica passa a ser a ordenação por valor do vetor de treino
  (item 1), que supersede a chave estável `id_despesa`; a substância de
  B(i) (ordem canônica como pré-condição universal) permanece. D(iii)
  mantém a fórmula `τ_w` ≥ 2 × p95(iii), com o valor re-medido em
  A2/A3. O texto da nota não é reescrito; ele recebe uma nota de status
  apontando para este ADR. Os itens A, B(iii) e D(i) permanecem.
- Não altera os 6 critérios, `contamination = 0.05` nem o threshold
  `-0.1` do ADR-002 (o threshold continua sendo regra de inferência,
  como o próprio ADR-002 define).
- Usa o contrato do ADR-064 (artefato, manifesto, registro, ativação)
  para o modelo de anomalia, além do modelo de risco.

Contexto:
O experimento de piso de ruído (ADR-064, item 6) mostrou que o `a_p`
move os pesos CRITIC em p95 = 7,0e-3 (ordem das linhas), 8,7e-3
(`random_state`) e 6,7e-3 (remoção de 312 despesas) — o tamanho da
anomalia de 16/10. O código do passo de anomalias
(`analytics/anomalies/anomalies.py`) treina, a cada execução, um
`IsolationForest(contamination=0.05, random_state=42)` com os demais
parâmetros no default (`n_estimators=100`, `max_samples='auto'`, isto é,
subamostra de 256 por árvore) sobre uma única feature, `valor_liquido`.

Medições em dados SINTÉTICOS (200 mil valores monetários com cauda
pesada, scikit-learn 1.8, mesma regra `decision_function < -0.1`;
3259 linhas sinalizadas na linha de base). Não são evidência sobre os
dados reais; servem para separar mecanismos e são reproduzíveis com o
script `if_stability_experiment.py` (material de apoio da sprint, fora do
pipeline), que também roda sobre os valores reais com `--duckdb`:
a) embaralhar a ordem das linhas muda 542 flags; ordenar o vetor de
   treino por valor antes do `fit` leva a 0 flags diferentes;
b) com treino ordenado, trocar a seed 42 por outras quatro muda 342,
   549, 968 e 193 flags (5,1% a 25,6% dos sinalizados);
c) remover 59 linhas (0,03%) em quatro sorteios muda 1433, 980, 38 e 125
   flags nas linhas mantidas: a mudança de tamanho do dado re-sorteia as
   subamostras e produz variação da mesma ordem da troca de seed;
d) `max_samples=None` é REJEITADO pelo scikit-learn
   (`InvalidParameterError`); `max_samples=1.0` (todas as linhas) é
   aceito, mas não elimina a sensibilidade à seed (115, 101 e 118 flags
   diferentes, 16,0% a 18,7% dos sinalizados) e derruba a taxa de
   sinalização de 1,63% para 0,32%, isto é, muda o comportamento do
   critério; `max_samples=4096` e `65536` também reduzem a taxa (1,02% e
   0,48%) e mantêm a sensibilidade à seed (13% a 25%);
e) aumentar `n_estimators` para 300 não a elimina (4,6% a 22,3% dos
   sinalizados em três seeds);
f) com o modelo congelado, os scores das linhas existentes ficam
   idênticos (diferença máxima 0,0) depois de acrescentar linhas, e os
   flags das linhas mantidas ficam idênticos depois de remover linhas.
Conclusão: a ordem é um defeito exato e corrigível; a variação por seed
e por tamanho do dado é intrínseca ao Isolation Forest retreinado a cada
carga, e nenhuma configuração testada a elimina. Só desaparece se o
modelo deixar de ser retreinado.

Decisão:
1. Ordem canônica. Como o modelo é ajustado apenas sobre `valor_liquido`,
   o vetor de treino é ordenado por valor antes do `fit` (sem depender
   de chave de linha nem de `id_despesa`). Pré-condição universal; remove
   a componente de ordem de forma exata.

2. Modelo congelado. O Isolation Forest de despesas deixa de ser
   retreinado a cada carga. É treinado por comando explícito sobre uma
   janela de referência (anos fechados), serializado (joblib) e
   registrado como artefato `anomaly-<MAJOR>.<MINOR>` sob o contrato do
   ADR-064 (manifesto com sha256, versões das bibliotecas, identidade
   dos dados, registro com status candidate | active | retired). O
   `control.risk_model_registry` passa a abrigar duas famílias,
   `risk-*` e `anomaly-*`, cada uma com no máximo um `active` (a
   cláusula "Há no máximo um `active`" do ADR-064, item 4, vale por
   família; um `active` de cada família coexiste). O passo
   de anomalias só faz inferência (`decision_function` e threshold
   `-0.1`), como o ADR-002 já prevê ("regra de decisão aplicada em
   inferência, sem necessidade de retreinar o modelo").

3. Hiperparâmetros inalterados e versionados. Mantêm-se `n_estimators`
   e `max_samples='auto'` (256) para preservar o comportamento do
   critério. `random_state`, `n_estimators`, `max_samples` e
   `contamination` passam a `config/analytics.yaml` (namespace
   `analytics.anomalias`, ADR-008) e ao manifesto; mudar qualquer um
   gera novo MAJOR. Na família `anomaly-*`, mudar hiperparâmetro de
   treino gera MAJOR — emenda explícita à regra do ADR-064, item 1
   ("MINOR muda quando só se recalibra (pesos, parâmetros)"), que
   continua valendo para a família `risk-*`; o modelo de anomalia não
   é recalibrável, é substituído por retreino. Não se adota
   `max_samples=None` (inválido) nem `1.0` (ver Contexto, item d).

4. A seed é parâmetro de TREINO, não de inferência. A variabilidade entre
   seeds é medida no treino e registrada no manifesto (número de flags
   diferentes entre duas seeds sobre a janela de referência), nunca
   assumida zero.

5. Política de retreino. Explícita: decisão humana registrada (nota ou
   ADR), por exemplo ao fechar um ano. Há um monitor informativo de
   deriva (taxa de sinalização do modelo congelado por ano e comparação
   da distribuição dos scores contra a janela de referência) em
   `control.risk_model_diagnostics`; o monitor nunca retreina sozinho.

6. Recalibração. A introdução do modelo congelado altera os flags e,
   portanto, o `a_p`: exige recalibração (ADR-064, item 7). Os
   `gold.risk_scores` anteriores não são comparáveis no componente A, e a
   comparação 0.2 × novo (ADR-029) usa o retrato pós-congelamento.

7. Critérios de aceite (travados antes de ver o resultado nos dados
   reais). Repetir o experimento de piso (ADR-064, item 6) com o modelo
   congelado e a ordem canônica:
   A1. ordem das linhas embaralhada: 0 flags diferentes e desvio dos
       pesos CRITIC ≤ 1e-9;
   A2. remoção ou acréscimo de cerca de 0,03% das despesas: 0 flags
       diferentes nas linhas existentes e p95 do desvio dos pesos ≤ 1e-3
       (hoje 6,7e-3); o que restar é efeito real da mudança de dado;
   A3. o piso medido permite `τ_w` ≤ 5e-3 (ADR-064, item 5), isto é, o
       critério de estabilidade volta a ser informativo.
   Informativos (não bloqueiam): taxa de sinalização do modelo congelado
   contra a do passo atual; Jaccard dos conjuntos sinalizados.
   Se A1, A2 ou A3 falharem, o item 2 é revisto; a ordem canônica
   (item 1) permanece de qualquer forma.

Alternativas consideradas:
- A. Só ordem canônica: corrige a ordem, mas deixa a sensibilidade à
  seed e ao tamanho do dado; insuficiente sozinha.
- B. `max_samples` maior ou `n_estimators` maior: não elimina a
  sensibilidade à seed (Contexto, itens d e e), muda a taxa de
  sinalização e custa tempo e memória; rejeitada.
- C. Esta decisão (modelo congelado e versionado).
- D. Trocar o Isolation Forest por regra determinística de valor
  (quantis ou MAD): remove a aleatoriedade, mas redefine o critério 2 do
  ADR-002; adiada, fora do escopo.

Consequências:
- O `a_p` deixa de oscilar com ordem, seed ou volume de carga; só muda
  quando o dado muda de fato ou quando o modelo é retreinado por decisão.
- Custo: um estágio de treino explícito, um artefato por versão do modelo
  de anomalia, monitor de deriva e a recalibração do item 6.
- Risco conhecido: o modelo congelado envelhece em relação ao dado novo;
  o monitor de deriva e a política de retreino tratam isso.
- A nota de 21/10 do ADR-002 recebe nota de status apontando para este
  ADR quando for aceito; o texto original não é reescrito.

---

ADR-066
Título: Probe de certificado e disponibilidade (blackbox_exporter)

Status:
Aceito — hotfix/nginx-cert-reload (25/11/2026); componente novo;
complementa ADR-051, ADR-053, ADR-056 e ADR-057

Contexto:
Em 18/11/2026 o certificado servido pelo nginx expirou e ficou seis
dias sem detecção. Hoje não existe medição indireta da validade do
certificado: nem o node-exporter nem o compose a expõem; existe apenas
o log do container `certbot`. O certificado em disco já estava
renovado (válido até 18/01/2027), mas o que importa é o que o nginx
serve.

Achado da revisão do Arquiteto (25/11/2026): a métrica
`probe_ssl_earliest_cert_expiry` só é exportada pelo blackbox_exporter
quando existe resposta TLS (prober/http.go, `resp.TLS != nil`,
verificado no código-fonte em 25/11/2026). Com verificação de
certificado ligada, um certificado expirado falha o handshake e a
métrica deixa de existir; uma regra baseada nela não dispararia
justamente no caso que motivou este ADR. Reconfirmar o comportamento
na versão pinada (critério A5).

Decisão:
1. Adicionar `blackbox_exporter` (imagem com versão pinada; manifest
   ARM64 validado na A1) com módulo HTTPS.
2. Alvo interno `https://nginx:443` (rede Docker), com
   `tls_config.server_name` e `Host` do domínio, vindos da
   configuração externa (`config/`/`.env`, ADR-008; sem hardcode).
   O path sondado é um endpoint leve de saúde definido na
   configuração (não `/`), para que lentidão da aplicação não gere
   alerta falso. Dois módulos/jobs sobre o mesmo alvo:
   - `https_verified` (verificação TLS ligada): fonte de
     `probe_success`; valida cadeia, nome e validade como um cliente
     real.
   - `https_expiry` (`insecure_skip_verify: true`): fonte exclusiva
     de `probe_ssl_earliest_cert_expiry`; não decide disponibilidade.
     O skip-verify é aceito porque o alvo é interno à rede Docker e
     o job existe apenas para ler a validade, que é exportada com
     qualquer resposta HTTP.
3. Alertas em `infra/observability/alerts.yml`, com limiares em
   `config/observability.yaml`:
   - `CertExpiringSoon` (job `https_expiry`): validade < 21 dias,
     `for: 1h`, `critical`. Para não repetir o aviso a cada 4h por
     até 21 dias, a rota `critical` ganha uma rota filha para
     `alertname = "CertExpiringSoon"` com `repeat_interval: 24h` em
     `infra/observability/alertmanager.yml`. A severidade continua
     `critical`; não há tier novo nem emenda ao ADR-057.
   - `CertExpired` (job `https_expiry`): validade < 0, `for: 5m`,
     `critical`.
   - `EndpointDown`: `probe_success == 0` nos dois jobs, `for: 5m`,
     `critical`. Cobre também a falha do próprio job de validade
     (sem resposta, sem série).
4. Com certificado expirado, o job `https_verified` falha o handshake
   (`probe_success = 0`, sem métrica de validade) e o job
   `https_expiry` exporta a validade com valor no passado. Assim
   `CertExpired` e `EndpointDown` disparam juntos; os dois medem o
   mesmo efeito por ângulos diferentes. Isso é aceito e documentado.
5. Escopo: `infra/observability/blackbox.yml` (dois módulos), dois
   jobs em `infra/observability/prometheus.yml`, `alerts.yml`,
   `alertmanager.yml` (apenas a rota filha acima),
   `config/observability.yaml` e o serviço no `docker-compose.yml`.
6. Validação: teste anti-recaída (padrão ADR-061) garantindo que as
   três regras existem e que os limiares vêm do YAML; `promtool test
   rules` com séries sintéticas; e critério de aceite empírico A5,
   na versão pinada: num nginx descartável com certificado
   autoassinado já expirado, `https_verified` retorna
   `probe_success = 0` e `https_expiry` exporta
   `probe_ssl_earliest_cert_expiry` com valor anterior a `time()`;
   com certificado válido, ambos exportam e `probe_success = 1`.
7. Não haverá alerta separado do `certbot renew`: o probe de 21 dias
   cobre tanto a falha de renovação quanto a de ativação, medindo o
   efeito real.

Consequências:
- O total de regras sobe de 14 para 17; atualizar `PROJECT_CONTEXT.md`
  §1.3 e o comentário de `infra/observability/alertmanager.yml` no
  commit do Aceito/implementação, não antes.
- Dois jobs sobre o mesmo alvo duplicam o scrape (custo desprezível).
  O skip-verify do `https_expiry` serve só à leitura de validade.
- Problema de cadeia ou de nome com certificado ainda válido é
  detectado pelo `https_verified` (`EndpointDown`), não pelo job de
  validade.
- O probe interno não valida a rota externa (Security List,
  firewalld, DNS). A visão externa fica como item de BACKLOG.
- `CertExpiringSoon` como `critical` usa o único canal humano
  (Telegram); o `repeat_interval` de 24h evita fadiga durante a
  janela de 21 dias.

Errata (27/11/2026):
- A contagem "14 → 17" acima estava defasada: o ADR-061 já elevara o
  total para 16 antes deste ADR; com as 3 regras novas, o total
  correto é 19. `PROJECT_CONTEXT.md` §1.3 foi atualizado para 19.

---

ADR-067
Título: Ativação de certificados no nginx — emenda ao ADR-007

Status:
Aceito — hotfix/nginx-cert-reload (25/11/2026)

Relação com ADRs anteriores:
- EMENDA o ADR-007 no que falta definir sobre a ativação do
  certificado renovado. O texto original não é reescrito; ao ser
  aceito, o ADR-007 recebe nota de status apontando para este ADR
  (mesmo padrão da nota do ADR-002).
- A detecção da falha é coberta pelo ADR-066; sem ele, a morte do loop
  seria silenciosa.

Contexto:
O container `certbot` renova o certificado e o grava no volume
compartilhado, mas o nginx só lê `ssl_certificate` no start ou no
reload. Entre ~20/10 e 18/11/2026 o nginx serviu o certificado antigo
até ele expirar, com o `certbot` reportando sucesso o tempo todo. O
ADR-007 cobre a topologia dos containers, mas não define quem ativa o
certificado renovado.

Decisão:
1. O container nginx executa um reload condicional a cada
   `NGINX_CERT_RELOAD_INTERVAL_SECONDS` (padrão 21600). O valor deve
   ser inteiro maior que 0; um valor inválido faz o container falhar
   no start (a falha aparece no deploy, não 6h depois).
2. Condição: mudou o sha256 de `fullchain.pem` + `privkey.pem`. O
   último hash carregado fica em estado efêmero (`/run`) e é calculado
   no boot, antes de o nginx subir.
3. Se mudou: `nginx -t` e, só então, `nginx -s reload`. Se `-t`
   falhar, não há reload; o erro é logado de forma estruturada e o
   nginx segue servindo o que já tinha.
4. O loop é iniciado antes do `exec`, mantendo o nginx como PID 1.
5. Ficam rejeitadas: (A) `docker.sock` no certbot, por equivaler a
   root no host; (C) unit systemd `.path`, por acoplar ao layout do
   volume no host e depender de inotify sobre symlinks que o certbot
   troca por rename.

Consequências:
- A ativação passa a ter atraso de até o intervalo configurado, o que
  é irrelevante para um certificado de 90 dias.
- Não há privilégio nem superfície nova.
- Se o loop morrer, a falha é silenciosa; é exatamente isso que o
  ADR-066 cobre.

---

ADR-068
Título: Single-flight do pipeline e encerramento de runs órfãos

Status:
Aceito — fix/pipeline-single-flight (11/12/2026)

Relação com ADRs anteriores:
- Reforça o ADR-026 (fronteira de escrita no DuckDB) e o ADR-034
  (agendamento externo por systemd/timer).
- Depende da idempotência da Silver (ADR-023) para que o próximo run
  reconstrua a carga parcial deixada por um run interrompido.

Contexto:
Em 11/12/2026 o exporter (read_only) e a task `executar_silver` do run
`daily_20261211T060140Z` falharam com "Conflicting lock ... PID 521".
O dono do lock era a task `executar_silver` do run anterior
`daily_20261211T002637Z`, iniciada às 06:15:51 no mesmo scheduler. Na
noite anterior o serviço foi interrompido por SIGTERM durante o Bronze
e o run ficou `running` no metadata. Ao subir o scheduler do timer
seguinte, o Airflow retomou o run antigo (Bronze attempt 2) em paralelo
ao run novo. Dois processos Silver disputaram o único writer do
DuckDB. O teardown do wrapper, ao ver o run novo `failed`, matou a
Silver do run antigo no meio da votação, deixando o banco parcial.

Decisão:
1. O DAG declara `max_active_runs=1`: nunca há dois runs ativos.
2. O wrapper `run_pipeline_daily.sh` adquire `flock` no host; uma
   segunda invocação sai sem tocar nos containers.
3. Antes de subir o scheduler, o wrapper remove scheduler remanescente
   e executa `scripts/reap_stale_runs.py`, que marca como `failed`
   todo DagRun `running`/`queued` da DAG e suas tasks não-terminais.
   Como o perfil é efêmero, run ativo nesse ponto é necessariamente
   órfão.
4. No cleanup (sucesso, falha, timeout ou SIGTERM), o wrapper executa
   o mesmo reaper enquanto o scheduler ainda está de pé, antes de
   parar os containers. Nenhum run fica `running` no metadata.
5. O reaper roda em container efêmero com o banco acessível, sem
   iniciar o scheduler (`docker compose run --no-deps`).

Consequências:
- Escritores DuckDB nunca concorrem; leitores (API/exporter) seguem
  `read_only` e podem falhar pontualmente durante uma escrita, como já
  previsto no ADR-026.
- Um run interrompido não é retomado no dia seguinte; o próximo run
  reconstrói a Silver de forma idempotente (ADR-023).
- A correção não altera o agendamento externo (ADR-034) nem depende
  do webserver.
- Efeito colateral aceito: se um operador disparar um run manual
  enquanto o wrapper estiver subindo, o run manual pode ser marcado
  `failed` pelo reaper. O `flock` e o uso de um único orquestrador
  tornam esse cenário excepcional.

Validação:
- Teste manual: criar run `queued`/`running` no metadata e executar
  `reap_stale_runs.py`; o run e as tasks ficam `failed`.
- Execução do pipeline sem "Conflicting lock" no exporter e na Silver.
