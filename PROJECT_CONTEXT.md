# PROJECT_CONTEXT.md
# Plataforma de Inteligência Parlamentar Brasileira
 
> **Fonte da verdade do projeto. Nunca contradizer decisões registradas aqui sem criar um novo ADR.**
> Última atualização: **Sprint 18 fechada** — Onda 18.3 (homepage v3 com dados 100% vivos, ADR-046; correções mobile pós-mock). Sprints 14–18 completas: S14 separação de schemas Silver/Gold (ADR-042); S15 backfill Câmara via SOAP + fotos Senado (ADR-043); S16 cobertura histórica Câmara/Senado (ADR-044); S17 menu mobile (ADR-045); S18 homepage v3 (ADR-046). Infra: checkout 7.0.1, pin streamlit 1.62.0 (addendum ADR-006), volume contador, burst nginx /app/static. ADRs 001-046. Correção documental (19/12/2026, Sprint 29): hardening da VPS descrito conforme a configuração real.
 
---
 
## 1. Visão do Produto
 
### Proposta de Valor
Plataforma open source de análise investigativa dos gastos parlamentares brasileiros, combinando engenharia de dados, estatística avançada, machine learning e análise de redes para revelar padrões de comportamento, concentração de fornecedores, anomalias estatísticas e redes de relacionamento entre parlamentares, partidos e empresas.
 
### O que este projeto NÃO é
- Não é um dashboard simples de BI
- Não é uma ferramenta de acusação ou julgamento
- Não substitui investigação jornalística — é insumo para ela
- Não utiliza dados privados ou obtidos de forma não oficial
 
---
### 1.1 Casos de Uso

| # | Ator | Caso de Uso | Resultado Esperado |
|---|---|---|---|
| CU-01 | Jornalista Investigativo | Buscar fornecedor por CNPJ e visualizar rede de parlamentares atendidos | Grafo de relacionamento + lista de parlamentares, valores e período |
| CU-02 | Jornalista Investigativo | Exportar histórico de despesas de um parlamentar em CSV/Excel | Arquivo com trilha de auditoria (run_id, fonte, timestamp) |
| CU-03 | Pesquisador Acadêmico | Consultar série histórica de gastos por partido/estado | Dados agregados por período, com metodologia de cálculo referenciada |
| CU-04 | Analista de Controle | Listar despesas classificadas como anomalia, ordenadas por score de risco | Lista priorizada com os 6 critérios de anomalia (§10) explicitados por item |
| CU-05 | Analista de Controle | Consultar `risk_index` composto de um parlamentar específico | Score final + decomposição nos 6 sub-scores (ADR-062) |
| CU-06 | Cidadão Engajado | Ver resumo simples de gastos de um parlamentar (linguagem acessível) | Card com total gasto, comparação com média da categoria, sem jargão técnico |
| CU-07 | Engenheiro de Dados (portfólio) | Consultar `/agent/context` para obter contexto semântico agregado | JSON estruturado, agent-ready, consumível por LLM |
| CU-08 | Pesquisador Acadêmico | Identificar comunidades de parlamentares com padrão de gasto semelhante | Clusters via NetworkX/KMeans, com parlamentares e métrica de similaridade |

---

### 1.2 Requisitos Funcionais

**RF-01** — O sistema deve ingerir dados das APIs Câmara, Senado e Portal da Transparência de forma incremental (watermark por `dataInicio`).
**RF-02** — O sistema deve permitir consulta de despesas por parlamentar, fornecedor, partido, estado e período.
**RF-03** — O sistema deve calcular e expor os 6 scores de risco e o `risk_index` composto (§9, ADR-062) para cada parlamentar.
**RF-04** — O sistema deve detectar anomalias de despesa segundo os 6 critérios formais (§10, ADR-002), exigindo ≥2 critérios simultâneos.
**RF-05** — O sistema deve expor endpoints REST documentados (OpenAPI/Swagger) para consumo por dashboard e agentes de IA (§11).
**RF-06** — O sistema deve pseudonimizar CPFs de fornecedores PF via HMAC-SHA256 na camada Silver (fronteira de pseudonimização; a Bronze mantém o dado bruto equivalente-público sob acesso restrito — §17, ADR-004/ADR-033).
**RF-07** — O sistema deve gerar automaticamente Data Dictionary, diagramas Mermaid e relatório HTML ao final do pipeline.
**RF-08** — O sistema deve permitir exportação de dados em CSV, Excel e PDF a partir do dashboard.
**RF-09** — O sistema deve calcular índice de concentração de fornecedores (HHI) por parlamentar/partido/estado.
**RF-10** — O sistema deve identificar comunidades e métricas de centralidade na rede parlamentar-fornecedor via NetworkX.
**RF-11** — O sistema deve manter histórico rastreável de mudanças de partido/status de parlamentares (SCD Type 2 em `dim_parlamentar`).
**RF-12** — Toda execução do pipeline deve ser reprodutível via `run_id`, `pipeline_version`, `execution_timestamp` e `source_version`.

---

### 1.3 Requisitos Não Funcionais

| Categoria | Requisito |
|---|---|
| **Performance** | API deve responder em < 500ms (p95) para endpoints de consulta simples; < 2s para endpoints com agregação/rede |
| **Disponibilidade** | Pipeline diário via GitHub Actions com taxa de sucesso ≥ 95%; dashboard com disponibilidade best-effort (Docker Compose único na VPS Oracle, atrás do Nginx em `/app/`, sem SLA formal) |
| **Escalabilidade** | Arquitetura deve suportar crescimento incremental de dados (10+ anos de histórico) sem reescrita de camadas Bronze/Silver |
| **Segurança/LGPD** | Nenhum CPF em texto claro nas camadas consumíveis (Silver/Gold/API) — pseudonimização HMAC-SHA256 na Silver (ADR-004/033); a Bronze mantém o dado bruto equivalente-público sob acesso restrito; apenas dados públicos oficiais |
| **Observabilidade** | Logging estruturado (`structlog`) em todos os módulos; relatório de qualidade de dados gerado a cada execução; métricas Prometheus Fase 0+1 (Sprint 22, ADR-051): exporter dedicado (`pipeline_last_run_*`, `dq_*`, `gold_*`) + `GET /metrics` na API (`http_*`, `gold_*`), scrape 15s; Grafana Fase 2 (Sprint 23, ADR-053): dashboard SLOs provisionado como código + 8 regras de alerta versionadas (`infra/observability/alerts.yml`), UI em `127.0.0.1:3000` sem Nginx; framework 5 níveis (Sprint 26, ADR-056): status granular (`status_detalhado`) + duração por task (`pipeline_task_*`), MTTR/MTBF (30 runs), Cobertura (1/dia, 7d), Health Index 40/30/20/10 com classes, heatmap/timeline + painéis novos, Alertmanager (`127.0.0.1:9093`, destino default `blackhole`, Telegram ativo p/ `critical` via `bot_token_file` — `chat_id`/token reais pendentes do operador, ADR-057; Slack como template, soma não substitui), score DQ agregado PASS/WARN/FAIL; probe de certificado/endpoint (hotfix 25/11/2026, ADR-066): `blackbox_exporter` com dois jobs e 3 regras — 19 regras no total |
| **Manutenibilidade** | Cobertura de testes ≥ 80% (Pytest); zero hardcode — configuração externa via `config/*.yaml`/`.env` |
| **Reprodutibilidade** | Qualquer execução anterior deve ser reproduzível a partir de `run_id` e `pipeline_version` |
| **Custo** | Infraestrutura de deploy deve operar em camada gratuita (Oracle Cloud Free Tier) |
| **Portabilidade** | Toda a stack deve rodar via Docker Compose, sem dependência de serviço cloud proprietário |

---

### 1.4 Critérios de Sucesso

**Critérios de encerramento da Sprint 0A:**
- [x] Visão, personas, casos de uso, RF e RNF documentados e aprovados
- [x] Escopo de v1 (MVP) explicitamente delimitado, com itens fora do escopo listados
- [x] Roadmap de 12 sprints validado (§13)
- [x] Nenhuma pendência crítica em aberto entre `PROJECT_CONTEXT.md`, `ADR.md`, `docs/governance/sprint_rules.md` e `docs/data/data_dictionary.md`

**Critérios de sucesso do produto (validados ao longo das sprints seguintes):**
- [ ] Um jornalista consegue, sem apoio técnico, encontrar um fornecedor suspeito e exportar evidências em < 5 minutos
- [ ] O `risk_index` prioriza corretamente pelo menos os casos de anomalia conhecidos publicamente (validação qualitativa)

> Nota: distintos dos "Critérios de Conclusão do Projeto" (§16), que são globais e avaliados apenas ao final do projeto.

---

### 1.5 Escopo da v1 (MVP)

**Dentro do escopo:**
- Fontes: Câmara, Senado, Portal da Transparência (CGU), Receita Federal (CNPJ), IBGE
- Pipeline completo Bronze → Silver → Gold
- API REST + endpoints agent-ready
- Dashboard Streamlit (páginas 01–10, ver §6)
- Detecção de anomalias, risk_index, análise de rede

**Fora do escopo (backlog futuro, pós-v1):**
- Cruzamento com dados eleitorais do TSE — fonte listada em §3, sem RF associado nesta versão
- CNAE como enriquecimento — fonte listada em §3, uso ainda não formalizado em RF
- Autenticação/autorização de usuários (acesso público, sem login)
- Alertas automáticos/notificações proativas de anomalias
- Versionamento multi-tenant ou multi-instância do dashboard

## 2. Personas
 
| Persona | Perfil | Necessidade Principal |
|---|---|---|
| **Jornalista Investigativo** | Repórter de dados, veículos como Agência Pública, The Intercept | Dados brutos exportáveis, trilha de auditoria, drill-down por fornecedor/parlamentar |
| **Pesquisador Acadêmico** | Cientista político, economista, sociólogo | Séries históricas, correlações, exportação para R/Python, metodologia documentada |
| **Cidadão Engajado** | Eleitor com interesse em transparência | Número simples, frase explicativa, comparação com médias, linguagem acessível |
| **Analista de Controle** | TCU, CGU, Ministério Público | Score de risco, anomalias priorizadas, rastreabilidade de decisões analíticas |
| **Engenheiro de Dados (portfólio)** | Profissional avaliando arquitetura | Código limpo, documentação técnica, reprodutibilidade, testes |
 
---
 
## 3. Fontes de Dados
 
| Fonte | Tipo | Confiabilidade | Notas |
|---|---|---|---|
| API Câmara dos Deputados (`dadosabertos.camara.leg.br`) | API REST | Alta | Dados desde 2015; rate limit ~100 req/min não documentado |
| API Senado Federal | API REST | Alta | Schema menos consistente que a Câmara |
| Portal da Transparência (CGU) | API + CSV | Alta | Dados históricos via CSV antes de 2015 |
| TSE — Dados Abertos | CSV | Alta | Útil para cruzamento eleitoral |
| Receita Federal — CNPJ Público | CSV bulk | Alta | Atualizado mensalmente; ~10GB comprimido |
| IBGE — Municípios e Estados | API + CSV | Alta | Para enriquecimento geográfico |
| CNAE Público | CSV | Alta | Para classificação de fornecedores |
 
### Estratégia de Ingestão
- **API disponível:** consumo incremental via watermark por `dataInicio`
- **Sem API:** download automático de arquivos públicos
- **Dados históricos (pré-2015):** pipeline separado de limpeza de CSV
- **Nunca:** dados privados, scraping sem autorização, dados pessoais não públicos
 
---
 
## 4. Stack Tecnológica
 
| Componente | Tecnologia | Versão | Justificativa |
|---|---|---|---|---|
| Orquestração | Apache Airflow | 2.9.3 | DAGs versionadas, retry nativo, observabilidade |
| Storage Raw | Parquet + MinIO | RELEASE.2025-09-07 | Open source, compatível com Delta Lake |
| Banco Analítico | DuckDB | 1.0+ | Serverless, OLAP embarcado, integração nativa com Parquet |
| Transformações | dbt Core | 1.7+ | Versionamento SQL, lineage, testes nativos (RF-07) |
| Qualidade | Pandera | 0.18+ | Data contracts, validação de schema em runtime |
| API | FastAPI | 0.110+ | Alta performance, OpenAPI automático, agent-ready |
| Dashboard | Streamlit | 1.62.0 (pin exato, ver addendum ADR-006) | Camada de apresentação exclusivamente |
| **Visualização** | **Altair + Plotly** | 5.22+ (Plotly) | Altair: gráficos estatísticos padrão. Plotly: grafo de rede e radar (ADR-038) |
| ML | scikit-learn | 1.4+ | Isolation Forest, DBSCAN, KMeans, PCA |
| Grafos | NetworkX | 3.2+ | Análise de redes; exportação para Gephi |
| Testes | Pytest | 8.0+ | Cobertura mínima 80% |
| CI/CD | GitHub Actions | — | Deploy automatizado diário |
| Containerização | Docker + Docker Compose | latest | Ambiente reproduzível |
| Linguagem | Python | 3.11 | Type hints, performance, ecossistema |
| **CLI HTTP** | **httpx** | 0.27+ | Chamadas às APIs externas (Câmara, Senado, CGU) |
| **Logging** | **structlog** | 24.1+ | Logging estruturado em todos os módulos |
| **Retry** | **tenacity** | 8.2+ | Exponential backoff em operações de rede |
| **Config** | **PyYAML + pydantic-settings** | 6.0+ / 2.0+ | Config externa via YAML + .env, zero hardcode |
| **Validação** | **Pydantic** | 2.0+ | Schemas de dados e settings |
| **Manipulação** | **Pandas + NumPy** | 2.0+ / 1.24+ | Transformações e análise exploratória |
| **Client MinIO** | **minio** | 7.2+ | SDK Python para object storage |
| **Adapter dbt** | **dbt-duckdb** | 1.7+ | Conector dbt ↔ DuckDB |
| **Server ASGI** | **uvicorn** | 0.29+ | Servidor ASGI para FastAPI |
| **Env loader** | **python-dotenv** | 1.0+ | Carregamento de `.env` |
| **Cobertura** | **pytest-cov** | 4.0+ | Relatório de cobertura de testes |
| **Banco auxiliar** | **PostgreSQL** | 16-alpine | Metadados do Airflow |
 
### Infraestrutura de Deploy (gratuita)
- **Compute:** Oracle Cloud Always Free Tier — instância `VM.Standard.A1.Flex`
  (Ampere A1, ARM), **2 OCPUs / 12GB RAM**, região `sa-saopaulo-1`
- **Nota de reconciliação (Sprint 0B):** a Oracle reduziu a alocação
  Always Free do shape Ampere A1 de 4 OCPUs/24GB para 2 OCPUs/12GB
  em meados de 2026, sem anúncio formal — mudança externa à
  plataforma, não a uma decisão do projeto. A infraestrutura foi
  provisionada já dentro do novo limite vigente, mantendo o
  requisito de custo R$0/mês (RNF de custo, §1.3)
- **Compartment dedicado:** `observatorio-parlamentar`
- **Rede:** VCN + subnet pública dedicadas, Security List restrita
  (porta 22 liberada apenas para IP de administração; 80/443
  liberadas para acesso público futuro da API/dashboard)
- **Hardening aplicado:** autenticação SSH somente por chave
  (login root e autenticação por senha desabilitados); restrição
  da porta 22 ao IP de administração aplicada **na Security List
  da OCI** (única camada de restrição por IP); firewall local
  `firewalld` ativo, com `ssh`, `http` e `https` liberados sem
  restrição de origem; sistema operacional Oracle Linux (usuário
  `opc`)
- **Nota de reconciliação (Sprint 29 — 19/12/2026):** a documentação
  anterior citava `ufw` replicando a restrição da porta 22 como
  "defesa em profundidade", por engano. A configuração real foi
  verificada diretamente na VM: Oracle Linux, usuário `opc`,
  `firewalld` ativo (zona `public`, serviços `dhcpv6-client`,
  `http`, `https` e `ssh`, sem rich rules e sem restrição de
  origem) e restrição da porta 22 somente na Security List da OCI.
- **Dashboard público:** servido pelo mesmo Docker Compose da VPS Oracle,
  atrás do Nginx em `/app/` (ADR-036) — **não** via Streamlit Community
  Cloud. O ADR-007 original havia desenhado um deploy split (API/pipeline
  na VPS + dashboard no Streamlit Community Cloud); esse tier nunca chegou
  a ser usado — a implementação real sempre rodou tudo no mesmo Compose.
  Nota de reconciliação abaixo, em ADR-007.
- **Repositório:** GitHub (público)
- **Secrets:** GitHub Secrets + `.env` local
- **Custo estimado:** R$ 0/mês

## 5. Arquitetura — Visão Geral
 
> Diagramas e documentos de arquitetura em `docs/architecture/`: `arch_medalhao.md`, `arch_deploy.md`, `arch_pipeline.md`, `ai_architecture.md` (agentes) e `ddd.md` (organização por domínio).

```
Fontes Externas (APIs + CSVs)
        │
        ▼
┌─────────────────────────────────────────────────┐
│  INGESTION (Airflow DAGs)                       │
│  Retry automático, rate limiting, watermark     │
└─────────────────┬───────────────────────────────┘
                  │
                  ▼
┌─────────────────────────────────────────────────┐
│  BRONZE (Parquet + MinIO)                       │
│  Raw exato, metadados, hash, particionado       │
└─────────────────┬───────────────────────────────┘
                  │
                  ▼
┌─────────────────────────────────────────────────┐
│  SILVER (DuckDB)                                │
│  Limpeza, normalização, deduplicação, Pandera   │
└─────────────────┬───────────────────────────────┘
                  │
                  ▼
┌─────────────────────────────────────────────────┐
│  GOLD (DuckDB)                                  │
│  Star Schema, tabelas analíticas, scores        │
└─────────────────┬───────────────────────────────┘
                  │
                  ▼
┌─────────────────────────────────────────────────┐
│  SEMANTIC LAYER                                 │
│  Métricas padronizadas e reutilizáveis          │
└──────────┬──────────────────────────────────────┘
           │
           ▼
┌──────────────────────┐
│  FastAPI             │  ← Camada de serviço
│  REST + Agent-Ready  │
└──────────┬───────────┘
           │
           ▼
┌──────────────────────┐
│  Streamlit            │  ← Apresentação apenas
│  Dashboard (/app/)    │
└──────────────────────┘
```

> **Nota (ADR-036):** a raiz do domínio (`/`) serve uma landing page
> institucional (`site/index.html`), sem acesso a dado
> algum — puramente Nginx servindo arquivo, sem upstream. O Streamlit
> vive no subcaminho `/app/`. Isso amenda o mapeamento de rota
> originalmente descrito no ADR-007 (que previa `/` → Streamlit);
> a decisão de fundo — Streamlit como única camada de apresentação de
> *dados* — permanece inalterada.
>
> **Nota (ADR-046, Sprint 18):** a landing v3 busca dados vivos da API
> via `fetch` (métricas e rankings, somente `GET` público, com fallback
> "—"). Continua arquivo estático servido pelo Nginx — o "sem upstream"
> acima refere-se a não haver proxy reverso para `/`, não a ausência
> de chamadas client-side à API.
>
> **Nota (ADR-042/ADR-060):** fisicamente, Silver e Gold vivem no MESMO
> arquivo DuckDB (`data/silver/observatorio.duckdb`), em schemas
> separados (`silver.*`, `gold.*`), não em arquivos distintos. O
> schema `ml_staging` (ADR-026) e o schema `control` (apenas
> `data_quality_report`, tabela de controle viva — ADR-015/ADR-060) também
> residem nesse mesmo arquivo. O default `main` do DuckDB permanece vazio
> **de tabelas de usuário** por construção — o schema `main` em si não pode
> ser removido (é embutido no motor, como o `public` no Postgres) e abriga
> apenas views de sistema (`duckdb_tables`, `duckdb_columns` etc.);
> qualquer tabela de usuário em `main` é resíduo e falha o build
> (guardrail `gold/tests/main_sem_residuos.sql`). O diagrama acima representa a
> separação lógica de camadas, não a separação física de arquivos.
 
---
 
## 6. Estrutura de Diretórios

```
observatorio-parlamentar/
├── .github/
│   └── workflows/
│       └── ci.yml                    # CI: Gitleaks + Ruff + pytest (Sprint 9, Gate 1)
├── api/                              # FastAPI (Sprint 6 — Ondas 1–4 completas)
│   ├── routers/
│   │   ├── __init__.py
│   │   ├── parlamentares.py
│   │   ├── fornecedores.py
│   │   ├── anomalias.py
│   │   ├── rede.py
│   │   ├── qualidade.py
│   │   ├── pipeline.py
│   │   └── agent.py                  # agent-ready (ADR-032, Onda 4)
│   ├── schemas/
│   │   ├── __init__.py
│   │   ├── parlamentares.py
│   │   ├── fornecedores.py
│   │   ├── anomalias.py
│   │   ├── rede.py
│   │   ├── qualidade.py
│   │   ├── pipeline.py
│   │   └── agent.py
│   ├── __init__.py
│   ├── Dockerfile
│   ├── repo.py                       # camada read-only sobre o Gold — search_path='gold' (ADR-026, ADR-042)
│   └── main.py
├── pipeline/                         # ETL (Sprint 3: Bronze + motor Silver; caminho de carga Silver — ADR-023, Sprint 4; Gold)
│   ├── camara/
│   │   ├── __init__.py
│   │   ├── extract.py                # Sprint 2
│   │   ├── schemas.py                # Sprint 1
│   │   └── transform.py              # ADR-023 (Sprint 4) — silver_despesa
│   ├── senado/
│   │   ├── __init__.py
│   │   ├── extract.py                # Sprint 2
│   │   ├── schemas.py                # Sprint 1
│   │   └── transform.py              # ADR-023 (Sprint 4) — silver_despesa
│   ├── transparencia/
│   │   ├── __init__.py
│   │   ├── extract.py                # Sprint 2
│   │   ├── schemas.py                # Sprint 1
│   │   └── transform.py              # ADR-023 (Sprint 4) — silver_cartao/silver_emenda
│   ├── gold/                         # dbt (ADR-018) — Sprint 4
│   │   ├── models/
│   │   │   ├── sources.yml           # DuckDB Silver silver.* + control main.* (ADR-042)
│   │   │   ├── dimensions/           # dim_fornecedor(+quarantine), dim_categoria_despesa(+quarantine), dim_data
│   │   │   ├── control/              # pipeline_runs (incremental)
│   │   │   ├── fatos/
│   │   │   └── analytics/
│   │   ├── profiles.yml
│   │   └── dbt_project.yml
│   ├── dags/
│   │   └── pipeline_dag.py
│   ├── __init__.py
│   ├── Dockerfile
│   ├── contracts.py                  # Sprint 1
│   ├── bronze.py                     # Sprint 2
│   ├── watermark.py                  # Sprint 2
│   ├── storage.py                    # Sprint 2
│   ├── runs.py                       # Sprint 2
│   ├── utils.py
│   ├── config.py
│   ├── normalize.py                  # Sprint 3
│   ├── silver.py                     # Sprint 3
│   ├── pseudonymize.py               # ADR-033 — HMAC-SHA256 de CPF aplicado na Silver
│   ├── gold.py                       # Sprint 4
│   ├── quality.py                    # Sprint 3
│   ├── parlamento.py                 # Sprint 3
│   └── logging_config.py
├── analytics/                        # Módulos analíticos (Sprint 5)
│   ├── features.py                   # Contrato da Feature Store (ADR-028)
│   ├── parliamentarians/
│   │   ├── __init__.py
│   │   ├── analytics.py              # Onda 1 — estatística descritiva e correlações
│   │   └── risk.py                   # Onda 4 — scores de risco e risk_index
│   ├── anomalies/
│   │   ├── __init__.py
│   │   └── anomalies.py              # Onda 2 — detecção de anomalias (§10/ADR-002)
│   ├── network/
│   │   ├── __init__.py
│   │   └── network.py                # Onda 3 — grafo bipartido parlamentar↔fornecedor
│   └── suppliers/
│       └── __init__.py               # scaffold
├── dashboard/                        # Streamlit — apresentação (Sprint 7; tema/gráficos Sprint 11)
│   ├── pages/
│   │   ├── 02_parlamentar.py        # ┐
│   │   ├── 03_partido.py            # │
│   │   ├── 04_estado.py             # │ Sprint 7
│   │   ├── 05_fornecedor.py         # │
│   │   ├── 06_rede.py               # │
│   │   ├── 07_anomalias.py          # │
│   │   ├── 08_ml.py                 # │
│   │   ├── 09_qualidade.py          # │
│   │   ├── 10_metadados.py          # ┘
│   │   └── 11_analises.py           # Sprint 10
│   ├── __init__.py
│   ├── Dockerfile
│   ├── app.py                        # Página 01 — Visão Geral (Sprint 7)
│   ├── client.py                     # Cliente HTTP da API (Sprint 7)
│   ├── ui.py                         # Componentes reutilizáveis (Sprint 7)
│   ├── theme.py                      # Sprint 11
│   └── charts.py                     # Sprint 11
├── config/                           # Configuração externa (zero hardcode)
│   ├── sources.yaml
│   ├── pipeline.yaml
│   ├── analytics.yaml
│   └── dashboard.yaml
├── data/                             # Dados persistidos (Docker volumes)
│   ├── bronze/                       # Parquet raw — backend real é MinIO
│   │                                 #   (bucket `bronze`); pasta local vazia
│   │                                 #   por design (ADR-007)
│   │   └── .gitkeep
│   ├── silver/                       # Arquivo único: schemas `silver`, `gold`,
│   │                                 #   `ml_staging`, `control` (ADR-042/060)
│   │   └── .gitkeep
│   └── gold/                         # Vestigial — Gold NÃO vive aqui.
│                                     #   Vive no schema `gold` dentro de
│                                     #   data/silver/observatorio.duckdb
│                                     #   (ADR-042)
│       └── .gitkeep
├── feature_store/                    # Features para ML
│   └── registry.yaml
├── tests/                            # Testes (scaffold, Sprint 8)
│   ├── unit/
│   │   └── __init__.py
│   ├── integration/
│   │   └── __init__.py
│   ├── pipeline/
│   │   └── __init__.py
│   ├── api/
│   │   └── __init__.py
│   └── __init__.py
├── docs/
│   ├── architecture/
│   │   ├── ai_architecture.md
│   │   ├── arch_deploy.md
│   │   ├── arch_medalhao.md
│   │   ├── arch_pipeline.md
│   │   └── ddd.md
│   ├── data/
│   │   ├── data_dictionary.md
│   │   ├── ml_feature.md
│   │   ├── risk_level.md
│   │   └── semantic_layer.md
│   ├── engineering/
│   │   ├── documentation.md
│   │   ├── external_config.md
│   │   ├── tests.md
│   │   └── versionamento.md
│   ├── governance/
│   │   ├── sprint_rules.md
│   │   └── system_prompt.md
│   ├── guia_deploy_operacao.md       # Docker Compose, deploy VPS, ADR-034 (Sprint 9)
│   └── guia_provisionamento_oci.md
├── infra/                            # Provisionamento de infraestrutura
│   ├── cloud-config.yaml             # Cloud-init Oracle Linux (Docker + firewalld + SSH)
│   ├── observatorio-pipeline.service # systemd oneshot — execução diária (ADR-034)
│   └── observatorio-pipeline.timer   # systemd timer — 03:00 America/Sao_Paulo
├── nginx/                            # Reverse proxy
│   ├── default.conf                  # HTTP:80 (ACME) + HTTPS:443 (TLS, Gate 5)
│   └── Dockerfile
├── scripts/                          # Scripts auxiliares
│   ├── run_pipeline_daily.sh         # Execução diária via docker compose (ADR-034)
│   ├── deploy.ps1
│   └── deploy.sh
├── notes/                            # Anotações pessoais (não versionar)
│   ├── anotações_projeto.md
│   └── teste.ipynb
├── logs/                             # Logs de execução (ignorados pelo git)
├── .agents/
├── .dockerignore
├── .env.example                      # Template de variáveis de ambiente
├── .gitignore
├── ADR.md                            # Architecture Decision Records
├── BACKLOG.md                        # Backlog vivo
├── LICENSE
├── PROJECT_CONTEXT.md                # Este arquivo
├── README.md
├── docker-compose.yml
├── opencode.json
└── pyproject.toml                    # Dependências e configuração do projeto
```
 
---
 
## 7. Modelo Dimensional — Gold Layer

> **Nota de localização física (ADR-042):** todas as tabelas Gold
> desta seção vivem no schema `gold` do arquivo único
> `data/silver/observatorio.duckdb` — ver §5.

> **Modelo de constelação de fatos (fact constellation / galaxy
> schema)** — ADR-012. Três domínios de negócio distintos
> (`fact_despesa`, `fact_emenda`, `fact_cartao_cpgf`) compartilham
> dimensões corporativas, cada um preservando grão analítico
> próprio. Ver `docs/architecture/arch_er.md` para o diagrama
> completo.

### Dimensões

| Tabela | Descrição | Chave Natural |
|---|---|---|
| `dim_parlamentar` | Deputados e senadores (SCD Type 2) | `id_parlamentar` |
| `dim_fornecedor` | Empresas e pessoas físicas fornecedoras | `cnpj_cpf_valor` + `tipo_documento` (ADR-011) |
| `dim_orgao` | Órgãos institucionais — Câmara, Senado, Ministérios (ADR-010) | `sigla` |
| `dim_unidade_gestora` | Unidades gestoras/orçamentárias — SIAFI, CGU, Tesouro (ADR-010) | (`fonte_origem`, `codigo`) |
| `dim_partido` | Partidos políticos com ideologia | `sigla` |
| `dim_estado` | UFs com dados geográficos IBGE | `uf` |
| `dim_municipio` | Municípios com código IBGE | `cod_ibge` |
| `dim_categoria_despesa` | Tipos de despesa CEAP | `cod_tipo` |
| `dim_data` | Calendário completo com flags | `data_sk` (YYYYMMDD) |

### Dimensão Institucional — `dim_orgao` e `dim_unidade_gestora` (ADR-010)

`dim_orgao` representa exclusivamente entidades institucionais
(Câmara, Senado, Ministérios etc.). `dim_unidade_gestora` representa
exclusivamente entidades administrativas/orçamentárias, ligada a
`dim_orgao` por FK. Nenhuma dimensão acumula os dois conceitos.

`dim_unidade_gestora` é genérica desde a concepção — o campo
`fonte_origem` (`SIAFI` | `CGU` | `Tesouro Nacional` | `outro`)
evita acoplamento a um único sistema de origem. Chave natural
composta (`fonte_origem`, `codigo`), nunca `codigo` isolado.

**Estado na v1:** `dim_orgao` populada normalmente (mínimo: Câmara
dos Deputados e Senado Federal, com UG/Gestão SIAFI quando
disponível — Senado: UG `020001`, Gestão `00001`). `dim_unidade_gestora`
existe apenas como schema — tabela vazia até existir requisito
funcional que justifique análise nesse nível de granularidade.

### Dimensão `dim_fornecedor` — schema revisado (ADR-011)

| Campo | Descrição |
|---|---|
| `cnpj_cpf_valor` | CNPJ em claro (14 dígitos) OU hash HMAC-SHA256 do CPF (11 dígitos) OU `NULL` se origem vazia |
| `tipo_documento` | `CNPJ` \| `CPF` \| `INVALIDO` \| `NULL` |

String vazia/nula nunca é hasheada — permanece `NULL`, evitando
identidade de fornecedor fantasma. Substitui a antiga chave natural
`cnpj_cpf_hash` (nome descontinuado — sugeria hash universal, o que
deixou de ser verdade após ADR-011).

### Colunas de Auditoria SCD Type 2 (`dim_parlamentar`)

Toda dimensão SCD2 deve conter explicitamente:

| Coluna | Tipo | Descrição |
|---|---|---|
| `effective_date` | DATE | Data de início de vigência do registro |
| `end_date` | DATE (nullable) | Data de fim de vigência; NULL se registro vigente |
| `is_current` | BOOLEAN | Flag do registro vigente atual |
| `surrogate_key` | BIGINT | Chave técnica interna, gerada por versão do registro |

Sem essas colunas explícitas, o histórico de mudanças (ex: troca de
partido de um parlamentar) não é rastreável de forma confiável.

### Fatos (ADR-012 — modelo de constelação)

> Cada tabela fato representa um único evento de negócio e um único
> grão analítico. Fontes distintas originam fatos distintas; as
> dimensões corporativas (`dim_data`, `dim_orgao`,
> `dim_unidade_gestora`) são compartilhadas entre todas elas.

| Tabela | Grão | Métricas Principais | Fontes |
|---|---|---|---|
| `fact_despesa` | 1 linha por despesa parlamentar | `valor_liquido`, `valor_glosa` | Câmara, Senado |
| `fact_emenda` | 1 linha por emenda parlamentar | `valor_empenhado`, `valor_liquidado`, `valor_pago` | CGU |
| `fact_cartao_cpgf` | 1 linha por transação de cartão corporativo | `valor_transacao` | CGU |
| `fact_presenca` | 1 linha por parlamentar/sessão | `resultado`, `is_ausencia_injustificada` | Câmara |
| `fact_votacao` | 1 linha por parlamentar/votação | `voto`, `seguiu_partido` | Câmara |
| `fact_gastos_mensais` | Agregado mensal por parlamentar | `total_gasto`, `num_fornecedores` | derivado |

**FKs institucionais e regras de nullability (ADR-010, ADR-012):**

| Tabela | `id_orgao` | `id_unidade_gestora` | `id_parlamentar` | `id_fornecedor` |
|---|---|---|---|---|
| `fact_despesa` | NOT NULL | nullable — inativo v1, fonte não fornece | NOT NULL | NOT NULL |
| `fact_emenda` | NOT NULL | nullable | **NOT NULL** — identidade do evento | — (não aplicável ao grão) |
| `fact_cartao_cpgf` | NOT NULL | **NOT NULL** — CGU sempre fornece `unidadeGestora.codigo` | **não referenciada** — ver nota | nullable — via CNPJ do estabelecimento |

> **Nota — `fact_cartao_cpgf` e `dim_parlamentar` (ADR-012):**
> `fact_cartao_cpgf` não referencia `dim_parlamentar` na versão
> inicial da arquitetura. O portador de um cartão CPGF pertence
> estruturalmente ao Poder Executivo — um portador eventualmente
> identificável como parlamentar é coincidência de dados, não
> relação de domínio, e não justifica FK opcional. Caso um
> requisito futuro exija esse cruzamento, a associação deve ser
> implementada via tabela bridge (ex: `bridge_cartao_parlamentar`),
> preservando o grão original da fato.

> **Nota — nullable não é regra universal:** a nullability de
> `id_unidade_gestora` depende exclusivamente da disponibilidade da
> informação na fonte, não de um princípio arquitetural único. Em
> `fact_despesa` é nullable porque Câmara/Senado ainda não fornecem
> essa informação; em `fact_cartao_cpgf` é NOT NULL porque a CGU já
> entrega `unidadeGestora.codigo` nativamente.

### Metadados de Reprodutibilidade (RF-12)

Toda fato carrega `run_id`, `pipeline_version`, `execution_timestamp`
e `source_version`. Estratégia completa de watermark por fonte e
reprodutibilidade documentada em `docs/engineering/versionamento.md`.

### Tabelas Analíticas (Gold)

| Tabela | Propósito |
|---|---|
| `supplier_concentration` | Índice HHI por fornecedor/parlamentar |
| `politician_similarity` | Score de similaridade entre parlamentares |
| `expense_outliers` | Anomalias detectadas por Isolation Forest |
| `supplier_growth` | Crescimento de receita pública por fornecedor |
| `network_edges` | Arestas do grafo parlamentar-fornecedor |
| `network_nodes` | Nós com métricas de centralidade |
| `risk_scores` | Score composto de risco por parlamentar |

---
 
## 8. Camada Semântica — Métricas Padronizadas
 
Todas as visualizações devem consumir essas definições. Nunca recalcular inline.
 
| Métrica | Fórmula | Fonte |
|---|---|---|
| `total_gasto` | `SUM(valor_liquido)` | `fact_despesa` |
| `gasto_medio` | `AVG(valor_liquido)` | `fact_despesa` |
| `num_fornecedores` | `COUNT(DISTINCT fornecedor_sk)` | `fact_despesa` |
| `ticket_medio` | `total_gasto / num_transacoes` | calculado |
| `valor_maximo` | `MAX(valor_liquido)` | `fact_despesa` |
| `valor_mediano` | `PERCENTILE_CONT(0.5)` | `fact_despesa` |
| `percentil_95` | `PERCENTILE_CONT(0.95)` | `fact_despesa` |
| `participacao_no_total` | `valor_liquido / SUM(valor_liquido) OVER (partição)` | calculado |
| `hhi` | `SUM(participacao^2)` | `supplier_concentration` |
| `taxa_ausencia` | `faltas_injustificadas / total_sessoes` | `fact_presenca` |
| `indice_alinhamento` | `votos_com_partido / total_votos` | `fact_votacao` |
| `risk_index` | índice base (CRITIC) + camada ML sobre os 6 scores de risco (ver §9, ADR-062) | `risk_scores` |
 
> **Nota de reconciliação:** `valor_maximo`, `valor_mediano` e
> `participacao_no_total` foram incorporados a esta tabela para
> eliminar a divergência anteriormente existente entre este documento
> e o artefato `docs/data/semantic_layer.md`. Esta tabela agora é a única fonte
> oficial de métricas — `docs/data/semantic_layer.md` deve ser tratado como
> histórico/rascunho, não como referência ativa.
 
---
 
## 9. Índices de Risco
  
Cada índice é documentado matematicamente no `ADR.md` (fórmulas de
referência nos ADRs 027, 003 e 062).

| Índice | Descrição | Fórmula (ADR-027) |
|---|---|---|
| `supplier_concentration_score` | Concentração de gastos em poucos fornecedores | `norm(hhi_p)`, `hhi_p = Σ_{f∈F_p} (v_{p,f}/V_p)²` (ADR-021) |
| `political_exposure_score` | Exposição a fornecedores compartilhados com muitos parlamentares | `norm(média_{f∈F_p} (n_f − 1))`, `n_f = nº de parlamentares que usam f` |
| `supplier_dependency_score` | Dependência do fornecedor em relação a poucos parlamentares | `norm(média_{f∈F_p} dep_f)`, HHI por fornecedor `dep_f = Σ_p (v_{p,f}/Σ_{p'}v_{p',f})²`. **Aprovado (ADR-062, altera o ADR-027):** média ponderada `norm(Σ_f (v_{p,f}/V_p)·dep_f)`; vigente em produção: média simples, até a ativação do `model_version` 1 |
| `expense_anomaly_score` | Proporção de despesas anômalas do parlamentar | `norm(a_p)`, `a_p = |despesas anômalas de p| / |despesas de p|`; anomalia = ≥2 dos 6 critérios (§10/ADR-002) |
| `network_influence_score` | PageRank no grafo parlamentar-fornecedor | `norm(pr_p)`, PageRank bipartido (Onda 3, ADR-030) |
| `spending_volume_score` | Gasto mensal do parlamentar vs pares de mesma casa e UF | `norm(max(0, z_p))`, `z_p = (ln x_p − mediana_g)/(1,4826·MAD_g)`, `x_p = total_p/meses_p` (ADR-062, item 4). **A implementar (Sprint 29, Onda 3)** |
| `risk_index` | Vigente: média ponderada normalizada dos 5 scores, `w_i = 0.2` (ADR-003). Aprovado (ADR-062): índice base CRITIC + camada ML sobre 6 scores | Vigente: `Σ_i w_i · score_i(p)`, `w_i = 0.2`. Aprovado: ver subseção "Risk Index revisado" |

> **Nota (ADR-029 — Aceito):** `expense_anomaly_score` é definido pela
> proporção de despesas que satisfazem a regra de anomalia (§10), na qual
> o Isolation Forest é **um dos 6 critérios** (score < −0.1), não o score
> em si — coerente com ADR-002.
 
### Fórmula vigente do Risk Index (ADR-003 — supersedido pelo ADR-062; vigente até a ativação do `model_version` 1)

Todos os scores individuais são normalizados via Min-Max para o
intervalo [0,1] antes da ponderação. Pesos uniformes (0.2 cada) são
o **baseline vigente** — configuraveis em `config/analytics.yaml`
(`risk.pesos`, fonte única ADR-008); a revisão não ocorre na Sprint 5,
mas após a Sprint 6.5, quando existir ≥12 meses de `fact_despesa` real
no Gold (ADR-029). Pesos só mudam por ADR de amendment do ADR-003,
nunca por operação manual.
 
```
risk_index = 0.2 * norm(supplier_concentration_score)
           + 0.2 * norm(political_exposure_score)
           + 0.2 * norm(supplier_dependency_score)
           + 0.2 * norm(expense_anomaly_score)
           + 0.2 * norm(network_influence_score)
```
 
A função de normalização Min-Max deve estar documentada na
Feature Store (`docs/data/ml_feature.md`) como feature derivada reutilizável.

### Risk Index revisado (ADR-062 — Aceito; ativação na Sprint 29, Onda 3)

Definição aprovada, **ainda não vigente em produção** (vigente: pesos 0.2
acima). A substituição de `risk.pesos` só ocorre com os critérios
pendentes do ADR-029 atendidos (ver Anexo do ADR-062).

- **6 scores:** `C` (concentração, `norm(hhi_p)`), `D` (dependência
  ponderada por valor), `E`, `A`, `N` (inalterados, ADR-027) e `V`
  (volume por pares (casa, UF), z robusto em log).
- **Índice base:** pesos CRITIC (Spearman, `1 − r`) estimados na janela
  de referência 2023–2025 e congelados por `model_version`.
- **Camada ML:** Isolation Forest sobre `[C, D, E, N, V]` (sem `A`,
  para não contar duas vezes o IF de despesas); SHAP restrito a ela.
- **Composição:** `risk_index = (1 − λ)·base + λ·ml`, `λ = 0,25`
  (baseline a calibrar).
- **Calibração (run 47c704df, `n_min_pares = 8`):** pesos pool
  C 0.174 / D 0.174 / E 0.164 / A 0.114 / N 0.231 / V 0.143;
  detalhes e ressalvas no Anexo do ADR-062. O CRITIC mede contraste
  informacional, não importância de risco.
- **Linguagem:** `risk_index` é "indicador para investigação", nunca
  "irregularidade" ou "corrupção".
 
---
 
## 10. Definição Formal de Anomalia
 
> **Decisão crítica — não alterar sem novo ADR.**
 
Uma despesa é considerada **anomalia estatística** quando satisfaz **pelo menos dois** dos critérios abaixo:
 
| Critério | Threshold |
|---|---|
| Z-score do valor vs histórico do parlamentar | > 2.5 |
| Isolation Forest score | < -0.1 (contaminação = 0.05) |
| Fornecedor com < 3 clientes parlamentares distintos | — |
| Empresa aberta há < 12 meses na data da despesa | — |
| Despesas com valor idêntico em ≥ 3 ocorrências no mês | — |
| Despesa em dia sem sessão parlamentar (feriado/fim de semana) | — |
 
> **Nota (ADR-002 — Aceito):** `contamination=0.05` é hiperparâmetro
> de treino do Isolation Forest; o threshold de score (`< -0.1`) é
> regra de decisão aplicada em inferência. Os dois não são
> redundantes — atuam em momentos distintos do ciclo de vida do
> modelo. Distinção detalhada em `docs/data/data_dictionary.md`.
 
---
 
## 11. Endpoints FastAPI
 
### Endpoints de Negócio
```
GET  /parlamentares                    # lista com filtros
GET  /parlamentares/{id}               # perfil completo
GET  /parlamentares/{id}/gastos        # histórico de despesas
GET  /parlamentares/{id}/rede          # rede de fornecedores
GET  /fornecedores                     # lista com filtros
GET  /fornecedores/{cnpj}              # perfil completo
GET  /fornecedores/{cnpj}/parlamentares
GET  /anomalias?threshold=2.5
GET  /rede/comunidades
GET  /qualidade/relatorio
GET  /pipeline/status
```
 
### Endpoints Agent-Ready (JSON semântico para LLMs)
```
GET  /agent/parlamentar/{id}
GET  /agent/fornecedor/{cnpj}
GET  /agent/anomalias
GET  /agent/context
```
 
---
 
## 12. Papéis de Desenvolvimento
 
| Papel | Responsabilidade | Sprints Principais |
|---|---|---|
| **Arquiteto** | Define arquitetura, ADRs, stack e decisões técnicas | 0A, 0B, 1 |
| **Engenheiro de Dados** | ETL, modelo medalhão, qualidade | 2, 3, 4, 6.5 |
| **Cientista de Dados** | Estatística, ML, análise de redes | 5 |
| **Engenheiro Backend** | FastAPI, contratos de API, integração com dashboard | 6, 7 |
| **Engenheiro de QA** | Testes, validação de contratos, cobertura | 8 |
| **Revisor Técnico** | Code review, inconsistências, melhorias | toda sprint, com ênfase em 6.5 |
| **Documentador** | README, PROJECT_CONTEXT.md, diagramas | toda sprint, com ênfase em 9 |
 
---
 
## 13. Roadmap de Sprints
 
| Sprint | Nome | Output Principal | Status |
|---|---|---|---|
| **0A** | Descoberta | Visão, personas, casos de uso, escopo | ✅ Concluída |
| **0B** | Arquitetura | Stack, diretórios, diagramas, convenções | ✅ Concluída |
| **1** | Modelagem | Schema completo + contratos de dados | ✅ Concluída |
| **2** | Bronze + Extração | Pipeline de ingestão funcionando | ✅ Concluída |
| **3** | Silver + Qualidade | Dados limpos + relatório Pandera | ✅ Concluída |
| **4** | Gold Layer | Star schema populado | ✅ Concluída |
| **5** | Analytics + ML + Redes | Tabelas analíticas + scores de risco | ✅ Concluída |
| **6** | FastAPI | API documentada e testada | ✅ Concluída |
| **6.5** | Validação Real | Pipeline end-to-end com dados reais | ✅ Concluída |
| **7** | Dashboard | Streamlit funcional | ✅ Concluída |
| **8** | Testes | Cobertura ≥ 80% | ✅ Concluída |
| **9** | Deploy + Docs | GitHub Actions + README completo | ✅ Concluída |
| **10** | Fornecedor + Agregações + Fix ML | Endpoint fornecedor→parlamentar, landing institucional, fix crítico do fluxo de ML (ADR-035/036) | ✅ Concluída |
| **11** | Identidade Visual e Experiência Analítica | Design system, gráficos tematizados (Altair+Plotly), rede interativa, AppTest (ADR-038/039) | ✅ Concluída |
| **12** | Batalha Parlamentar, Contador de Visitas e Congresso | Página comparativa, contador global DuckDB, CSS Congresso (ADR-040/041) | ✅ Concluída |
| **13** | Hardening CI, urlFoto e Fotos do Dashboard | Gitleaks/Dependabot/SHA pins, pipeline urlFoto Bronze→API, avatar no dashboard | ✅ Concluída |

> Roadmap estendido além das 12 sprints originais de
> `docs/governance/sprint_rules.md` (0A–9) — Sprints 10 e 11 nasceram
> de necessidades identificadas em produção após o fechamento do MVP
> formal. `sprint_rules.md` permanece como registro histórico do
> escopo original; este documento (§13) é a fonte viva do roadmap
> real.
 
---
 
## 14. Convenções de Nomenclatura
 
| Elemento | Convenção | Exemplo |
|---|---|---|
| Tabelas Bronze | `bronze_{fonte}_{entidade}` | `bronze_camara_despesas` |
| Tabelas Silver | `silver_{entidade}` | `silver_parlamentar` |
| Tabelas Fato | `fact_{entidade}` | `fact_despesa` |
| Tabelas Dimensão | `dim_{entidade}` | `dim_fornecedor` |
| Tabelas Analíticas | `{descricao}` | `supplier_concentration` |
| Funções Python | `snake_case` | `load_bronze_despesas()` |
| Classes Python | `PascalCase` | `DespesaExtractor` |
| Variáveis | `snake_case` | `total_gasto` |
| Constantes | `UPPER_SNAKE_CASE` | `MAX_RETRY_ATTEMPTS` |
| Arquivos Python | `snake_case.py` | `extract.py` |
| Branches Git | `sprint/{numero}-{descricao}` | `sprint/2-bronze-extract` |

**Ciclo de vida de branches:**

- **Permanentes:** `main` (estável/produção), `hml` (homologação) e
  `develop` (integração).
- **Fluxo:** `sprint/*` → merge em `develop` → merge em `hml` para
  validação no ambiente de homologação (`guia_deploy_operacao.md §7`) →
  PR de `hml`/`develop` para `main` (dispara deploy, ADR-037).
- **Temporárias:** branches de sprint (`sprint/{numero}-{descricao}`) são
  criadas no início de cada sprint para isolar o trabalho em andamento e são
  **deletadas após o merge em `develop`** com aprovação (ciclo da sprint,
  `sprint_rules.md`). Não acumular branches fechadas — o histórico permanece
  no `git log`. Exceções só com justificativa registrada em ADR.
 
---
 
## 15. Padrões de Código
 
- **PEP8** obrigatório
- **Type Hints** em todas as funções
- **Docstrings e comentários em português brasileiro** — variáveis,
  funções, classes e nomes de arquivos permanecem em inglês
  (decisão Sprint 1, refina a convenção original "código sempre em
  inglês"). Estrutura de docstring segue padrão Google Style,
  apenas traduzida.
- **Logging estruturado** em todos os módulos (`structlog`)
- **Configuração externa** via `config/*.yaml` e `.env` — zero hardcode
- **Retry automático** com `tenacity` (exponential backoff)
- **Tratamento de erros** explícito — nunca `except: pass`
 
---
 
## 16. Critérios de Conclusão do Projeto
 
> Volume de código não é critério. Qualidade é.
 
- [ ] Todas as funcionalidades do PRD implementadas
- [ ] Cobertura de testes ≥ 80%
- [ ] Pipeline reproduzível ponta a ponta
- [ ] Documentação suficiente para terceiro executar o projeto
- [ ] CI/CD funcionando com execução diária
- [ ] Código aderente às convenções definidas neste documento
- [ ] Todas as fontes de dados documentadas com confiabilidade
- [ ] Definição de anomalia documentada e implementada consistentemente
 
---
 
## 17. Restrições e Compliance
 
### LGPD
- CPFs de fornecedores PF: **HMAC-SHA256 com chave secreta**,
  gerenciada via GitHub Secrets / `.env` — nunca hardcoded no código
  ou em arquivos versionados (ver ADR-004). Salt fixo foi
  descontinuado por vulnerabilidade a ataque de força
  bruta/rainbow table, dado que o espaço de CPFs válidos é finito
  e computável.
- Nenhum CPF em texto claro é persistido na Gold nem exposto pela API — a
  pseudonimização acontece no transform Silver (`pipeline/pseudonymize.py`,
  ADR-033), antes de o dado chegar ao Gold. Bronze/Silver internamente
  dependem do dado bruto equivalente-público (CPF vem de fonte pública) e o
  hash é a fronteira de exposição.
- Chave HMAC deve ter plano de rotação documentado (ex: anual), com
  re-hash de dados históricos quando a chave for rotacionada.
- Dados pessoais de terceiros não públicos: mascarar.
- Base legal: interesse público / transparência (Art. 7º, III, LGPD)
- README deve conter seção explícita de privacidade, incluindo a
  estratégia de pseudonimização adotada.
 
### Dados
- Nunca utilizar dados privados
- Nunca fazer scraping sem autorização explícita
- Documentar versão e data de cada fonte consumida
 
---
 
*Este documento é atualizado ao final de cada sprint pelo papel de Documentador.*
*Versão atual: 3.3 — **Sprint 18 FECHADA.** Homepage v3 com dados vivos (métricas/rankings via API, hero.jpg), menu mobile acessível, cobertura histórica Câmara/Senado, schemas Silver/Gold. ADRs 001-046. Commits principais: `d5ea4a0` (S18 rebuild), `33989fc` (S17 menu), `f1efbfb` (S16 FECHADA).*

*Atualização 30/08/2026 (Revisor Técnico): Auditoria formal de
fechamento das Sprints 12 e 13 (PR #43 — `docs/audit_sprint12_13.md`).
Backlog.md §13, CHANGELOG.md e PROJECT_CONTEXT.md §13 sincronizados.
Ver ADR-040 (contador visitas), ADR-041 (comparabilidade de período).
Sprints 10-13 documentadas. `validacao.habilitado` temporariamente `true`
(Bronze OOM com histórico completo — pendente otimização).*
