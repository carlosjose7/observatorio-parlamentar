# BACKLOG.md
# Plataforma de Inteligência Parlamentar Brasileira

> Backlog vivo do projeto. Atualizado ao final de cada sprint pelo
> papel de Documentador. Itens concluídos não são removidos —
> permanecem marcados como referência histórica.

---

## Sprint 0A — Descoberta e Produto

☑ Definir visão do produto e proposta de valor
☑ Definir personas (5 perfis de usuário)
☑ Definir casos de uso (CU-01 a CU-08)
☑ Definir requisitos funcionais (RF-01 a RF-12)
☑ Definir requisitos não funcionais (9 categorias)
☑ Definir critérios de sucesso (Sprint 0A + produto)
☑ Definir escopo explícito da v1/MVP (dentro/fora do escopo)
☑ Validar roadmap de 12 sprints (`docs/governance/sprint_rules.md` + `PROJECT_CONTEXT.md §13`)
☑ Auditoria de consistência entre artefatos do projeto (15 artefatos revisados)
☑ Reconciliar divergência de contagem de sprints (12 sprints confirmado)
☑ ADR-002 — Formalizar distinção `contamination` vs. threshold de score (Isolation Forest)
☑ ADR-003 — Definir pesos do `risk_index` (0.2 uniforme, baseline Sprint 0B)
☑ ADR-004 — Atualizar pseudonimização de CPF (salt fixo → HMAC-SHA256)
☑ Criar `docs/data/data_dictionary.md` (estrutura inicial)
☑ Deprecar `docs/data/semantic_layer.md` em favor de `PROJECT_CONTEXT.md §8`
☑ Aprovar papéis de desenvolvimento para sprints 6.5, 7 e 9 (`PROJECT_CONTEXT.md §12`)

☑ Atualizar `PROJECT_CONTEXT.md` com as seções 1.1–1.5 (casos de uso, RF, RNF, critérios de sucesso, escopo) — conteúdo já aprovado, pendente de inclusão física no arquivo
☑ Atualizar `PROJECT_CONTEXT.md §12` removendo nota de "proposto" (papéis já aprovados)
☑ Bump de versão `PROJECT_CONTEXT.md` para 0.4

---

## Sprint 0B — Arquitetura da Solução

☑ Provisionar VPS Oracle Cloud (Always Free) — instância VM.Standard.A1.Flex (2 OCPU/12GB), compartment observatorio-parlamentar, VCN/subnet dedicadas, Docker instalado, SSH hardening aplicado (root/senha desabilitados), Security List + UFW restritos ao IP de administração
  > **Nota de reconciliação (19/12/2026):** a restrição por `ufw` nunca foi aplicada. A VM real é Oracle Linux com `firewalld`; a restrição de IP da porta 22 existe somente na Security List da OCI. Registro da Sprint 0B mantido como histórico.
☑ Revisar stack tecnológica (`PROJECT_CONTEXT.md §4`) — versões fixas, dependências adicionadas ao `pyproject.toml`, Dockerfiles atualizados para usar grupos opcionais
☑ Consolidar diagramas de alto nível — `docs/architecture/arch_medalhao.md`, `arch_deploy.md`, `arch_pipeline.md`
☑ Validar estrutura de diretórios (`PROJECT_CONTEXT.md §6`) — sincronizada com o disco, incluindo `nginx/`, `scripts/`, `infra/cloud-config.yaml`, `.dockerignore`, `LICENSE`, `pyproject.toml` e diretórios de sprint com anotações
☑ Formalizar diretório infra/ no PROJECT_CONTEXT.md §6 (cloud-init Oracle Cloud)
☑ Registrar ADRs iniciais de arquitetura — ADR-005 (Organização da documentação), ADR-006 (Stack e dependências), ADR-007 (Containers e deploy), ADR-008 (Configuração externa), ADR-009 (Batch/Lambda)
☑ Consolidar `PROJECT_CONTEXT.md` v1.0 — stack, diagramas, diretórios, ADRs 001-009 e versão final da sprint
☑ Atualizar `docs/data/data_dictionary.md` — schemas reais da Câmara e Senado (Sprint 0B)
☑ Obter chave da API CGU e explorar schema real — 3 endpoints documentados (emendas, cartões, órgãos), campos mortos identificados, padrão transversal de valores/datas/CNPJ registrado
---

## Backlog Futuro (pós-v1 — fora do escopo do MVP, ver `PROJECT_CONTEXT.md §1.5`)

☐ Cruzamento com dados eleitorais do TSE
☐ Enriquecimento via CNAE
☐ Autenticação/autorização de usuários
☐ Alertas automáticos/notificações proativas de anomalias
☐ Versionamento multi-tenant ou multi-instância do dashboard
☐ Avaliar Tailscale/WireGuard para acesso SSH sem dependência de IP público (exige novo ADR se adotado)
☐ Avaliar DDNS ou automação de atualização da Security List para IP dinâmico

---
## Sprint 1 — Modelagem de Dados

☑ ADR-010 — Dimensão institucional `dim_orgao` + `dim_unidade_gestora` (SIAFI-ready, fonte_origem genérica)
☑ ADR-011 — Refinamento da pseudonimização CPF/CNPJ (string vazia → NULL, distinção por comprimento, schema `dim_fornecedor` revisado)
☑ ADR-012 — Separação de fatos por domínio de negócio (modelo de constelação: `fact_despesa`, `fact_emenda`, `fact_cartao_cpgf`)
☑ Código SIAFI do Senado Federal identificado (UG 020001, Gestão 00001) — pendência da Sprint 0B resolvida
☑ Correção de tipagem `codDocumento` (Câmara) — confirmado formato GUID, tipado VARCHAR
☑ Documentado requisito de parsing explícito de `dataDocumento` (Câmara) e datas pt-BR (Senado/CGU) na Silver
☑ `data_dictionary.md` — schemas completos Gold (`dim_orgao`, `dim_unidade_gestora`, `dim_fornecedor` revisado, `fact_despesa` com FKs institucionais)
☑ Modelo ER completo em Mermaid (`docs/architecture/arch_er.md`) — constelação de fatos com dimensões compartilhadas
☑ Contratos de interface Pydantic — Bronze/Silver por fonte (`pipeline/camara/schemas.py`, `pipeline/senado/schemas.py`, `pipeline/transparencia/schemas.py`) e Gold (`pipeline/gold.py`)
☑ Contratos compartilhados centralizados em `pipeline/contracts.py` (LoadMetadata, TipoDocumento, Poder, FonteOrigemUnidadeGestora, resolve_tipo_documento)
☑ Decisão de estrutura de diretórios — Opção A confirmada (sem novas pastas `schemas/`/`gold/`, aderente a `PROJECT_CONTEXT.md §6`)
☑ Convenção de código atualizada (`PROJECT_CONTEXT.md §15`) — comentários/docstrings em português, variáveis/funções/classes em inglês
☑ Estratégia consolidada de watermark e versionamento (`docs/engineering/versionamento.md`) — RF-01/RF-12, cobrindo as três fatos e tabela de controle `pipeline_runs`
☑ `PROJECT_CONTEXT.md §7` atualizado — modelo dimensional completo com constelação de fatos, FKs institucionais e regras de nullability documentadas

### Pendências em aberto (não bloqueiam fechamento, mas devem ser resolvidas antes da Sprint 2)

☑ Decimal confirmado para campos monetários em Silver/Gold (precisão sobre performance)
☐ Código SIAFI da Câmara dos Deputados — ainda não identificado (não bloqueia grão de `dim_orgao`)
☑ Revisão técnica cruzada de todos os artefatos da Sprint 1 — 3 achados de sincronia de documentação corrigidos (catálogo `data_dictionary.md` reposicionado, nota obsoleta removida, cabeçalho/rodapé `PROJECT_CONTEXT.md` atualizado)
☐ Atualizar `PROJECT_CONTEXT.md §6` (estrutura de diretórios) para refletir os arquivos novos criados nesta sprint (`pipeline/contracts.py`, `pipeline/camara/schemas.py` etc.) — ainda dentro da estrutura existente, mas os nomes de arquivo específicos não estavam listados
☑ `CHANGELOG.md` — criado como artefato formal na Sprint 2 (commit `285eab8`)

---

## Sprint 2 — Pipeline Bronze

☑ Implementar extração e persistência em Bronze das três fontes (`pipeline/camara`, `pipeline/senado`, `pipeline/transparencia`) — Parquet + MinIO local, retry tenacity (ADR-009)
☑ Deduplicação por chave natural na escrita (read-merge-write, keep-first-seen) e `pipeline_runs` não-particionado por run_id
☑ Watermark em store isolável; persistido **após** escrita bem-sucedida (versionamento.md §2.1)
☑ Carga histórica na primeira execução (watermark vazio) com `carga_historica` por fonte em `config/sources.yaml`
☑ Modo de validação (`validacao:` em `config/pipeline.yaml`) — janela truncada + watermark em namespace isolado (Opção B)
☑ Smoke tests 15/15 passando (backfill multi-ano, cartões cruza-anos, isolamento de watermark)

### Observações de implementação

☑ **Senado — carga histórica (resolvida).** Durante a implementação notou-se que a extração
   era "só o ano corrente", sem parâmetro de backfill isolado na fonte (ADR-009). Isso já não
   se aplica: a Sprint 2 provê backfill/backfil histórico via `carga_historica.ano_inicio` do
   Senado, que varre os anos até o corrente na primeira carga. Nota deprecada.

☐ **CGU Emendas — rollover de ano após o backfill (a conferir).** O campo de watermark de
   emendas guarda o último ano processado. Com a janela virando lista de anos truncada, o
   problema lexicográfico do `max()` já não se aplica (ano é só número), mas vale confirmar o
   comportamento pós-backfill: ao virar o ano seguinte, o incremental deve avançar para o ano
   novo (e não reprocessar indefinidamente o ano do watermark).

---

## Sprint 3 — Pipeline Silver e Qualidade

☑ ADR-013 — Fronteira de validação Pydantic vs. Pandera (registro individual vs. DataFrame agregado; quarentena de inválidos)
☑ ADR-014 — Deduplicação independente por camada (Silver deduplica pela chave de negócio pós-normalização, não assume a Bronze)
☑ ADR-015 — Data Quality Report persistido em tabela estruturada (`data_quality_report` particionada por `run_id`)
☑ ADR-016 — Módulo dedicado de normalização multi-fonte (`pipeline/normalize.py`)
☑ ADR-017 — Política de resolução de autor de emenda (individual vs. colegiado); execução diferida para a Sprint 4 (dependência de camada); chave de dedup composta `(ano, codigo_emenda)`
☑ Pipeline Silver — motor completo (dedup ADR-014, gate Pandera ADR-013, persistência DuckDB, DQ Report ADR-015) — **nota corretiva (ADR-023): apenas o motor foi entregue; o caminho de carga (transform.py) não existe e foi absorvido como pré-requisito da Sprint 4/Onda 1**
☑ Quarentena de registros inválidos (`quarantine_*`) — não descartar nem derrubar a execução
☑ `data_quality_report` — persistido a cada execução, agora com `registros_deduplicados`
☑ Helper de parse (`pipeline/normalize.py`) — encerra em NULL/NaT + log estruturado, nunca exceção; coberto por testes unitários isolados
☑ Fechar Sprint 3 — 55 testes passando; cobertura `pytest-cov` da subárvore `pipeline` em **82%** (RNF ≥80% satisfeito)

### Onda 2 — `silver_emenda` e `silver_cartao` (expansão de escopo da Sprint 3)

☑ `silver_cartao` — reutiliza `normalize`/`quality`; schema Pandera próprio com `unidade_gestora_codigo`/`unidade_gestora_nome` **NOT NULL** (reflete `fact_cartao_cpgf`, ADR-012); UK do fato não fixada no schema (o `id` nativo da CGU não chega à Silver)
☑ `silver_emenda` — reutiliza `normalize`/`quality`; chave de dedup composta **`(ano, codigo_emenda)`** (ADR-017); `nome_autor` normalizado e `tipo_emenda` fielmente tipado, **sem** tentativa de `id_parlamentar` (deferido ao Gold)
☑ **Persistência das linhas removidas pela dedup da Silver** — `escrever_dedup_removidas_duckdb` grava em `dedup_removidas_{tabela}` (padrão `quarantine_` reusado) e `data_quality_report` contabiliza `registros_deduplicados` (extensão ADR-015). Distingue "removido por duplicação real" de "removido por chave mascarada `S/I`" (ADR-017)
☑ Tratar `codigo_emenda = "S/I"` como anomalia de qualidade — `_codigo_emenda_nao_si` no gate de `silver_emenda` (observado na amostragem da API, ADR-017)

### Dívida consciente registrada (Sprint 8 — Testes/cobertura)

☐ **Cobertura `pipeline/silver.py` em 77%** — abaixo da média do módulo (`quality.py` 96%, `normalize.py` 97%) e do limiar global de 80%. O global de 82% já satisfaz a RNF, mas a base de orquestração (`carregar_tabela_silver`, duckdb persistence) merece elevação na Sprint 8.
☐ **Ruff não configurado** — segue como dívida técnica de lint; coberto na Sprint 8 junto com a elevação de cobertura.

### Escopo futuro explícito (não nesta sprint)

☐ **RF-07 — HTML do Data Quality Report.** a geração de relatório HTML fica reservada para a
   Sprint de documentação automática (RF-07), consumindo a tabela `data_quality_report` —
   não implementada na Sprint 3 (ADR-015).

---

## Sprint 4 — Camada Gold (pré-requisitos herdados da Sprint 3)

> **Pré-requisito documental:** a promoção de `fact_emenda` não pode ocorrer
> sem implementar a política de resolução de autor definida no **ADR-017**
> (matching por nome contra `dim_parlamentar` SCD2, vigente no ano da emenda;
> quarentena com motivos `autor_colegiado`/`autor_nao_resolvido`/`autor_ambiguo`).

### Planejamento arquitetural — ADRs 018–023 (concluído)

☑ **ADR-018 — dbt Core no Gold com quarentena por construção** (sem hooks Pandera): dbt entra de vez na camada Gold (ADR-006 postergado para a Sprint 4); quarentena expressa como par de models `{entidade}.sql`/`{entidade}_quarantine.sql` (regra no próprio SQL); `schema.yml` como segunda camada de checagem; Pandera segue exclusivo da fronteira Bronze→Silver; dbt é a única forma regular de escrita no Gold.
☑ **ADR-019 — `pipeline_runs` Parquet (Bronze) → DuckDB (Gold)**: tabela controla em DuckDB, model dbt incremental chaveado por `run_id`; Bronze Parquet permanece como source/registro imutável e como dbt source (`sources.yml`); `scripts/backfill_pipeline_runs.py` migra o histórico das Sprints 2/3.
☑ **ADR-020 — SCD Type 2 para `dim_parlamentar`**: merge/upsert por snapshot (fecha vigente, insere nova versão); vigência-por-ano via `[effective_date, end_date)` (insumo do ADR-017 na Onda 2); `surrogate_key` BIGINT por versão.
☑ **ADR-021 — Tabelas analíticas §7**: agregados puros (`supplier_concentration`, `supplier_growth`) populados na Onda 1; dependentes de ML/rede (`risk_scores`, `expense_outliers`, etc.) criadas como schema vazio (placeholder) e populadas só na Sprint 5.
☑ **ADR-022 — Contrato de qualidade Gold**: `relationships` + `not_null` por FK em `schema.yml` para todo fato; motivo de FK órfã na quarentena (`motivo_quarentena = 'fk_orfa:{coluna}'`); singular tests de FK com `severity: warn` + threshold > 5% configurável, sem bloquear `dbt build`; falha estrutural (`not_null`/`unique`) bloqueia (o `dbt build` é o gate).
☑ **ADR-023 — Silver sem caminho de carga**: verificação contra o repo revelou que os 3 `transform.py` (Câmara, Senado, CGU) não existem; `carregar_tabela_silver` nunca é chamada; o DAG só tem `_executar_bronze`. Os 3 módulos entram como **pré-requisito da Onda 1** (Trilha B), com interface comum (cada um usa `normalize.py` e chama `carregar_tabela_silver` com chave/campos por entidade).

### Trilha A — Não bloqueada (não depende de `silver_*` populada)

☑ Setup do Gold: `gold/` com `profiles.yml` (target DuckDB, **um único arquivo** `DUCKDB_DATABASE_PATH`), `dbt_project.yml`, `models/sources.yml` (lê `main.silver_*` no mesmo DuckDB); `dbt-duckdb`/`dbt-core` já no grupo `pipeline` do pyproject.
☑ `dim_data` — calendário completo gerado (2015 em diante, início real da Câmara), `data_sk` YYYYMMDD e flags; fine como model dbt sem dependência de fonte.
☑ `dim_orgao` — tabela de referência institucional semeada (Câmara, Senado com UG/Gestão SIAFI), **não** derivada de `silver_despesa` (que não tem coluna de órgão).

### Trilha B — Bloqueada até os `transform.py` (pré-requisito ADR-023)

☑ `transform.py` Câmara → `silver_despesa` (`fonte=camara`, chave `["fonte","cod_documento"]`, ADR-023) + DAG task Silver — `pipeline/camara/transform.py`.
☑ `transform.py` Senado → `silver_despesa` (`fonte=senado`, mesmo contrato) — `pipeline/senado/transform.py`.
☑ `transform.py` CGU → `silver_emenda` (chave `["ano","codigo_emenda"]`) e `silver_cartao` (chave `["id"]`, id nativo da CGU propagado até a Silver) + DAG task Silver — `pipeline/transparencia/transform.py`.
☑ `pipeline_dag.py` — task `executar_silver` conectando Bronze→Silver (ADR-023), agregando os 4 `carregar_silver_*` com XCom.
☑ `dim_fornecedor` — de `silver_despesa` com CPF pseudonimizado na Silver (ADR-033: HMAC-SHA256 aplicado no `transform.py`, `pipeline/pseudonymize.py`; CNPJ claro) + `tipo_documento` (ADR-011) + quarentena por construção.
☑ `dim_categoria_despesa` — de `silver_despesa.tipo_despesa` + quarentena.
☑ `pipeline_runs` dbt incremental operante (glob no Bronze Parquet; sem arquivos → **zero linhas**, nunca linha fictícia — `where false` com schema compatível); pendente o `scripts/backfill_pipeline_runs.py` para migrar o histórico das Sprints 2/3 (ADR-019).
☑ Agregados analíticos puros (`supplier_concentration`, `supplier_growth`) populados (ADR-021) — Onda 3 (`models/analytics/`, HHI por parlamentar/ano + crescimento YoY por fornecedor/ano; contratos em `gold.py`).
☐ `supplier_concentration` cobre granularidade por-parlamentar (HHI do gasto do parlamentar em fornecedores). Granularidade complementar por-fornecedor (HHI da dependência do fornecedor em parlamentares) **não foi modelada** — pré-requisito de `supplier_dependency_score` (§9, ADR-003) na Sprint 5.

### Onda 2 — `dim_parlamentar` SCD2 + mecanismo ADR-017

> **Pré-requisito de cobertura (decisão do usuário):** os dados mestres
> Bronze→Silver precisam cobrir **Câmara e Senado**, e o SCD2 no Gold só
> inicia após essa cobertura. Sem as duas Casas, `fact_emenda` mascara
> emendas de senador como `autor_nao_resolvido` (ADR-017) e `dim_parlamentar`
> nasceria parcial. A implementação foi fatiada por Casa.

- ☑ **Câmara — dados mestres Bronze→Silver** (`e3a5275`): extração de deputados
  (lista paginada + detalhe com `ultimoStatus`), snapshot `parlamento/camara/`,
  colunas de Silver centralizadas em `pipeline/silver.py` (ADR-023).
- ☑ **Senado — dados mestres Bronze→Silver**: `extract_senadores` via
  `GET /senador/lista/atual.json` (lista já traz partido/UF/legislatura; sem
  request por id), snapshot `parlamento/senado/`, fonte='senado', task
  `senado_parlamentares` no DAG.
- ☑ `dim_parlamentar` SCD Type 2 (ADR-020) — `effective_date`/`end_date`/`is_current`/`surrogate_key`; recomputada deterministicamente do histórico de snapshots (idempotente, `end_date` na data as-of real, não da execução); quarentena por construção (ADR-018).
- ☑ Resolução autor → `id_parlamentar` em Gold (ADR-017): `tipo_emenda` como discriminador de colegiado (`emenda_tipos_colegiados`, var dbt a validar com o catálogo real); matching por nome normalizado contra a versão vigente no ano da emenda (`[effective_date, end_date)`).
- ☑ Mecanismo de qualidade/quarentena do Gold para `autor_colegiado`/`autor_nao_resolvido`/`autor_ambiguo`/`autor_fora_cobertura` — `emenda_autor` (só resolvido) + `emenda_autor_quarantine` (motivos `autor_colegiado`/`autor_ambiguo`/`autor_fora_cobertura`/`autor_nao_resolvido`); classificação centralizada no modelo efêmero `em_autor_classificacao`.
- ☑ **ADR-024 — paridade semântica `silver_parlamentar` (Câmara×Senado)**: `id_legislatura` derivada de calendário (`pipeline/parlamento.py`, nunca da API) + `gt(0)` no gate (fim do bug do `0` do Senado); `situacao_bruta` + `situacao_normalizada` (de-para versionado, sentinela `nao_mapeado`).
- ☐ **Catálogo real de `situacao` (ação de seguimento do ADR-024)**: na primeira captura real, verificar vocabulários de `DescricaoParticipacao` (Senado) e `ultimoStatus.situacao` (Câmara) e adicionar ao de-para com teste.
- ☐ **Manutenção periódica do calendário `LEGISLATURAS` (ação de seguimento do ADR-024)**: a derivação de `id_legislatura` cobre as legislaturas 54ª–58ª (fim exclusivo em 2031-02-01); snapshots além da janela caem no gate `gt(0)` → quarentena. **Gatilho**: ampliar `pipeline/parlamento.py::LEGISLATURAS` a cada início de legislatura (ex.: 59ª a partir de 2031-02-01, cobre a janela 2035 do `dim_data` Gold). **Dono**: owner do pipeline.
- ☐ **`dim_unidade_gestora` ATIVADA na Onda 3 (substitui o item schema-only
  acima, ADR-025)**: com o `fact_cartao_cpgf` a fonte existe no grão (a própria
  CGU entrega `unidadeGestora.codigo`) e o contrato exige a FK NOT NULL — a
  dimensão foi materializada a partir de `silver_cartao` (chave natural
  `(fonte_origem='CGU', codigo)`) e o seed `dim_orgao` ganhou o Poder
  Executivo genérico (sigla `EX`, JOIN por sigla — ADR-022.1, sem literal).

### Onda 3 — Fatos

☑ `fact_despesa` (Câmara/Senado) — promoção da Silver + checks `relationships` (ADR-022).
☑ **`fact_cartao_cpgf` (CGU — ADR-012/ADR-025)**: promoção da Silver com
   `id_unidade_gestora` NOT NULL (dimensão ativada na Onda 3, ver item acima) e
   `id_orgao` = EX por construção; `cartao_unidade` (efêmero) resolve UG+órgão,
   `cartao_fornecedor` resolve `id_fornecedor` nullable (ADR-011); quarentena
   `fact_cartao_cpgf_quarantine` com `motivo_quarentena` (`orgao_nao_resolvido`/
   `unidade_gestora_nao_resolvida`/`data_nao_resolvida`); checks `relationships`
   + `not_null` + test custom `fk_orphan_pct` (ADR-022.3a). Teste de integração
   `tests/pipeline/test_gold_cartao.py` (promoção, lag EX→quarentena, órfãos
   acima/abaixo do limiar).
☑ `fact_emenda` (CGU) — promoção via `emenda_autor` (ADR-017): somente autoria individual resolvida sem ambiguidade; `fact_emenda_quarantine` com `motivo_quarentena` (`autor_colegiado`/`autor_ambiguo`/`autor_fora_cobertura`/`autor_nao_resolvido`/`orgao_nao_resolvido`); `id_orgao` derivado por JOIN de `dim_orgao` via `sigla` (CD/SF) da `fonte` da versão casada (`emenda_autor_orgao`) — sem literal hardcoded (ADR-022.1), não-match → quarentena `orgao_nao_resolvido`; `data_sk` em 31/12/ano; checks `relationships` + `not_null` + test custom `fk_orphan_pct` com threshold percentual >5% (var `fk_orfas_threshold_pct`, fonte única `data_quality.fk_orfas_threshold_pct` em `config/pipeline.yaml` injetada via `get_dbt_vars()`) e severidade `warn` (ADR-022.3a).
☑ `schema.yml` + singular tests de cada fato (referencial/órfãos `warn`, estrutura `error`).
☐ Placeholder das tabelas de ML (ADR-021) como schema vazio.

---

## Sprint 5 — Analytics + ML + Redes

> **Dono:** Cientista de Dados (PROJECT_CONTEXT §12). Roadmap da Sprint 5
> (§13) define estatística, detecção de anomalias, clusterização, análise
> de redes (NetworkX), scores de risco e tabelas analíticas.

### Onda 0 — Arquitetura (ADRs)

☑ **ADR-026 — Fronteira de escrita dbt ↔ Python/ML no Gold (Aceito)**:
   Python (`pipeline/analytics/`) escreve exclusivamente em schema
   `ml_staging` (DuckDB, single-writer); dbt consome como `source()` e
   materializa `risk_scores`, `expense_outliers`, `network_edges`,
   `network_nodes`, `politician_similarity` (placeholders ADR-021, item
   217) como models Gold regulares com `schema.yml`/`relationships`/
   `fk_orphan_pct` (ADR-022.3a, `severity: warn`). Opção C (models dbt
   `language: python`) avaliada e descartada — reabertura exige ADR de
   superseding.
☑ **ADR-027 — Fórmulas explícitas dos 5 scores individuais do §9**
   (Aceito): `supplier_concentration_score` (norm(hhi_p), ADR-021),
   `political_exposure_score` (norm(média (n_f − 1) dos fornecedores)),
   `supplier_dependency_score` (norm(média dep_f; HHI por fornecedor,
   granularidade do item 173)), `expense_anomaly_score` (norm(proporção
   de anomalias §10/ADR-002)), `network_influence_score` (norm(PageRank
   bipartido)). `risk_index` = Σ w_i·score_i, w_i=0.2 (ADR-003/ADR-029).
☑ **ADR-028 — Contrato da Feature Store** (Aceito): `pipeline/features.py`
   (modelo Pydantic `Feature`/`FeatureRegistry` + enum `FeatureCategoria`
   `agregado|ml|composicao|funcao`), valida `feature_store/registry.yaml`;
   campos obrigatórios (nome, descrição, fórmula, origem, tipo, categoria,
   última atualização, consumidores) fecham `ml_feature.md`; teste
   `test_features.py` garante registry válido e feature não-órfã.
☑ **ADR-029 — Revisão dos pesos do `risk_index`** (Aceito): pesos 0.2
   permanecem baseline durante toda a Sprint 5 (configuráveis via
   `config/analytics.yaml` → `risk.pesos`); revisão empírica é evento
   **pós-Sprint 6.5** (≥12 meses de `fact_despesa` real no Gold), via
   ADR de amendment do ADR-003, com sensibilidade + validação de face;
   pesos só mudam por ADR, nunca por operação manual.
☑ **ADR-030 — Materialização do grafo NetworkX** (Aceito): recálculo
   **total por execução** de `network_edges`/`network_nodes` chaveado por
   `(run_id, periodo)` em `ml_staging`, models dbt Gold clean-slate
   (ADR-026); PageRank global invalida incremental simples; limite de
   arestas (`config/analytics.yaml` → `rede.limite_arestas_recorte`) vira
   disjuntor com alerta no DQ Report para ADR de superseding futuro;
   `politician_similarity` compartilha o mesmo staging.

### Ondas 1–3 (implementadas)

☑ **Onda 1 — Feature Store + Analytics estatística** (`84de54d`,
   lineage corrigida em `a6b239e`): `pipeline/features.py` (ADR-028) —
   contrato Pydantic `Feature`/`FeatureRegistry` + `FeatureCategoria`
   (`agregado|ml|composicao|funcao`) validando `feature_store/registry.
   yaml`; features registradas (5 fórmulas de score do ADR-027,
   `risk_index`, funções `minmax`/`regra_anomalia`); `pipeline/analytics.
   py` — estatística descritiva + correlações determinísticas; testes
   `test_features.py`/`test_analytics.py`.
☑ **Onda 2 — Detecção de anomalias** (`6a2e957`): `pipeline/anomalies.py`
   conforme §10/ADR-002 — `is_anomalia = num_criterios >= 2` dos 6
   critérios (Z-score > 2.5, Isolation Forest contra `0.05`/threshold
   `< −0.1` com distinção treino×inferência preservada, fornecedor < 3
   clientes, empresa < 12 meses, valores idênticos ≥ 3 no mês, dia sem
   sessão); reuso da feature `regra_anomalia` (ADR-028);
   `ml_staging.expense_outliers` (ADR-026) + Gold `expense_outliers`
   (inner join `fact_despesa`, ADR-018) com contrato em `gold.py`;
   testes `test_anomalies.py`/`test_gold_expense_outliers.py`.
☑ **Onda 3 — Rede + clusterização** (`76ce55b`): `pipeline/network.py` —
   grafo **bipartido** parlamentar↔fornecedor de `fact_despesa`
   (PageRank global do período — never subgrafo, ADR-030.1; centralidade
   de grau; comunidades determinísticas RF-12; similaridade de cosseno
   `politician_similarity` CU-08/§7); `ml_staging.network_edges|
   network_nodes|politician_similarity` (ADR-026/030) + Gold com `exists`
   condicionado por `tipo_no`/dimensões (SCD2-safe); disjuntor
   `rede.limite_arestas_recorte=50000` (ADR-030.3); contratos em
   `gold.py`/`schema.yml`; testes `test_network.py` (18) +
   `test_gold_network.py` (2). Suíte `tests/pipeline` — 189 passed.

### Onda 4 (implementada)

☑ **Onda 4 — Scores + risk_index** (`7192692`): `pipeline/risk.py` —
   os 5 scores individuais do ADR-027 consumindo os raws das Ondas 1–3 no
   grão `(periodo, id_parlamentar)`: `supplier_concentration_score` (HHI
   Gold `supplier_concentration`), `political_exposure_score` (média_{f∈F_p}
   (n_f−1) de `fact_despesa`), `supplier_dependency_score` (`dep_f = Σ_p
   share²` do fornecedor), `expense_anomaly_score` (`a_p` de
   `ml_staging.expense_outliers`) e `network_influence_score` (PageRank de
   `ml_staging.network_nodes`). Normalização Min-Max **por período** via
   feature `normalizar_minmax` (ADR-003/028) + `risk_index = Σ w_i·score_i`
   com `risk.pesos` de `config/analytics.yaml` (0.2 uniforme, ADR-029;
   `RiskSettings` valida soma 1). `ml_staging.risk_scores` (ADR-026) + Gold
   `risk_scores.sql` (`exists` SCD2-safe) com contrato em `gold.py`/
   `schema.yml`; testes `test_risk.py` (19) + `test_gold_risk.py` (2).
   **Correção pós-revisão** (`9ab951b`): média do `political_exposure_score`
   agora sobre os fornecedores DISTINTOS de p (únidade de média do ADR-027,
   não a despesa) + test genérico Gold `nao_negativo` em
   `fact_despesa.valor_liquido` (contrato do HHI, já garantido na Silver
   pelo Pandera `ge(0)` — ADR-013). Suíte `tests/pipeline` — **212 passed**.

---

## Sprint 6 — API (FastAPI)

> **Onda 1 concluída** — infra da API + contratos de resposta sobre o Gold +
> primeiros endpoints de negócio do `PROJECT_CONTEXT.md §11`. Fronteira de
> leitura exclusiva do Gold (DuckDB read-only via `DUCKDB_DATABASE_PATH`,
> ADR-026); falhas de esquema degradam como HTTP 503 (Gold indisponível).
> **Onda 2 concluída** — perfil completa, rede materializada e fornecedores com
> agregados (Gold consultado diretamente; nenhuma análise é recalculada por
> request — ADR-030). **Onda 3 concluída** — anomalias (threshold = piso de
> zscore), comunidades, qualidade/relatório (ADR-031) e pipeline/status.
> **Onda 4 concluída** — endpoints agent-ready (ADR-032): JSON semântico
> agregado para LLMs (`/agent/parlamentar`, `/agent/fornecedor`,
> `/agent/anomalias` resumo, `/agent/context` retrato sistêmico).

### Onda 1 (implementada)

☑ **Onda 1 — Infra da API + contratos + `/parlamentares` e
   `/parlamentares/{id}/gastos`** (`61968f6`): `config/api.yaml` +
   `ApiSettings` (ADR-008 — identificação, host/porta, paginação e
   `ano_minimo_consulta`; nada hardcoded); `api/repo.py` read-only sobre o
   Gold com `GoldIndisponivel` → 503; contratos de resposta
   `api/schemas/parlamentares.py` (`extra="forbid"`) espelhando as colunas
   emitidas pelos modelos dbt (SCD2 `is_current`); endpoints paginados com
   filtros nome/uf/partido e gastos com dimensões resolvidas
   (fornecedor/categoria/`dim_data`), 404/422/503; `api/main.py` usa a config
   e preserva `/` e `/health`. Testes `tests/api/test_parlamentares.py` (16)
   com DuckDB determinístico + TestClient. Suíte completa
   `tests` — **228 passed**.
   **Selo de contrato** (`5f4131f`): `tests/integration/test_api_gold_contrato.
   py` (5) roda o **dbt real do Gold** (via subprocesso, isolando a conexão
   read-write do adaptador — API reabre estritamente `read_only`, ADR-026) e
   trava o contrato pipeline→Gold→API. Apanhou drift real: `dim_data` emite
   `data` (não `data_completa` do `gold.py:DimData`) — corrigido na consulta
   de gastos e no fixture da API. Suíte completa `tests` — **233 passed**
   (212 pipeline + 16 API + 5 integração).

### Onda 2 (implementada)

☑ **Onda 2 — Perfil completo, rede e fornecedores** (`9e3cb43`): 
   `GET /parlamentares/{id}` — perfil vigente do SCD2 (ADR-020) resolvendo
   `sigla_partido`/`sigla_uf`/`situacao_normalizada` emitidas pelo dbt;
   `GET /parlamentares/{id}/rede` — consome **o Gold materializado**
   (`ml_staging.network_nodes/edges` promovidos por `network_nodes.sql`/
   `network_edges.sql`), nunca recalcula PageRank/comunidades por request
   (ADR-030); `GET /fornecedores` (filtros `nome` ILIKE + `tipo_documento`,
   422 para valor inválido); `GET /fornecedores/{cnpj_cpf_valor}` — dimensão
   + agregados sobre `fact_despesa` (`num_despesas`, `valor_liquido_total`);
   `GET /fornecedores/{cnpj_cpf_valor}/parlamentares` — agregado
   parlamentar↔fornecedor (vigentes, `total_gasto` desc). CNPJ exposto claro,
   CPF somente pelo hash HMAC (ADR-011 — buscar por CPF cru retorna 404
   honesto). Schemas `api/schemas/fornecedores.py` + extensão de
   `parlamentares.py` (`extra="forbid"`); repo com decorator `_tratar_erro_gold`
   centralizado; fixture determinística `tests/api/conftest.py` (SPT).
   Testes: `tests/api/test_parlamentares.py` estendido (16→21) +
   `tests/api/test_fornecedores.py` (10) — **31 API**; selo de contrato
   `tests/integration/test_api_gold_contrato.py` estendido (5→10) validando
   perfil (SCD2 → PARTIDO B), fornecedores (CNPJ claro/HMAC), agregados e o
   **bind das colunas de rede** contra o dbt real (200 honesto com staging
   vazio, nunca reanálise). Suíte completa `tests` — **253 passed**
   (212 pipeline + 31 API + 10 integração).

### Onda 3 (implementada)

☑ **Onda 3 — Anomalias, comunidades, qualidade e status** (`50d7ef8`):
   `GET /anomalias?threshold=` — despesas sinalizadas da Gold
   `expense_outliers` (ADR-002/§10); `threshold` é **piso de `zscore`**
   sobre o conjunto já sinalizado (decisão fixada na revisão desta Onda 3 —
   a API não reabre o `-0.1` do Isolation Forest nem os `>= 2` critérios,
   ADR-026/ADR-030), negativo/não-numérico → 422 (mesmo contrato de erro da
   Onda 2). `GET /rede/comunidades` — agrupamento por `comunidade_id` dos
   nós já materializados (`network_nodes`, ADR-030) com nome resolvido das
   dimensões. `GET /qualidade/relatorio` — **ADR-031**: `data_quality_report`
   (Silver, ADR-015) promovida à Gold por model dbt (mecanismo da Opção A do
   ADR-026) para a API continuar read-only sobre o Gold; `regras_violadas`
   desserializada em `list[str]`; filtro `tabela` + paginação.
   `GET /pipeline/status` — controle `pipeline_runs` (ADR-019), mais
   recentes primeiro, observadora passiva do orquestrador. Schemas
   `anomalias.py`/`rede.py`/`qualidade.py`/`pipeline.py` (`extra="forbid"`).
   Testes: 4 arquivos novos em `tests/api` (19 testes — **50 API**); selo de
   contrato estendido (10→14) validando o bind das colunas de
   `expense_outliers`/`network_nodes` (200 honesto com staging vazio) e a
   promoção de `data_quality_report` + `control.pipeline_runs` no dbt real.
   **Achado de implementação corrigido no selo**: `control` é `incremental`
   e a tabela Silver de mesmo nome já existia → o dbt fazia `INSERT INTO`
   (append = duplica + VARCHAR em vez de TIMESTAMP); materializado como
   `table` (full replace) — a Gold passa a emitir `execution_timestamp`
   TIMESTAMP e 1 linha. Suíte completa `tests` — **276 passed**
   (212 pipeline + 50 API + 14 integração).

### Onda 4 (implementada)

☑ **Onda 4 — Endpoints agent-ready (RF-05/ADR-032)**:
   `/agent/parlamentar/{id}` — perfil vigente do SCD2 (ADR-020) + métricas §8
   (`total_gasto`, `gasto_medio`, `num_transacoes`, `num_fornecedores`,
   `valor_maximo`, `valor_mediano`, `percentil_95` — agregação SQL sobre
   `fact_despesa` do Gold) + `hhi_recente`/`hhi_periodo`
   (`supplier_concentration`, grão ano×parlamentar) + `risk_index` e 5 scores
   do período mais recente (`risk_scores`, ADR-027/029) + contagem/proporção
   de anomalias (`expense_outliers`) + top-5 fornecedores por valor;
   `/agent/fornecedor/{cnpj_cpf_valor}` — perfil `dim_fornecedor` + agregados
   (`total_recebido`, `gasto_medio`, `valor_maximo`, `num_transacoes`,
   `num_parlamentares`) + top-5 parlamentares (join `is_current`); CPF só
   HMAC (ADR-011). `/agent/anomalias` — **resumo agregado**, não espelho
   paginado: total, por ano, por critério disparado e top-10 por zscore com
   nome do parlamentar. `/agent/context` — **retrato sistêmico** (CU-07):
   métricas globais do Gold, períodos com dados, resumo do último
   `data_quality_report` e da última execução `pipeline_runs`. **ADR-032**:
   JSON semântico para LLM (Camada Semântica §8 + scores §9/ADR-027/028), na
   mesma fronteira read-only do ADR-026, sem recalcular nada por request
   (ADR-030); `taxa_ausencia`/`indice_alinhamento` fora por inexistência de
   `fact_presenca`/`fact_votacao`. Schemas `api/schemas/agent.py`
   (`extra="forbid"`), 4 funções em `api/repo.py`, router
   `api/routers/agent.py`. Testes: `tests/api/test_agent.py` (8 — **58 API**);
   selo de contrato estendido (14→18) — seed `ml_staging.risk_scores`
   atravessa o model dbt até a Gold, `supplier_concentration` derivada do dbt
   (hhi ≈ 0.5556) e bind das colunas de risco/concentração/fato/dimensão.
   Suíte completa `tests` — **288 passed** (212 pipeline + 58 API + 18
   integração).

### Ondas (pendentes — Sprint 6.5)

> **Dívida técnica aceita no fechamento da Onda 2** (backlog Sprint 6/6.5):
> **paridade automatizada** dbt model → `schema.yml` → Pydantic → API — os
> contratos de resposta e o `gold.py` deveriam ser **gerados a partir do
> schema emitido** pelos modelos dbt (não escritos à mão e divergindo, como em
> `DimParlamentar` → `sigla_partido`/`sigla_uf` e `DimData` → `data`). O selo
> de contrato `tests/integration/test_api_gold_contrato.py` já é a barreira
> detecta-falsos; a dívida é apenas a automação da paridade em si.

---

## Sprint 6.5 — Validação End-to-End

> **Resíduo registrado no fechamento da Sprint 4/Trilha B** (não bloqueante):
> o encadeamento `executar_bronze >> executar_silver` foi confirmado por
> **leitura de código**, não por import-test do DAG — Airflow não está
> instalado no ambiente de desenvolvimento. É a mesma classe de lacuna de
> "parece certo no código, mas nunca foi exercitado" que originou o ADR-023.

☑ **`test_dag.py`** — import-test do DAG com Airflow `DagBag` (sem subir o
   scheduler): valida parsing do módulo `pipeline/dags/pipeline_dag.py`, a
   estrutura de dependências de todas as tasks (ordem passada Bronze→Silver→
   Gold) e a integridade XCom (`executar_silver` consome o `run_id` da
   upstream). Importado via `pytest.importorskip("airflow")` — o extra
   `pipeline` é optional-dependency; em dev local sem Airflow o teste é
   pulado e em CI/containers com o extra instalado vira barreira real.

☑ **Manutenção estrutural — realocação dos módulos analíticos** (padrão §6):
   `analytics.py`/`risk.py` → `analytics/parliamentarians/`, `anomalies.py` →
   `analytics/anomalies/`, `network.py` → `analytics/network/`, `features.py`
   → `analytics/features.py` (git mv, histórico preservado). Imports internos,
   docstrings e comentários ativos sincronizados; referência obsoleta a
   `pipeline/pipeline.py` removida da árvore §6. Suíte 306 testes verdes após
   a realocação (230 pipeline + 58 API + 18 integração).

☑ **Corretivos do prompt de QA (Sprint 6.5)**:
   - **BUG-001** — incremental da Bronze avançava para período inexistente;
     agora extrai o período seguinte apenas quando já existe, senão reextrai o
     corrente (`_proximo_mes_competencia`/`_proximo_ano_competencia` +
     `run_pipeline(execution_timestamp=...)`). 3 testes de regressão.
   - **BUG-003** — Silver idempotente por chave de negócio: `escrever_validos_
     duckdb` virou UPSERT (DELETE+INSERT na chave). 2 testes de regressão.
   - **BUG-005** — `fontes_com_erro` tipada `list[str]` na API e
     `cast(null as varchar[])` no ramo vazio de `pipeline_runs.sql`.
   - **BUG-006** — `limite` de `/pipeline/status` confirmado dentro do teto
     (`le=config.limite_maximo`), coberto por teste.

☑ **ADR-033 — Pseudonimização de CPF movida para a Silver** (transform onde o
   hash é aplicado; Gold repassa sem UDF). Plugin `hmac_udf.py` removido do
   `profiles.yml`; `pipeline/pseudonymize.py` é a fonte única; seeds dos
   testes Gold carregam o hash (asserções de dimensão preservadas).

☑ **BUG-004 — migração de schema legado na Silver** (corretivo QA): tabelas
   criadas por versões anteriores (menos colunas) são migradas via `ALTER
   TABLE ADD COLUMN` antes do INSERT por nome (`_criar_tabela_se_necessario` +
   `_insert_por_nome` em `pipeline/silver.py`), com teste de contrato
   `test_migracao_de_schema_em_tabela_legada`.

☑ **Validação E2E real (`scripts/run_e2e_local.py`, Bronze→Silver→Gold com
   APIs reais em modo validação)** — corretivos adicionais encontrados
   exercitando a cadeia ponta-a-ponta com dados das quatro fontes:

   - **BUG-007 — inferência de tipo da coluna de texto toda nula**: a
     Câmara grava `nome_parlamentar` 100% nulo e o DuckDB inferia
     `INTEGER` ao criar `silver_despesa` (primeira carga); o Senado (nomes
     reais) derrubava o INSERT com `ConversionException`. `_criar_tabela_
     se_necessario` agora normaliza colunas `object` para `string` antes da
     inferência (VARCHAR). Regressão `test_coluna_de_texto_toda_nula_nao_
     vira_integer_no_schema`.
   - **BUG-008 — cartões CGU anteriores a 2015**: o parser e o gate Pandera
     de `silver_cartao` rejeitavam transações de 2012-2013 (início real dos
     cartões CPGF, `mes_inicio "01/2013"`), mandando a fonte inteira para
     quarentena. Limites de sanidade ajustados para 2012 (`normalize.py`) e
     gate do cartão com `nao_anterior_a(2012)`. Regressões
     `test_ano_inicial_cgu_2012_aceito` e `test_transacao_de_2012_aceita_
     inicio_real_cgu`. Ainda assim, o horizonte `dim_data` do Gold é
     2015-2035 (espelho do início da Câmara) — transações de cartão
     pré-2015 vão para `fact_cartao_cpgf_quarantine` (`data_nao_resolvida`),
     limitação conhecida aceita.
   - **BUG-009 — `ml_staging` ausente no build Gold completo**: os models
     analytics leem `ml_staging` (escrita exclusiva dos scripts de ML,
     ADR-026); o runner E2E agora cria o schema VAZIO antes do `dbt build`
     (mesmo contrato do teste de contrato), habilitando os 224 nodes.
   - **BUG-010 — `pipeline_runs` Gold vazio/consolidação de tipos mistos**:
     o glob `bronze_pipeline_runs_dir` era relativo ao arquivo do DuckDB,
     mas o DuckDB resolve caminhos relativos ao cwd → 0 arquivos. Ajustado
     para relativo ao repo root, e o `read_parquet` do `pipeline_runs.sql`
     passou a usar `union_by_name = true` + `cast(... as varchar[])` para
     consolidar arquivos legados com `fontes_com_erro` `INTEGER[]`
     (lista vazia) e atuais `VARCHAR[]`. Regressões em
     `tests/pipeline/test_gold_pipeline_runs.py`.
   - **BUG-011 — runner E2E**: faltavam `import json`/`import sys` no
     subprocesso do `dbt build` (NomeError); caractere `→` no `print` do
     `--reset` quebrava com cp1252 em stdout redirecionado. Corrigidos em
     `scripts/run_e2e_local.py`.
   - **Resultado**: Bronze `success` (4 fontes), Silver com despesa Câmara
     9.350 + Senado 63.874, parlamentar 514+162, cartão ~120k, emenda
     45.799; Gold `dbt build` **PASS=224 ERROR=0**; `pipeline_runs` 12
     linhas no DuckDB dev.

☑ **Dívida consciente (registrada no fechamento do QA, BUG-002) —
   criptografia em repouso do MinIO NÃO implementada.** Registrada como
   item fechado de registro (não como trabalho pendente): a camada Bronze
   cumpre a condição de acesso restrito (MinIO exposto apenas em
   `127.0.0.1:9000/9001`, rede interna `observatorio-net`,
   `no-new-privileges`), mas o volume `minio_data` não tem criptografia em
   repouso (server-side do MinIO ou disco cifrado). Mitigação atual: acesso
   restrito + pseudonimização na Silver (ADR-033). Endurecimento futuro:
   habilitar criptografia server-side (SSE-S3/KMS) ou cifrar o disco/volume,
   e atualizar ADR-033 quando implementado.

☑ **Segurança — secrets externalizados (CWE-798) e pendência de rotação.**
   O commit `b03170a` (Sprint 6.5) removeu os secrets hardcoded do
   `docker-compose.yml` (Fernet key, senhas admin/postgres → variáveis de
   ambiente com `:?Defina ...` no `.env`), incluindo a postura "fail-fast"
   que impede o stack de subir sem as credenciais. **Análise do histórico
   (varredura dos 872 blobs, Sprint 6.5):** o ÚNICO secret versionado foi
   uma Fernet key curta no `docker-compose.yml` (13 chars, inválida como
   Fernet — o Airflow não iniciaria com ela); **nenhuma** senha real, chave
   CGU ou `CPF_HMAC_SECRET_KEY` esteve em commits. **Decisão: não reescrever
   o histórico** (a Fernet key não tem valor de exploração; force-push
   reescreveria todos os SHAs e quebraria clones/CI sem benefício
   proporcional). Mitigações aplicadas:
   1) **Secret scanner no CI** — Gitleaks adicionado ao
      `.github/workflows/pipeline.yml` (job `secret-scan`, dispara em
      `workflow_dispatch` + `pull_request`) com `.gitleaks.toml` próprio
      (regra extra para Fernet key + campos de secret do projeto) — impede
      regressão da CWE-798;
   2) **Rotação recomendada no ambiente local** — a Fernet key antiga que
      esteve no histórico deve ser substituída por uma nova gerada com
      `Fernet.generate_key()` no `.env` (qualquer valor que já esteve em
      repositório público trata-se como comprometido). Mesma regra para
      `CGU_API_KEY`/`CPF_HMAC_SECRET_KEY` se alguma cópia do `.env` com
      valores reais tiver sido compartilhada.

*Este documento é atualizado ao final de cada sprint pelo papel de Documentador.*
*Versão atual: 1.6 — **Sprint 6.5 — DONE / QA APPROVED** — Validação End-to-End: manutenção estrutural completa (módulos analíticos em `analytics/` §6), corretivos do prompt de QA BUG-001/003/004/005/006 com regressões, ADR-033 (pseudonimização na Silver), import-test do DAG (`tests/pipeline/test_dag.py`, Airflow via optional-dependency), dívida de criptografia MinIO registrada (BUG-002), secrets externalizados (CWE-798) com **varredura do histórico (872 blobs: nenhum secret real, teste de controle 3/3) e decisão de não reescrever**, Gitleaks no CI (`.gitleaks.toml` + job `secret-scan`) — **308 testes verdes** (232 pipeline + 58 API + 18 integração). **Validação E2E real concluída** (Bronze→Silver→Gold com APIs reais em modo validação): corretivos BUG-007/008/009/010/011 + regressões, Gold `PASS=224 ERROR=0`, `pipeline_runs` 12 linhas no dev; **316 testes verdes** (240 pipeline + 58 API + 18 integração + 1 skip Airflow). **Alinhamento documental da pseudonimização (BUG-DOC-001):** README, PROJECT_CONTEXT (RF-06/RNF) e ADR-004 agora refletem ADR-033 — Bronze mantém CPF bruto equivalente-público, Silver é a fronteira do hash. Dívida técnica de paridade dbt→Pydantic→API registrada (próxima sprint). Sprint 6 fechada (288). ADRs 001-033. Recomendação pós-fechamento: proteção da branch `develop` exigindo `secret-scan` como check obrigatório (Sprint 9).*

*Manutenção estrutural Sprint 6.5: módulos analíticos realocados de `pipeline/` para `analytics/` conforme §6 (git mv); referência obsoleta a `pipeline/pipeline.py` removida da árvore §6; 306 testes verdes após a realocação (230 pipeline + 58 API + 18 integração). Corretivos QA e ADR-033; **308 testes verdes** ao final (232 pipeline + 58 API + 18 integração).*

---

## Sprint 7 — Dashboard (Streamlit) — FECHADA

☑ **`dashboard/client.py`** — cliente HTTP da API REST (RF-05, ADR-026):
   um método por endpoint, com `ApiError` (erro de negócio com `detail`) e
   `ApiIndisponivel` (rede offline → página mostra estado amigável). Base URL
   de `API_URL` (config/dashboard.yaml, ADR-008; docker-compose injeta
   `http://api:8000`; dev `http://localhost:8000`; nginx expõe `/api/`).

☑ **`dashboard/ui.py`** — componentes reutilizáveis: `formatar_moeda` pt-BR,
   `carregar_com_feedback` (spinner + erro amigável), `estado_api`,
   `metricas_seguras`, `tabela_exportavel` (CSV/Excel/PDF, RF-08).

☑ **Config (ADR-008)** — `config/dashboard.yaml` + `DashboardSettings` em
   `pipeline/config.py`: título, `url_env_var`/`url_padrao`, timeout,
   `exportacao_formatos`. Loader cacheado `load_dashboard_settings`/`get_dashboard`.

☑ **Página 01 — Visão Geral** (`dashboard/app.py`): KPIs globais (total
   gasto, transações, fornecedores, parlamentares, anomalias) via
   `/agent/context`; períodos com dados; status dos serviços; execuções
   recentes (`/pipeline/status`).

☑ **Página 02 — Parlamentar**: busca por nome/UF/partido, perfil SCD2 e
   despesas com filtro por ano e exportação.

☑ **Página 03 — Partido** e **Página 04 — Estado**: agregação por partido/UF
   com total gasto por parlamentar.

☑ **Página 05 — Fornecedor**: perfil + top parlamentares; CNPJ claro, CPF
   pseudonimizado (ADR-011/033).

☑ **Página 06 — Rede**: grafo parlamentar-fornecedor (NetworkX + matplotlib)
   e comunidades (ADR-030) com exportação PNG/CSV.

☑ **Página 07 — Anomalias**: agregados por ano/critério (`/agent/anomalias`)
   + lista com threshold de z-score (`/anomalias`, ADR-002).

☑ **Página 08 — ML/Risco**: scores de risco em radar (ADR-029), risk index e
   top fornecedores via `/agent/parlamentar/{id}` (ADR-032).

☑ **Página 09 — Qualidade**: Data Quality Report do Gold (`/qualidade/
   relatorio`, ADR-033) com resumo por tabela.

☑ **Página 10 — Metadados**: catálogo de fontes e execuções do pipeline
   (`/pipeline/status`, RF-12).

☑ **UX**: erro amigável quando a API está offline (`carregar_com_feedback` +
   `st.stop`), spinners de carregamento, navegação consistente por abas/barra
   lateral.

☑ **`tests/dashboard/`** — 20 testes: client (montagem de rotas/params,
   `ApiError`/`ApiIndisponivel`, base URL via env) + UI (`formatar_moeda`,
   `tabela_exportavel` com dados/vazio).

☑ **`pyproject.toml`** — extra `dashboard` (`openpyxl`/`matplotlib`);
   `[tool.setuptools.packages.find]` declarado para resolver o flat-layout.

### Resultado Sprint 7
Dashboard validado com `AppTest` contra o DuckDB dev (dados reais do E2E):
KPIs com total gasto R$ 4,5M / 8.983 transações / 4.319 fornecedores /
432 parlamentares; perfil e risco de parlamentar real (204379);
DQ report e execuções renderizando. Suíte completa **336 passed, 1 skipped**
(20 novos + 316 anteriores). *Roadmap §13 atualizado (Sprint 7 em andamento).*

### Auditoria técnica (gates de revisão) — Sprint 7
☑ **Gate 1 — HTTP client robusto** (`dashboard/client.py`): JSON inválido em
   2xx vira `ApiError` (não escapa `JSONDecodeError`); retry limitado p/
   transitórios (5xx/rede, GET idempotente), 4xx nunca retried; limite de
   tamanho de resposta (`resposta_max_bytes`); mensagens sem URL interna.
☑ **Gate 2 — Exportações limitadas** (`dashboard/ui.py`): Excel/PDF com teto
   `exportacao_max_linhas` + aviso de truncamento; CSV completo (RF-08).
☑ **Gate 3 — Rede com teto**: página 06 limita arestas/nós renderizados; API
   `/rede/comunidades` ganhou `limite_nos` (default 200, teto 1000, enforced
   no SQL via `row_number()` por comunidade/período por pagerank desc).
☑ **Gate 4 — CNPJ URL-encoded** (`_codificar_path`): `/` de máscara não
   quebra rota; regressão de CNPJ mascarado.
☑ **Gate 5 — E2E HTTP real**: `tests/dashboard/test_integracao_api.py` sobe
   uvicorn sobre Gold semeado e conecta o `ApiClient` por socket TCP — sem
   mock de resposta. 8 cenários.
🟠 **Dívida registrada — autenticação/TLS pendentes (ADR-007).** O dashboard
   amplia a superfície da API (agora consumível publicamente via nginx).
   Antes de expor fora de rede confiável/VPN, exigir: TLS (terminação no
   reverso) e autenticação se a API servir dado individual. Não bloqueia o
   fechamento funcional; permanece como item explícito de deploy (Sprint 9).

*Versão atual: 2.2 — **Sprint 7 — DONE / QA APPROVED** — Dashboard Streamlit: cliente da API (RF-05), 10 páginas (visão geral, parlamentar, partido, estado, fornecedor, rede, anomalias, ML/risco, qualidade, metadados), exportações CSV/Excel/PDF (RF-08), UX com erro amigável; config ADR-008 (`config/dashboard.yaml`) e extra `dashboard`. **Auditoria técnica concluída (Gates 1-5):** client HTTP robusto (retry/limites/erros amigáveis), exportações com teto, rede limitada na API (`limite_nos`), CNPJ URL-encoded, E2E HTTP real sem mock — **349 testes verdes** (1 skip Airflow). Dívida técnica registrada e não bloqueante: autenticação/TLS pendentes (ADR-007, Sprint 9). Commit de fechamento: `bdf1cb3`. Sprint 6.5 fechada (QA approved). Sprint 7 fechada (349). ADRs 001-033.*

---

## Sprint 8 — Testes e Qualidade — FECHADA

**Objetivo:** elevar a confiança dos módulos de maior risco, preservar a
cobertura global em pelo menos 80% e transformar cobertura/lint em gates locais
reprodutíveis. Baseline de abertura: **349 passed, 1 skipped (Airflow)** e
**88%** de cobertura global.

### Prioridade 1 — contratos Gold e persistência Bronze

- ☑ **Contratos de `pipeline/gold.py`** — testes unitários de validação e
  rejeição dos contratos Pydantic da camada Gold (tipos, campos obrigatórios,
  regras de nulidade e valores inválidos). O dbt continua validado pelos testes
  de integração já existentes em `tests/pipeline/test_gold_*.py`; este item não
  introduz um segundo orquestrador dbt.
- ☑ **`pipeline/storage.py`** — cobertura dos dois backends e dos ramos de
  persistência: diretório vazio, projeção de colunas, deduplicação mensal/anual,
  chave nula, arquivo de controle e serialização MinIO com cliente fake.

### Prioridade 2 — gate de qualidade

- ☑ **Ruff** — adicionado ao extra `dev`, configurado com o conjunto inicial
  de erros de execução (`E4`, `E7`, `E9`, `F`) e validado por `python -m ruff
  check .`. A migração de regras estritas de estilo/import ordering fica
  **deferida como item de backlog** (Sprint 9 ou migração própria) — ver
  "Dívida registrada na Sprint 8".
- ☑ **Coverage** — declarado `fail_under = 80` e incluído `dashboard` no source
  monitorado, sem mascarar módulos por exclusões novas; ajustar somente após a
  suíte permanecer acima do limiar.

### Prioridade 3 — lacunas remanescentes

- ☑ Elevar a cobertura de `watermark.py`, `pseudonymize.py`,
  `senado/transform.py` e routers de parlamentares/fornecedores: stores JSON/
  Airflow fake e namespace, falhas fail-fast do HMAC, carga Senado vazia e
  delegação Silver, e degradação Gold→503 em todas as rotas individuais.
- ☑ Critérios de anomalia — `analytics/anomalies/anomalies.py` confirmado em
  **100%** na reexecução limpa do gate de fechamento. O 87% registrado era
  artefato de medição: um `.coverage` acumulado de execuções anteriores excluía
  os testes de fronteira/persistência que já existiam
  (`test_fornecedor_coluna_ausente_ou_lote_vazio_nao_acusa`,
  `test_empresa_nova_com_base_vazia_nao_acusa`,
  `test_valores_identicos_com_dimensao_vazia_nao_acusa`,
  `test_avaliar_criterios_vazio_preserva_schema`,
  `test_avaliar_criterios_degrada_sem_dimensao_ou_fornecedor`,
  `test_escrita_outliers_vazia_nao_abre_duckdb`). Nenhum teste novo necessário.

### Resultado da terceira entrega (gate consolidado de fechamento)

Suíte completa reexecutada com `.coverage` limpo: **374 passed, 1 skipped
(Airflow)** e cobertura global de **93,58%**. Módulos em 100%:
`gold.py`, `watermark.py`, `pseudonymize.py`, `senado/transform.py`, routers
de parlamentares/fornecedores, `anomalies.py`. `storage.py` em 99% (1 ramo
parcial) e `dashboard` em 100% (`app.py`)/90%/62% (`ui.py`).

### Critérios de aceite

- ☑ Suíte completa verde: **374 passed, 1 skipped** (Airflow opcional), em
  18min31s (medição limpa, 33min52s na primeira execução).
- ☑ Cobertura total de **93,58%** (limiar >= 80%) com relatório por módulo.
- ☑ `python -m ruff check .` verde e `pytest --cov` falha abaixo do limiar
  configurado.
- ☑ Contratos de dados Gold e comportamento de storage exercitados sem MinIO
  real ou rede externa.

### Itens aceitos e deferidos (registro explícito de fechamento)

- 🟠 **Ruff estrito (import ordering/estilo)** — conjunto `E4/E7/E9/F`
  aplicado; regras de estilo/`I` (import ordering) **deferidas** para migração
  própria (Sprint 9 ou posterior), com porta de entrada controlada — não é uma
  reformatação massiva acoplada ao fechamento.
- 🟢 **`pipeline/storage.py` em 99%** (1 ramo parcial `188->190`) — **aceito**
  como está; acima do limiar global, sem exigência de 100%.
- 🟢 **`dashboard/ui.py` em 62%** — **aceito** (acima do limiar global de 80%);
  cobertura dos utilitários de exportação (tabela_exportavel/estado_api)
  registrada como dívida futura.
- 🟢 **`dashboard/app.py` em 0%** — entrypoint Streamlit (`if __name__ ==
  "__main__"`), não importado por testes; característica normal de entrypoint.
- ✅ Nenhum ADR novo necessário — sem decisão arquitetural, apenas qualidade
  e teste; ADRs vigentes 001-033.

### Fechamento da Sprint 8

**Sprint 8 — DONE / QA APPROVED.** Testes e qualidade: contratos Gold (100%),
persistência Parquet (99%), watermark/pseudonimização/Senado/routers/anomalias
(100%), gates locais de Ruff (extra `dev`) e coverage (`fail_under = 80` com
`dashboard` no source). **374 testes verdes, 1 skip Airflow, 93,58% de
cobertura global** em medição limpa (0:18:31). Commit de fechamento:
`fdad9c0`. ADRs 001-033.

*Versão atual: 2.3 — **Sprint 8 — DONE / QA APPROVED** — Testes e qualidade:
contratos Gold (100%), storage Parquet (99%), watermark/pseudonimização/
transformação Senado/routers de parlamentares e fornecedores/anomalias (100%),
gates locais de Ruff (`E4/E7/E9/F`) e coverage (`fail_under = 80`, `dashboard`
no source) — **374 testes verdes, 1 skip (Airflow), 93,58% de cobertura global**
(medição limpa, 0:18:31). Aceitos: storage 99% e dashboard/ui.py 62% (acima do
limiar). Deferido: Ruff estrito/import ordering (Sprint 9). Sem ADR novo.
Commit de fechamento: `fdad9c0`. Sprint 7 fechada (349). Sprint 6.5 fechada
(QA approved). ADRs 001-033.*

---

## Sprint 9 — Deploy + Documentação — FECHADA

**Objetivo:** ativar CI real (testes/lint/secret scan em todo PR), executar o
pipeline diariamente em produção (ADR-034), completar README e guias de
instalação/deploy/operação, e fechar dívidas registradas.

### Gate 1 — CI real (substitui o placeholder)

- ☑ Renomear `.github/workflows/pipeline.yml` → `ci.yml` (escopo real é CI,
  não execução de pipeline de dados — ADR-034).
- ☑ Job de testes: `pytest --cov` (gate `fail_under = 80` ativo) em
  ubuntu-latest, com instalação dos extras `api,pipeline,dashboard,
  analytics,dev`. Nota: no CI o Airflow existe → `test_dag.py` roda como
  barreira real (5 testes), total esperado **379 passed, 0 skipped**.
- ☑ Job de lint: `python -m ruff check .`.
- ☐ Gitleaks como *required status check* na branch protection de `develop`
  (configuração no GitHub Settings; documentada, sem artefato de código).
  **Nota:** requer ajuste manual de branch protection (Gates em Settings).
  ☑ **Concluído (27/08/2026):** Gitleaks, Ruff e pytest configurados como
  required status checks em `develop` e `main` via GitHub API.

### Gate 3 — Deploy automático (27/08/2026)

- ☑ **Workflow `deploy.yml`** criado e testado: dispara em `push` para `main`,
  roda em self-hosted runner na VPS, executa pull + build + restart containers.
- ☑ **Self-hosted runner** (`github-runner.service`): agente GitHub Actions
  rodando como serviço systemd, usuário `opc`, labels `self-hosted,linux,arm64`.
- ☑ **Branch protection** configurada em `develop` e `main`: status checks
  obrigatórios, review obrigatório, dismiss stale reviews.
- ☑ **ADR-037** documenta a decisão, riscos e mitigações.
- ☑ **Remoção de `observatorio-parlamentar.old`** após validação.

### Gate 2 — Execução diária (ADR-034, Opção B)

- ☑ `scripts/run_pipeline_daily.sh` — sobe perfil `pipeline` (só
  postgres+scheduler), healthcheck `list-import-errors`, unpause explícito,
  trigger com `run_id` determinístico, polling via `list-runs --output json`
  (compatível com Airflow 2.9, que exige `execution_date` no `dags state`),
  `down` garantido no trap EXIT; timeouts via env vars.
- ☑ Units `systemd` (`observatorio-pipeline.timer`/`.service`) em `infra/`
  (oneshot, 03:00 America/Sao_Paulo, `Persistent=true`).
- ☑ Provisionamento: `usermod -aG docker ubuntu` no `cloud-config.yaml`
  (posteriormente migrado para Oracle Linux/`opc`/firewalld — ver nota de
  migração abaixo); instalação/atualização das units no `deploy.sh`.
- ☑ **Bugfix latente:** `pipeline_dag.py::_executar_gold` usava
  `json.dumps`/`sys.path` no subprocesso do dbt sem importá-los
  (`NameError` em produção) — `import json`/`import sys` adicionados.
- ☑ **Bugfix de duplicação de agendamento:** `schedule="@daily"` no DAG
  competia com o timer `systemd`, causando execuções concorrentes na
  primeira tentativa de backfill em produção. Corrigido para
  `schedule=None` — agendamento exclusivamente externo (mesclado em
  `61c4c66`, PR #6). `test_dag.py` atualizado.
- ☑ **Bugfix `pipeline_runs` vazio (ADR-019 em produção):** a Bronze grava
  o controle `pipeline_runs` no MinIO (storage MinIO, ADR-007), mas o dbt
  Gold lia o glob local `data/bronze/...` → 0 arquivos, "pipeline_runs
  zero-linhas". Corrigido: `profiles.yml` ganhou extensão `httpfs` + secret
  S3 path-style (endpoint SEM scheme — DuckDB 1.0.0 gerava URL quebrada com
  `http://`); `get_dbt_vars()` injeta `bronze_pipeline_runs_dir=s3://<bucket>/...`
  quando `MINIO_ENDPOINT` configurado. Validado no HML (4 execuções) e PRD.
- ☑ **Robustez do Gold sem dados CGU:** `_garantir_silver_cgu_vazio` cria
  `silver_cartao`/`silver_emenda` vazias (schema declarativo de
  `schemas_silver.py`) quando a CGU não retorna dados no período — o dbt
  build completo falhava com "table does not exist" (mesmo padrão do
  `_garantir_ml_staging_vazio`, ADR-026).
- ☑ **Ambiente HML portado:** `docker-compose.hml.yml`, `config.hml/`,
  `.env.hml.example` e `scripts/run_hml_e2e.sh` (branch `hml` órfã →
  `develop`), com isolamento corrigido (`*_ENV_FILE` apontando para
  `.env.hml`).
- ☑ **Fix de deploy:** `chmod +x scripts/run_pipeline_daily.sh` no passo 4/6
  do `deploy.sh` (unit invoca sem prefixo `bash`; sem +x → 203/EXEC).
- ☑ **SELinux (Oracle Linux):** o systemd falhava ao executar o script com
  `status=203/EXEC Permission denied` mesmo com o bit +x — contexto
  `user_home_t` bloqueava. Corrigido com `chcon -t bin_t` no script.
  **Nota operacional:** reaplicar após re-sincronização do arquivo na VPS.
- ☑ **Permissões de dados:** `chmod -R a+rwx data/` — o container airflow
  (uid 50000) precisa escrever no DuckDB da Gold (dono `opc`, uid 1000).
- ☑ **Validação real de execução completa na VPS — CONCLUÍDA (25/08).**
  Critério de aceite atendido: timer `enabled`/`active (waiting)` (próximo
  disparo 03:00 America/Sao_Paulo) e execução via systemd com **SUCCESS**
  (run_id `4e52260e`, 1676s, log do `journalctl`). `pipeline_runs`
  populado: `GET /api/pipeline/status` → `{"total":3}` com a linha nova no
  topo (`4e52260e`, status `success`); `GET /api/agent/context` →
  `pipeline.run_id = 4e52260e` (antes `null`), dados novos na Gold
  (`total_gasto` 608.742.032 → 608.821.853, `num_transacoes` 490.602 →
  490.800, `total_registros` 3.649.994 → 3.650.273). Observação: durante o
  `dbt build` (leitor read_only + single-writer), `/api/pipeline/status`
  pode retornar `total:0` momentaneamente — não é inconsistência
  permanente, é timing do build.

### Gate 3 — Ruff estrito (dívida deferida na Sprint 8)

- ☑ Migração controlada: habilitados `I` (import ordering), `W292`
  (newline EOF), `UP017/UP035/UP037` (modernizações mecânicas seguras);
  auto-fix aplicado (113 correções). Deferidos para porta própria: `E501`
  (line-too-long — exigiria reformatação massiva) e `B904/B905`
  (semânticas, revisão manual).
- ☑ Validado (auditoria direta, `61c4c66`): `ruff check .` verde; suíte
  completa **374 passed, 93,53% cobertura** (medição limpa, `.coverage`
  removido antes da execução — substitui a leitura anterior de 93,59%/87%,
  ambas afetadas por cache de cobertura entre execuções).

### Gate 4 — Documentação

- ☑ `README.md` §II.6 (observabilidade detalhada — structlog, run_id,
  DQ report, pipeline_runs, alertas deferidos) e §III (explicação do case
  com números reais da validação E2E e dashboard).
- ☑ Guias de instalação, deploy e operação: `docs/guia_deploy_operacao.md`
  (Docker Compose, deploy VPS, execução diária ADR-034, operação) — somado
  ao `docs/guia_provisionamento_oci.md` já existente.
- ☑ Revisão do `docker-compose.yml`: healthcheck no `postgres` +
  `depends_on` condicional em webserver/scheduler. `.env.example` já
  documenta credenciais obrigatórias.

### Gate 5 — TLS (autenticação/TLS — dívida da Sprint 7, ADR-007)

- ☑ Nginx com HTTPS via Let's Encrypt/certbot. Domínio próprio
  (`observatorio-parlamentar.com.br`, Registro.br) com zona DNS própria
  (NS `e.sec.dns.br`/`f.sec.dns.br`), registro A raiz + `www` → VPS Oracle.
  Certificado emitido (CN=`observatorio-parlamentar.com.br`, SAN `www`,
  expira 18/11/2026), renovação automática via container `certbot`
  (`certbot renew` a cada 12h). Config Nginx com entrada seletiva
  (bootstrap :80/ACME vs. SSL :443) evita crash-loop sem certificado.
  **Verificado por auditoria externa direta** (fetch a
  `https://observatorio-parlamentar.com.br/` — HTTPS válido, sem redirect
  para HTTP, App Streamlit servido corretamente).

### Acompanhamento pós-fechamento (não bloqueante)

- ☑ **UX fix em produção — busca por ID cru em `08_ml.py`/`06_rede.py`:**
  reportado como bug (usuário precisava saber o `id_parlamentar` de cor;
  qualquer ID incorreto retornava "Parlamentar N não encontrado" sem
  caminho de descoberta). Ambas páginas substituídas pelo mesmo
  fluxo de busca por nome/UF/partido + `st.selectbox` já usado em
  `02_parlamentar.py`/`05_fornecedor.py` — sem endpoint novo
  (`client.listar_parlamentares` reaproveitado). Varredura confirmou que
  nenhuma outra página do dashboard usa `number_input` para ID.

- ☑ **Bugfix em produção — `KeyError: None` em `05_fornecedor.py`:**
  seletor de fornecedor (`st.selectbox(key="forn_sel")`) quebrava no
  primeiro render após uma busca, pois o reset
  `st.session_state["forn_sel"] = None` (padrão já usado com segurança em
  `02_parlamentar.py`) não tinha a guarda `if sel is None: return None`
  correspondente. Corrigido replicando a guarda de `02_parlamentar.py`.
  `03_partido.py`/`04_estado.py` auditados e não afetados (não usam esse
  padrão de reset). Ruff limpo.
- ☐ **Cobertura de regressão para páginas Streamlit:** o projeto não usa
  `streamlit.testing.AppTest` — `tests/dashboard/` cobre apenas
  `client.py`/`ui.py`. Três problemas de UX/bug consecutivos em produção
  (`02_parlamentar.py`/Decimal, `05_fornecedor.py`/seletor,
  `08_ml.py`+`06_rede.py`/busca por ID) só foram pegos por uso manual.
  Avaliar introduzir `AppTest` ao menos para o fluxo busca→seleção, hoje
  replicado em 4 páginas (02, 05, 06, 08) sem teste automatizado.
- ☑ **Documentação retroativa — CRLF/`.gitattributes` (commit
  `1b54475`):** fix já em produção (rebuild do nginx crashava com `exit
  127` por CRLF em `nginx/entrypoint.sh` originado de checkout Windows);
  faltava o registro em CHANGELOG.md referenciado pelo próprio
  `.gitattributes`. Adicionado retroativamente.
- ☑ **Bugfix em produção — Decimal serializado como string JSON:**
  `GastoItem.valor_liquido`/`valor_glosa` (`api/schemas/parlamentares.py`),
  `AnomaliaItem.valor_liquido` (`api/schemas/anomalias.py`) e
  `PerfilFornecedor.valor_liquido_total`/`ParlamentarFornecedor.total_gasto`
  (`api/schemas/fornecedores.py`) eram tipados como `Decimal` puro — o
  Pydantic v2 serializa `Decimal` para JSON como *string*
  (`"150.30"`, não `150.3`), contradizendo a intenção já documentada no
  docstring original do módulo. Reportado em produção via
  `dashboard/pages/02_parlamentar.py` (`ValueError: Unknown format code
  'f' for object of type 'str'` em `formatar_moeda`); auditoria confirmou
  que `05_fornecedor.py` e `07_anomalias.py` tinham o mesmo bug latente
  (só não reportado ainda) — `03_partido.py`/`04_estado.py` escaparam por
  já aplicarem `float(...)` defensivamente. Corrigido na raiz (API, não no
  dashboard): novo tipo `Moeda` em `api/schemas/_common.py`
  (`Annotated[Decimal, PlainSerializer(..., when_used="json")]`),
  aplicado nos 4 campos monetários acima — `Decimal` continua sendo o tipo
  interno (precisão preservada), mas o encoder JSON da API agora emite
  número. Validado contra os schemas reais (`model_dump_json()`) e suíte
  `tests/api/`/`tests/unit/` (63 passed, sem regressão). Não requereu novo
  ADR — corrige comportamento para bater com a intenção já registrada,
  não reabre nenhuma decisão arquitetural.
- ☐ **Higiene operacional:** ambiente HML derrubado em 25/08 (containers,
  rede e volumes `hml_*` removidos) para liberar recursos da VPS e eliminar
  ambiguidade de observação. HML nunca deve ficar residente por design
  (mesmo princípio do Gate 5); o `scripts/run_hml_e2e.sh` sobe/derruba sob
  demanda.
- ☐ **Observação de `/api/pipeline/status`:** durante o `dbt build`
  (single-writer do DuckDB + leitura `read_only` da API), o endpoint pode
  retornar `total:0` momentaneamente. Verificado por 4 camadas independentes
  (DuckDB ground truth, API interna, URL pública via nginx/TLS, fetch
  externo) — sempre converge para `total:3` após o build. Não é bug; se
  virar queixa de consumidor, considerar retry/read replica.

*Versão atual: 2.7 — **Sprint 9 FECHADA (DONE/QA APPROVED).** ADR-034 aceito.
Auditoria direta em `61c4c66` + fixes até `9ad47c2` confirma: **Gates 1–5
concluídos e comprovados** com evidência externa (CI real, Ruff estrito
93,53%/374 passed, README/guias completos, TLS ao vivo, execução diária via
systemd com SUCCESS em produção). **Gate 2 fechado em 25/08:** timer
`enabled`/`active (waiting)`, execução via systemd `SUCCESS` (run_id
`4e52260e`), `pipeline_runs` populado via MinIO/S3 (`GET /api/pipeline/status`
→ total 3; `GET /api/agent/context` → pipeline.run_id preenchido). Causas
raiz resolvidas: SELinux (`chcon -t bin_t`), permissões de dados (`chmod -R
a+rwx data/`), fix S3 (httpfs), robustez CGU vazia, ambiente HML portado.
ADRs 001-034.*

---

## Pós-Sprint 9 - Hardening de Segurança (25/08/2026)

Auditoria de segurança externa (nginx, Docker/compose, API, pseudonimização,
CI e histórico git via gitleaks — 123 commits, 0 vazamentos). Correções na
branch `fix/security-hardening`; rotação de segredos executada na VPS de HML
ANTES do código (console MinIO estava pública → credenciais tratadas como
comprometidas).

- ☑ **Rotação de segredos em HML:** MINIO_ROOT_PASSWORD, POSTGRES_PASSWORD,
  AIRFLOW_ADMIN_PASSWORD (43 chars urlsafe CSPRNG) e AIRFLOW_FERNET_KEY
  (validada com `cryptography`) — gerados na própria VPS, nunca impressos.
  E2E verde pós-rotação (backfill + incremental SUCCESS). CPF_HMAC_SECRET_KEY
  intocado (exige reprocesso da Silver); CGU_API_KEY é rotação externa.
- ☑ **Console MinIO fora do proxy público** (`nginx/default.conf`,
  `nginx/bootstrap.conf`) — bind 127.0.0.1 + SSH tunnel apenas.
- ☑ **Rate limit e headers no nginx:** limit_req 10r/s (burst 20) +
  limit_conn por IP; HSTS, nosniff, X-Frame-Options DENY, Referrer-Policy;
  proxy_read_timeout do WebSocket Streamlit 86400s→60s (ping nativo 30s).
- ☑ **Containers não-root** (api/dashboard, uid 10001) e
  `no-new-privileges:true` em todos os serviços do compose.
- ☑ **Volume da API read-only** (`./data:/app/data:ro`) — fronteira ADR-026
  também no mount.
- ☑ **Env mínimo por serviço:** api lê `.env.api`, dashboard lê
  `.env.dashboard` (templates commitados) — Streamlit não recebe mais chaves
  CGU/HMAC/Postgres/Airflow.
- ☑ **Admin Airflow sem senha em argv:** entrypoint oficial da imagem
  (`_AIRFLOW_DB_MIGRATE` + `_AIRFLOW_WWW_USER_CREATE`); senha somente por env;
  `AIRFLOW_ADMIN_EMAIL` configurável. (`airflow users password` não existe no
  2.9.x — resets manuais em HML usaram o FAB SecurityManager por stdin.)
- ☑ **API_DOCS_ENABLED:** `/docs`, `/redoc` e `/openapi.json` desligáveis em
  produção (default ligado preserva DX em dev/HML).
- ☑ **Fix overlay HML:** porta 18080 publicada em scheduler E webserver
  (conflito de bind quando ambos sobem) — removida do scheduler.
- ☑ **Rotação de segredos em PRD** (26/08): MINIO_ROOT_PASSWORD,
  POSTGRES_PASSWORD (`ALTER USER`), AIRFLOW_ADMIN_PASSWORD e
  AIRFLOW_FERNET_KEY renovados na VPS de produção; `.env` atualizado.
  Validado pós-rotação: console MinIO `curl IP:9001` → connection refused;
  API `{"status":"healthy"}`; webserver e scheduler do Airflow
  reconectados ao Postgres. **Nota técnica:** `docker restart` não
  recarrega variáveis de ambiente dos containers — foi necessário
  `--force-recreate` para os containers do Airflow assumirem as novas
  credenciais; registrar esse detalhe em runbook de rotação futura.
- ☐ Normalizar CPF antes do HMAC-SHA256 — fontes entregam formatos distintos
  (`123.456.789-09` vs `12345678909`) e a mesma pessoa gera digests diferentes;
  exige reprocesso Bronze→Gold com chave versionada.
- ☑ **Concluído (29/08):** Dependabot semanal para Actions + todas as actions
  pinadas por SHA (checkout v4.2.2, setup-python v5.6.0, gitleaks-action v3.0.0).
- ☐ Timeout explícito nos healthchecks de container (`urllib.urlopen` sem
  timeout pode travar a thread de healthcheck).
- ☐ Alinhar direção da janela `_truncar_validacao` com watermark vazio:
  Câmara usa os períodos MAIS RECENTES enquanto CGU/Senado varrem os PRIMEIROS
  (cartões 01-02/2013 ≈ 2600 páginas) — explica E2E HML ~50 min.
- ☑ Restringir SSH da VPS ao novo IP na Security List OCI (IP público mudou:
  x.x.x.x; antigo x.x.x.x em timeout). Concluído em 19/12/2026 pelo
  procedimento 'troca de IP de administração' do docs/guia_provisionamento_oci.md.
- ☑ **Excludes de artefatos dbt nos scripts de deploy** (25/08): rsync/tar
  não leem o `.gitignore` — `pipeline/gold/target|logs` agora excluídos
  explicitamente em `deploy.sh`/`deploy.ps1` (causa raiz do lixo carregado
  para a VPS no deploy do PRD).
- ☐ **Paths dbt fora do bind mount** (`DBT_TARGET_PATH`/`DBT_LOG_PATH`
  apontando para volume próprio): evita `chmod 777 target logs` e a
  necessidade de sudo sem TTY no deploy (apontado no PRD, 25/08).
  Observação: `dbt.log` NUNCA esteve versionado (`.gitignore` cobre
  `pipeline/gold/logs/`) — o arquivo na VPS era resíduo de rsync antigo.

---

## Sprint 10 — Despesas por Fornecedor, Análises Agregadas e Fix do Fluxo de ML (26/08/2026)

**Objetivo:** fechar o espelho fornecedor→parlamentar na API/dashboard,
adicionar landing institucional para a banca avaliadora, expor camada de
agregações para os novos gráficos, e corrigir bug crítico que zerava as
tabelas analíticas de ML em produção desde a Sprint 9.

- ☑ **Endpoint `GET /fornecedores/{cnpj_cpf_valor}/gastos`** — espelho de
  `listar_gastos` (parlamentar→fornecedor); filtro `?ano=`, paginação
  padrão 100 itens/página. Schemas `GastoFornecedorItem`/`GastosFornecedor`
  (`api/schemas/fornecedores.py`), usando `Moeda` (ADR — hotfix pós-Sprint 9).
- ☑ **Página 05 (fornecedor)** corrigida: consumia `/parlamentares` (sem
  dados); passou a consumir `/gastos`, derivando parlamentares por
  agregação. Filtros ano/mês e gráfico mensal replicados nas páginas
  02–05 (`dashboard/ui.py::filtro_periodo`/`grafico_mensal`).
- ☑ **Bug crítico corrigido — ondas de ML nunca executavam (ADR-035):**
  o DAG ia direto bronze→silver→gold(dbt); os pontos de entrada das
  cargas de ML nunca eram chamados, então `expense_outliers`,
  `network_nodes`, `network_edges`, `politician_similarity` e
  `risk_scores` nasciam vazios em toda execução — páginas de
  Anomalias/Rede/Risco zeradas em produção desde a Sprint 9. Corrigido
  com `gold_core → executar_analytics (pipeline/analytics_stage.py) →
  gold_analytics` + guardrail `alertar_analytics_vazio`. Backfill
  aplicado em produção: 2.418 outliers, 5.803 arestas, 432 risk_scores.
- ☑ **Landing institucional** (`site/index.html`) servida estaticamente
  pelo nginx em `/` (sem upstream, sem acesso a `/api/` — auditado);
  Streamlit movido para `/app/`. **Governança:** esta mudança de
  roteamento contradizia o texto literal do ADR-007/§5 sem ADR próprio —
  formalizada retroativamente como **ADR-036** e refletida em
  `PROJECT_CONTEXT.md §5` (Revisor Técnico, 26/08).
- ☑ **Endpoints de agregação** `GET /agregacoes/{por-uf|por-partido|
  top-parlamentares|no-tempo}` — GROUP BY sobre o Gold (fronteira
  ADR-026 preservada), schemas `extra="forbid"`.
- ☑ **Página "Análises"** (`11_analises.py`) — 4 gráficos Altair
  (gastos por UF, por partido, série mensal, top parlamentares).
- ☑ **Identidade visual do dashboard** (`.streamlit/config.toml` +
  `aplicar_identidade()`) — paleta compartilhada com a landing.
- ☑ Ruff limpo (`ruff check .` — All checks passed) e CI (Gitleaks +
  Ruff + pytest) verde no merge para `main`.

### Pendências abertas nesta sprint

- ☑ **BACKLOG não fechado no fluxo padrão:** as entregas acima foram
  registradas em CHANGELOG.md e no ADR-036, mas só reconciliadas aqui
  retroativamente por auditoria de Revisor Técnico — não no fim natural
  da sprint. Fechamento definitivo em `09cfb31` (remoção dos marcadores
  de conflito órfãos + §14 com branch `hml` formalizada). Lição
  permanente: reforçar o ciclo de Documentador (`sprint_rules`, passo 4)
  antes do merge, não depois.
- ☑ **§4 cita Streamlit Community Cloud:** confirmado com Carlos — o tier
  nunca foi usado; dashboard sempre rodou no Docker Compose da VPS Oracle.
  Corrigido em `2a6f8aa` (PROJECT_CONTEXT.md §4 + nota de reconciliação
  no ADR-007, ADR-036 formaliza a arquitetura real).
- ☑ Cobertura de testes validada localmente em 27/08 (Python 3.12 /
  Windows): **92.35% total, gate de 80% atingido — 398 passed** em
  1h48m. Zero falhas de rede (a máquina local acessa
  `extensions.duckdb.org` normalmente, ao contrário do sandbox de
  auditoria). 5 erros restantes, todos em `tests/pipeline/test_dag.py`
  (`sqlite3.OperationalError: unable to open database file` na metadata
  DB do Airflow) — atrito ambiental de Airflow em Windows (plataforma
  não suportada); o CI em `ubuntu-latest` é o gate autoritativo e lá
  esses testes passam.
- ☑ **Bypass de branch protection em `develop`:** push direto de
  `09cfb31` reportou `Bypassed rule violations`. Verificado via API do
  GitHub em 27/08: proteções **ativas** nas duas branches conforme
  ADR-037 (checks Gitleaks/Ruff/pytest strict, review ≥1, dismiss stale).
  O bypass ocorre só em `develop`, que tem `enforce_admins=false` por
  design (admin contorna com warning auditável); `main` tem
  `enforce_admins=true` (ninguém contorna, só PR). Configuração confere
   com o ADR — comportamento intencional, nenhuma ação necessária.

---

## Sprint 11 — Identidade Visual e Experiência Analítica — FECHADA

**Objetivo:** unificar a identidade visual do dashboard com a landing
(paleta navy/verde/dourado), eliminar gráficos default (`st.bar_chart`/
matplotlib sem tema) fora da página 11, tornar a página de rede
interativa, e absorver a dívida de `AppTest` registrada desde a
Sprint 9/10. Sem endpoints novos — `/agregacoes/*` (Sprint 10) já
sustenta os gráficos.

### Onda 0 — Decisão de stack de visualização

- ☑ **ADR-038** — Altair como padrão (rankings, séries, barras);
  Plotly como complemento cirúrgico restrito a grafo de rede (página 06)
  e radar (página 08); ECharts avaliado e descartado; matplotlib
  mantido apenas para exportação PDF de tabelas em `ui.py`.

### Onda 1 — Design system no Streamlit

- ☑ **`dashboard/theme.py`** — paleta como constantes únicas no lado
  Python (`theme.py`, consumido por `ui.py`/`charts.py`/páginas);
  `.streamlit/config.toml` e `site/index.html` permanecem literais por
  natureza estática. CSS ampliado (chrome, tabs, dataframes, expanders,
  inputs, sidebar navy).
- ☑ **`cabecalho_pagina()`** — componente editorial (kicker mono +
  título + lede) replicando o padrão da landing.

### Onda 2 — Biblioteca de gráficos tematizados

- ☑ **`dashboard/charts.py`** — builders compartilhados: `barras_ranking`,
  `serie_mensal`, `barras_vert`, `radar_risco`, `grafo_rede`.
- ☑ Dependência `plotly>=5.22.0` no extra `dashboard` do
  `pyproject.toml` (ADR-006 — nunca no Dockerfile).
- ☑ **Migração de 100% dos gráficos fora da paleta:**
  - `grafico_mensal()` em `ui.py` (páginas 02–05) → `barras_vert`
  - Dois `st.bar_chart` de `07_anomalias.py` → `barras_vert`
  - `st.bar_chart` de `06_rede.py` → `barras_ranking`
  - Radar de `08_ml.py` (matplotlib → Plotly `radar_risco`)
  - `11_analises.py` migra do Altair inline para `barras_ranking`/`serie_mensal`
- ☑ `matplotlib` restrito à exportação PDF de tabelas em `ui.py`
  (verificável via `git grep matplotlib` fora de `ui.py` = zero
  ocorrências em gráficos).

### Onda 3 — Página 06 Rede interativa

- ☑ Grafo com hover/zoom/pan via Plotly (`grafo_rede`), sobre
  NetworkX layout — sem recálculo por request, Gate 3 preservado.

### Onda 4 — Landing, qualidade e fechamento

- ☑ **Landing** — Panorama dinâmico via API (`/api/agregacoes/por-uf` e
  `/por-partido`) com fallback estático obrigatório e timeout 3s (ADR-039).
  Se o fetch falhar, o HTML estático permanece visível — nunca tela vazia.
- ☑ **AppTest** — smoke das 11 páginas + fluxo busca→seleção
  (02/05/06/08), 15 testes verdes (`tests/dashboard/test_apptest.py`).
- ☑ **Governança de fechamento** — BACKLOG, CHANGELOG e
  PROJECT_CONTEXT §4/§6/§13 sincronizados.
- ☑ **`deploy.yml`** — backup/restore de `data/silver` e `data/gold`
  antes do `git reset --hard` durante o deploy.
- ☑ **Fix airflow-scheduler** — extra `analytics` incluído no Dockerfile
  e volume `./analytics` montado no compose; corrige ausência de
  `scikit-learn`/`networkx` que impedia a execução das ondas de ML.

### Fora de escopo

Frontend dedicado fora do Streamlit; novos endpoints de API; dark mode;
autenticação/alertas (backlog pós-v1, §1.5).

### Critérios de aceite

- ☑ Zero `st.bar_chart`/`st.line_chart` default remanescente
- ☑ 100% dos gráficos estatísticos na paleta única (`charts.py`)
- ☑ `AppTest` verde nos fluxos críticos (02/05/06/08)
- ☑ Ruff limpo (`ruff check .`)
- ☑ Suíte completa verde, cobertura ≥ 80% (gate `fail_under`,
  Sprint 8) — 92.35% confirmado (398 passed)
- ☑ Documentos de fechamento sincronizados (CHANGELOG, BACKLOG,
  PROJECT_CONTEXT §4/§6/§13)

**Branch:** `sprint/11-identidade-visual` (§14) → `develop` → `hml` →
`main`

---

## Sprint 14 — Separação de Schemas Silver/Gold (31/08/2026) — FECHADA

**Objetivo:** eliminar a colocalização de Silver e Gold no schema
`main` do DuckDB, adotando schemas próprios (`silver`, `gold`) no
mesmo arquivo físico, conforme ADR-042 — alinhando ao padrão de
mercado e à consistência já existente com `ml_staging` (ADR-026).

### Onda 1 — Schemas físicos e migração da Silver

☑ `CREATE SCHEMA IF NOT EXISTS silver` e `CREATE SCHEMA IF NOT EXISTS
  gold` no arquivo `data/silver/observatorio.duckdb`.
☑ `pipeline/silver.py`: qualificar toda criação/escrita de tabela
  com `silver.` (DDL explícito e caminho de migração de schema
  legado, ambos já existentes no módulo).
☑ Backup do arquivo `.duckdb` antes de qualquer DDL destrutivo.
☑ Script de migração one-shot: mover tabelas `main.silver_*` para
  `silver.silver_*` (ex: `CREATE TABLE silver.silver_despesa AS
  SELECT * FROM main.silver_despesa; DROP TABLE main.silver_despesa;`).
  **Silver exige migração manual** — reconstrução do zero seria cara
  (rate limit CGU 400 req/min, histórico desde 2015).
☑ Validação pós-migração: contagem de linhas por tabela antes vs.
  depois (zero perda de dado é critério de aceite).

### Onda 2 — Config do dbt (Gold)

☑ `pipeline/gold/dbt_project.yml`: `+schema: gold` nos model groups
  (dimensions, facts, analytics, control, emenda, despesa, cartao).
☑ Macro `generate_schema_name` customizada — evitar que o dbt
  concatene `<schema_do_profile>_gold` em vez de só `gold`.
☑ `sources.yml`: atualizar source `silver` de `schema: main` para
  `schema: silver`.

### Onda 3 — Reconstrução da Gold via dbt

☑ `dbt build --full-refresh` — reconstrói `gold.*` do zero a partir
  da Silver já migrada (sem script manual de migração). Gold é
  inteiramente derivada via CTAS, inclusive `control`
  (`+materialized: incremental` suporta `--full-refresh`).
☑ Validação: contagem de linhas por tabela Gold pós-rebuild.

### Onda 4 — API / queries de leitura

☑ `api/repo.py` e módulos relacionados: qualificar queries de
  leitura com `gold.` (e `ml_staging.` onde aplicável).
☑ Auditar se algum endpoint acessa `silver.*` diretamente — se sim,
  decidir se isso é intencional ou débito a corrigir.

### Onda 5 — Testes e documentação

☑ Atualizar testes (`AppTest`, `tests/integration/`) que hoje
  assumem nome de tabela sem schema qualificado.
☑ Atualizar `PROJECT_CONTEXT.md` §5, §6 e §7 para refletir os
  schemas reais (`silver.*`, `gold.*`, `ml_staging.*`).
☑ Atualizar `data_dictionary.md` com o schema de cada tabela.

### Critérios de aceite

☑ `SHOW ALL TABLES;` mostra tabelas separadas em `silver`, `gold` e
  `ml_staging` — nenhuma tabela de negócio remanescente em `main`
  (exceção deliberada: `data_quality_report`, controle vivo).
☑ Contagem de linhas idêntica pré/pós-migração em todas as tabelas
  Silver; Gold reconstruída com mesmo volume pré-schema-change.
☑ API e dashboard funcionando normalmente após a migração (nenhuma
  quebra silenciosa de query sem schema).
☑ Testes passando (baseline: 145 testes da Sprint 13 — 82 API + 63
  dashboard; resultado real: 81/82 API, 1 falha pré-existente e
  não relacionada — `test_docs_habilitado_por_padrao`).

**Branch:** `sprint/14-schema-silver-gold` → `develop` → PR #44 →
`main` (squash merge, commit `4f4e19b`).

---

## Sprint 15 — Backfill Real de Partido (Câmara) via SOAP (em andamento)

**Objetivo:** eliminar a quarentena estrutural de despesas da Câmara
causada por janela SCD2 incompleta em `dim_parlamentar` (ADR-043) —
337 deputados com histórico de partido incompleto, 833.401 despesas
(58,6% do total Câmara) atualmente invisíveis para a API.

### Onda 0 — Merge do backfill Senado (pré-requisito)

☑ Merge PR #46 (`fix/senado-foto-backfill-scd2`, commit `a74dc49`)
  — resolve `gold.desp_parlamento` Senado = 0 (backfill sintético
  com `partido_uf_aproximado=true`). ADR retroativo pendente
  (padrão ADR-002/003/004).

### Onda 1 — Extração SOAP (novo módulo)

☑ ADR-043 formalizado em `ADR.md` (texto aprovado, inserido nesta
  sessão — Status: Proposto).
☑ Cliente SOAP isolado (`pipeline/camara/soap_extract.py`) —
  parsing manual de XML via `httpx`+`lxml`, sem propagar a
  dependência pro resto do pipeline (ADR-043, item 1).
☑ Função para consultar `ObterDetalhesDeputado?ideCadastro=X&
  numLegislatura=Y` para as legislaturas 54, 55, 56, 57, por
  deputado.
☑ Parse de `filiacoesPartidarias`, extraindo `siglaPartido` +
  `dataFiliacaoPartidoPosterior` (timestamp exato).
☑ Schema Pydantic pro registro de filiação (`CamaraFiliacaoPartidaria`)
  em `pipeline/camara/schemas.py`.
☑ Retry/rate limiting consistente com o padrão `tenacity` já usado
  no resto do `pipeline/camara/`.
☑ Cache persistente (Parquet) em `bronze/camara/filiacoes/`
  — idempotência na camada de extração, não só na de carga.

### Onda 2 — Backfill real no Silver

☑ Escopo: rodar para **todo deputado presente em despesas**, não só
  os 337 já identificados — evita reabrir o mesmo buraco pra
  deputados que troquem de partido depois de hoje.
☑ Merge das filiações das 4 legislaturas por deputado numa timeline
  SCD2 ordenada (`dataFiliacaoPartidoPosterior` vira `effective_date`
  de cada versão).
☑ `partido_uf_aproximado = false` em todas as linhas geradas por
  esse backfill (dado real, ADR-043 item 3).
☑ Dedup/idempotência: rodar duas vezes não duplica linhas (mesmo
  padrão de chave usado no backfill do Senado).
☑ Garantir que a versão "atual" vinda do REST (`ultimoStatus`) não
  duplica com a versão SOAP equivalente ao mesmo intervalo.

### Onda 3 — dbt / Gold

☑ Validar que `dim_parlamentar.sql` (com a lógica `lag()` já
  ajustada pro Senado) lida corretamente com múltiplas versões de
  Câmara vindas do backfill, sem disparar versão nova por causa do
  `partido_uf_aproximado` (mesma regra já aplicada ao Senado).
  Validação: `partido_uf_aproximado` NÃO está na detecção de
  boundary (5 colunas: nome, sigla_partido, sigla_uf,
  situacao_normalizada, url_foto) — é flag de auditoria, não
  atributo rastreado (dim_parlamentar.sql:102-103).
☑ `dbt build --full-refresh` reconstrói `gold.dim_parlamentar` e
  `gold.desp_parlamento` com a cobertura nova.

### Onda 4 — Testes

☑ Testes unitários do parser SOAP/XML (mock de resposta) —
  `tests/pipeline/test_soap_extract.py` (TestParseFiliacoes,
  TestExtrairFiliacoesDeputado, TestSalvarCacheFiliacoes).
☑ Teste: deputado com múltiplas trocas de partido gera múltiplas
  versões SCD2 corretas — `test_backfill_camara_scd2.py`.
☑ Teste de dedup/idempotência (mesmo padrão da Sprint 14) —
  dedup por (id_deputado, sigla_partido, data_filiacao) +
  re-run seguro em carregar_silver_parlamentar.
☑ Teste de classificação: despesa antiga com partido diferente do
  atual casa corretamente no `desp_parlamento_classificacao.sql` —
  TestClassificacaoComBackfill (dbt build + assert).
☑ Teste de integração: `fact_despesa` sem quarentena residual por
  essa causa específica (validação manual em produção, não
  automatizado).

### Onda 5 — Rebuild e validação em produção

☑ Backup do arquivo real antes de qualquer DDL.
☑ Re-run Silver (`carregar_silver_parlamentar`, Câmara).
☑ `dbt build --full-refresh` (Gold).
☑ Validar: quarentena da Câmara cai de 833.401 para ~0 (residual
  esperado, se houver, deve ter motivo diferente e documentado —
  não reaproveitar "58,6%" como número aceitável).
☑ Validar API: `/api/parlamentares/{id}/gastos` mostra despesas
  históricas mesmo para deputados que trocaram de partido.

### Critérios de aceite

☑ Quarentena de despesas da Câmara por causa de janela SCD2
  incompleta cai a zero (ou residual documentado com causa distinta).
☑ 100% das linhas de backfill da Câmara com
  `partido_uf_aproximado = false`.
☑ Testes passando, suite completa sem regressão nos números já
  auditados nesta sessão (594/1.251 deputados, contagens de
  `dim_parlamentar`, `fact_despesa`, etc.).
☑ Zero perda de dado — mesma disciplina de contagem pré/pós
  aplicada em todas as Ondas da Sprint 14.

### Residual documentado (quarentena 585.219 linhas — ACEITO)

**Decisão:** 41,2% de quarentena residual é aceitável para fechar
Sprint 15. Não aplicar fallback sintético (`partido_uf_aproximado=true`)
por ora.

**Motivo:** Endpoint SOAP `ObterDetalhesDeputado` não retorna filiações
para 219 deputados (43% do total). Esses deputados têm apenas a versão
"current" do REST API (2023+), então despesas anteriores a 2023 vão
para quarentena com motivo `parlamentar_fora_cobertura`.

**Números:**
- Total deputados em despesas: 513
- Deputados com filiação SOAP: 294 (57%)
- Deputados SEM filiação SOAP: 219 (43%)
- Quarentena Camera: 585.219 (redução de 29.8% sobre 833.401)
- Quarentena restante: 100% é `parlamentar_fora_cobertura`

**Causa:** SOAP retorna vazio para legislaturas 52-53, e muitos
deputados não têm filiação registrada nas legislaturas 54-57.

**Impacto:** Despesas de 2015-2022 para deputados sem filiação SOAP
ficam invisíveis na API. Dados de 2023+ estão completos.

**Pendência Sprint 16 (candidata):** aplicar fallback sintético
(`partido_uf_aproximado=true`) para os 219 deputados sem filiação
SOAP, similar ao padrão do Senado.

**Branch:** `sprint/15-backfill-camara-soap` → `main` (via PR, mesmo
padrão da Sprint 14).

### 🔴 Reabertura formal — Onda 0 Senado (bug desde PR #46)

**Bug:** `_gerar_backfill_scd2` em `pipeline/senado/transform.py:180`
comparava `nome` (camel case do Bronze: `"Astronauta Marcos Pontes"`)
com `nome_parlamentar` (MAIÚSCULAS do `silver_despesa`: `"ASTRONAUTA
MARCOS PONTES"`). A comparação `== nome` nunca retornava True → 0
backfill rows geradas desde o PR #46.

**Impacto:** PR #46 (Sprint 14/Onda 0) nunca funcionou em produção.
O "residual Senado" era **100%**, não parcial. Todos os 249.315
registros de despesa do Senado estavam em quarentena.

**Correção:** Adicionado `.upper()` na comparação (PR #48,
branch `fix/senado-backfill-case-mismatch`).

**Resultado pós-fix:**
- `dim_parlamentar` senado: 81 (janela corrige de 2026-08-30 para
  data real da primeira despesa)
- `desp_parlamento` senado: 129.281 (antes: 0)
- Cobertura total Senado: 51.9% (129.281/249.315)
- Marcos Pontes: 1.278 despesas (antes: 0)

**Teste de regressão:** `test_backfill_scd2_case_mismatch_entre_bronze_
e_despesas` adicionado ao suite (22/22 passando).

**Nota:** O PR #46 foi marcado como "resolvido" no fechamento da
Sprint 14. Este item reabre formalmente a Onda 0 Senado como pendente
de correção, com o fix já implementado no PR #48.

**Residual pós-fix (120.034 linhas — 48,1% do Senado — ACEITO):**

**Causa:** A REST API do Senado (`GET /senador/lista/atual.json`)
retorna apenas senadores em exercício (81). Senadores aposentados/
fora do mandato (162 nomes distintos com despesas) não têm dados
Bronze, então o backfill não cria versões para eles. O Gold classifica
essas despesas como `parlamentar_nao_resolvido`.

**Números:**
- Total despesas Senado: 249.315
- Resolvidas (desp_parlamento): 129.281 (51,9%)
- Quarentena: 120.034 (48,1%)
  - `parlamentar_nao_resolvido`: 119.008 (senadores fora do mandato)
  - `parlamentar_fora_cobertura`: 956 (despesas antes de 2015-02-01)
  - `data_nao_resolvida`: 70 (data nula)

**Impacto:** Despesas de senadores aposentados desde 2015 ficam
invisíveis na API. Dados dos 81 senadores atuais estão completos.

**Pendência Sprint 16 (candidata):** obter lista histórica de
senadores (ex: `GET /senador/lista/atual.json` não basta; talvez
`/senador/lista/legislatura/{id}.json`) para criar backfill de
senadores fora do mandato.

---

## Sprint 13 — Hardening CI, urlFoto e Fotos do Dashboard (30/08/2026)

**Objetivo:** fortalecimento do CI/CD, conclusão do pipeline de urlFoto
(Bronze→Silver→Gold→API), exibição de fotos dos parlamentares no dashboard
e correção de bugs de UX acumulados desde a Sprint 11.

### Onda 1 — Hardening CI/CD

- ☑ **Gitleaks v3.0.0** (substitui v2) — SHA-pinned em `ci.yml`.
- ☑ **Dependabot semanal** (`.github/dependabot.yml`) — monitoramento
  automático de Actions do GitHub.
- ☑ **Actions pinadas por SHA** em `ci.yml`: `checkout@v4.2.2`,
  `setup-python@v5.6.0`, `gitleaks-action@v3.0.0`.

### Onda 2 — Pipeline urlFoto

- ☑ **Bronze**: `CamaraBronzeDeputado.url_foto` + extração em
  `_construir_deputado()` em `pipeline/camara/extract.py`.
- ☑ **Silver**: `url_foto` adicionada a `COLUNAS_SILVER_PARLAMENTAR`
  + DDL em `schema.sql` + transform em `pipeline/silver.py`.
- ☑ **Gold**: `url_foto` em `dim_parlamentar.sql` (todas as CTEs Câmara).
- ☑ **API**: `url_foto` em `PerfilParlamentar`, `ParlamentarResumo`,
  `AgentParlamentar` (`api/schemas/`).
- ☑ **Resultado**: 513/513 Câmara com URL, 81/81 Senado NULL
  (API Senado não fornece url_foto — comportamento esperado).
- ☑ **Fix Senado transform**: `url_foto=None` em
  `construir_silver_parlamentar()` para prevenir `KeyError` no Silver.

### Onda 3 — Correções de UX

- ☑ **"Voltar ao Início"**: `href="/app/"` → `href="/"` em
  `botao_voltar()` em `ui.py`.
- ☑ **`Field` import** faltando em `api/schemas/agent.py`.

### Onda 4 — Fotos no Dashboard

- ☑ **`avatar_parlamentar()`** em `ui.py`: componente reutilizável de
  foto circular com fallback SVG silhouette cinza (`_SILHOUETTE_URI`).
- ☑ **CSS `.op-avatar` / `.op-avatar-sm`** em `theme.py`: borda circular
  2px sólida, border-radius 50%.
- ☑ **Foto do parlamentar** nas páginas 02 (perfil), 08 (ML/risco),
  12 (batalha).

### Correções de código (pré-existente)

- ☑ **I001** em `api/repo.py` — import ordering corrigido.
- ☑ **F401** em `12_batalha.py` — imports não utilizados removidos.
- ☑ **F401** em `test_comparacao.py` — import não utilizado removido.

### Documentação

- ☑ Extra `dev-dashboard` em `pyproject.toml` para testes de UI local.
- ☑ `config/pipeline.yaml`: `validacao.habilitado` temporariamente
  `true` (histórico Bronze completo causa OOM; a ser revertido com
  otimização de memória).

### Critérios de aceite

- ☑ CI pinado por SHA, Gitleaks v3, Dependabot semanal
- ☑ Pipeline urlFoto completo: Bronze→Silver→Gold→API
- ☑ Fotos visíveis nas páginas 02, 08 e 12
- ☑ Botão "Voltar ao Início" funciona em todas as páginas
- ☑ 145 testes passando (82 API + 63 dashboard)
- ☑ Branch: `sprint/13-hardening` + `feature/sprint-13-fotos` →
  `develop` → `hml` → `main`
- ☑ Commits: `51d39a5`, `f036660`, `989affa`, `a9f810c`, `2755a4d`,
  `6a5083b`

---

## Sprint 12 — Batalha Parlamentar, Contador de Visitas e Congresso (29/08/2026)

**Objetivo:** feature de comparativo entre parlamentares (estilo
"tudocelular compare"), contador global de visitas real via backend,
melhoria da representação CSS do Congresso Nacional e botão de retorno
à página principal em todas as abas do dashboard.

### Onda 1 — Botão "Voltar ao Início"

- ☑ Nova função `botao_voltar()` em `dashboard/ui.py` — link
  `← Voltar ao Início` no topo de cada página (02–11).
- ☑ Adicionado em todas as 10 páginas do dashboard (02–11).

### Onda 2 — Contador global de visitas

- ☑ **ADR-040** — Contador global via backend (DuckDB dedicado
  `data/analytics/visitas.duckdb`), separado do Gold read-only
  (ADR-026). Decisão: persistência real em vez de localStorage
  puro para fidelidade de audiência.
- ☑ Schema `api/schemas/contador.py` — `ContadorVisitas`
  (`total_hoje`, `total_geral`).
- ☑ Router `api/routers/contador.py` — `GET /contador/visitas`
  com incremento idempotente (UPSERT por data).
- ☑ Repo `api/repo.py` — `incrementar_visitas()` com DuckDB
  dedicado, criação automática da tabela `analytics.visitas`.
- ☑ Frontend `site/index.html` — fetch do endpoint com
  deduplicação por sessão (`localStorage` flag diária) e
  fallback silencioso se API indisponível.
- ☑ Contador visível no footer da landing page.

### Onda 3 — Melhoria CSS do Congresso Nacional

- ☑ Adicionadas duas cúpulas laterais (Senado/Câmara) via
  `.dome-side-left`/`.dome-side-right`.
- ☑ 6 colunas verticais representando a arquitetura do prédio.
- ☑ Bandeira com detalhe dourado (cores da bandeira brasileira).
- ☑ Label atualizado para "CONGRESSO NACIONAL · BRASÍLIA, DF".

### Onda 4 — Batalha Parlamentar (Página 12)

- ☑ **ADR-041** — Comparabilidade de período: cálculo de
  interseção temporal (`dashboard/comparacao.py`) com disclaimer
  quando cobertura < 75%. Duas visões: "total do mandato" e
  "médias contextualizadas".
- ☑ Módulo `dashboard/comparacao.py` — `calcular_sobreposicao()`
  com `SobreposicaoPeriodo` (dataclass).
- ☑ `dashboard/pages/12_batalha.py` — página completa:
  - Dois seletores de parlamentar lado a lado
  - Perfil resumido de cada um
  - Métricas comparativas (total gasto, transações, fornecedores, HHI)
  - Radar de risco duplo sobreposto (5 scores, ADR-029/038)
  - Risk Index comparativo (barras de progresso)
  - Anomalias lado a lado
  - Top 5 fornecedores lado a lado
  - Disclaimer de período quando aplicável

### Documentação

- ☑ README.md atualizado: 11 páginas no dashboard, novo endpoint
  `/contador/visitas`.
- ☑ BACKLOG.md — Sprint 12 documentada.

### Itens registrados (fora de escopo desta sprint)

- ☑ **Concluído (29/08):** urlFoto pipeline completo (Bronze→Silver→Gold→API).
  Câmara: 513/513 com URL. Senado: 81/81 NULL (API não fornece). PR #36.

### Débito técnico identificado (pré-existente, não-Sprint 12)

- ✅ **`_tratar_erro_gold` NameError em `api/repo.py:106`** —
  Decorator referenciado antes da definição (linha 106 vs 136).
  Em produção isso significa que exceções do Gold explodem em
  `NameError` em vez de serem capturadas pelo handler. Pode causar
  500s silenciosos em endpoints que usam Gold. **Prioridade: alta.**
  Correção: mover a definição de `_tratar_erro_gold` para antes
  do primeiro uso, ou reorganizar a ordem das funções no módulo.
  **Corrigido na Sprint 12** (commit `0f06e7a`).

- ☑ **Concluído (29/08):** Extra `.[dev-dashboard]` criado em `pyproject.toml`,
  `api/Dockerfile` usa `.[dev-dashboard]` no stage dev. Testes de dashboard
  rodam no container `api-test` com 63 testes passando.

### Critérios de aceite

- ☑ Batalha: dois parlamentares comparados lado a lado com radar
  duplo, disclaimer de período quando aplicável
- ☑ Botão voltar presente em todas as páginas 02–11
- ☑ Congresso mais reconhecível com duas cúpulas e colunas
- ☑ Contador de visitas global, persistido em DuckDB dedicado,
  com deduplicação por sessão no frontend
- ☑ README atualizado
- ☑ Syntax check limpo (todos os arquivos parseiam sem erro)

**Branch:** `sprint/12-batalha-contador` → `develop` → `hml` → `main`

---

## Sprint 16 — Cobertura Histórica de Parlamentares (Câmara + Senado) — FECHADA

**Objetivo:** Buscar dados de parlamentares por legislatura (não
apenas "atual") para eliminar os residuals de quarentena:
- Câmara: 219 deputados sem cobertura SCD2 histórica (têm despesas,
  mas partido/UF pré-2023 ausente no `dim_parlamentar`)
- Senado: 120.034 despesas (48,1%) em quarentena — 162 senadores
  fora do mandato atual absent from `dim_parlamentar`

**Causa raiz:** Ambos os extractors buscam apenas o endpoint "atual"
da API REST (`/deputados` e `/senador/lista/atual.json`). Os
endpoints históricos existem e foram validados:
- Câmara: `GET /deputados?idLegislatura={N}` (54-57)
- Senado: `GET /senador/lista/legislatura/{N}.json` (54-57)

**Numeração de legislatura:** Confirmada idêntica entre Câmara e
Senado (54-57). A API do Senado tem estrutura diferente (`Mandatos`
plural, UF dentro do mandato, não no top-level).

### Onda 1 — Extrator Câmara: iteração por legislatura

**Arquivo:** `pipeline/camara/extract.py`
**Função:** `_listar_deputados()` (linha 45)

**Mudança:** Adicionar parâmetro `idLegislatura` ao request
`GET /deputados`, iterando sobre legislaturas 54-57 (mesmo range
do `LEGISLATURAS` em `parlamento.py`).

**Especificação:**
- Parâmetro da API: `idLegislatura={N}` (aceita lista? testar)
- Se não aceitar lista: iterar 4 vezes, deduplicar por `id`
- Manter fallback: sem `idLegislatura` = legislatura atual
- `extract_despesas()` e `extract_deputados()` usam `_listar_deputados()`
  — mudança propaga automaticamente

**Validação:**
- Query: `SELECT COUNT(DISTINCT id_parlamentar) FROM silver.silver_parlamentar WHERE fonte='camara'`
- Esperado: >513 (atual) → ~1500+ (com históricos)

### Onda 2 — Extrator Senado: busca por legislatura

**Arquivo:** `pipeline/senado/extract.py`
**Função:** `extract_senadores()` (linha 185) + nova `_listar_senadores_por_legislatura()`

**Mudança:** Criar nova função que chama
`GET /senador/lista/legislatura/{N}.json` para legislaturas 54-57.

**Especificação:**
- Endpoint: `/senador/lista/legislatura/{N}.json`
- Key de resposta: `ListaParlamentarLegislatura` (não `ListaParlamentarEmExercicio`)
- `Mandatos` é lista (plural), UF dentro de `Mandato.UfParlamentar`
- `IdentificacaoParlamentar` NÃO tem `UfParlamentar` no top-level
- Adaptar `_construir_senador()` para ler UF de `Mandato`
- Deduplicar por `CodigoParlamentar` (senador pode aparecer em
  múltiplas legislaturas)

**Validação:**
- Query: `SELECT COUNT(DISTINCT id_parlamentar) FROM silver.silver_parlamentar WHERE fonte='senado'`
- Esperado: >81 (atual) → ~300+ (com históricos)

### Onda 3 — Reprocessar Bronze completo ⚠️ OBRIGATÓRIO

**Motivo:** Lição da Sprint 15 (ver "Lições Aprendidas"). As
mudanças nas Ondas 1 e 2 alteram o comportamento dos extractors
(são novas chamadas à API), então o Bronze precisa ser re-escrito
com os novos dados.

**Procedimento:**
1. Backup DuckDB
2. Limpar Parquet Bronze antigo (Câmara e Senado) do MinIO
3. Rodar extract para Câmara (agora com legislaturas 54-57)
4. Rodar extract para Senado (agora com legislaturas 54-57)
5. Rodar Silver para ambas as fontes
6. Rodar `dbt build --target prod` para Gold
7. Validar: query antes/depois para contagem de parlamentares

**Checklist (da lição):**
- [x] Verificar se Bronze novo tem colunas/linhas esperadas
- [x] Limpar Bronze antigo para evitar duplicatas
- [x] Rodar Silver + Gold
- [x] Validar com query

### Onda 4 — Validação e teste

**Cenários de teste:**
1. Deputado histórico (ex:陈某 que serviu na 55a mas não na 57a)
   deve aparecer em `dim_parlamentar` com `is_current=false`
2. Senador aposentado (ex: ceux com despesas pré-2023) deve ter
   `url_foto`, partido e UF preenchidos
3. Senador atual não deve ter duplicatas (mesmo ID, múltiplas
   legislaturas = uma única versão SCD2 com janela correta)
4. Quarentena de `parlamentar_nao_resolvido` deve diminuir
   significativamente (Câmara: 219 → ~0; Senado: 119.008 → ~0)
5. Testes existentes continuam passando (22/24, exceto
   `fk_orfas_threshold_pct` pré-existente)

**Métricas de sucesso:**
- Câmara: 0 deputados em quarentena `parlamentar_nao_resolvido`
- Senado: quarentena `parlamentar_nao_resolvido` <5% (restante
  são nomes sem match na API histórica)
- Cobertura total: >90% (antes: 57,8%)

**Branch:** `sprint/16-cobertura-historica` → `main` (via PR #51)

**Notas:**
- Legislaturas 54-57 (2011-2027) cobrem todo o período CEAPS
  (2015+). Não precisa ir além de 54.
- A API da Câmara aceita `idLegislatura` como filtro direto. A do
  Senado usa path parameter (`/legislatura/{N}.json`).
- Não mexe em despesas (já funciona por `id_legislatura` no
  endpoint de despesas da Câmara, e por CSV no Senado).

**Resultado:**
- Câmara: 513 → 1.461 deputados (+184%)
- Senado: 81 → 549 senadores (+578%)
- Cobertura: 57,8% → 60,4% (+111.016 despesas resolvidas)
- Residual `parlamentar_nao_resolvido`: 119.008 (senadores pré-2011,
  legislatura <54, fora do escopo)
- ADR-044 aceito e implementado

---

## Sprint 17 — Redesign Mobile do Site Institucional

**Objetivo:** Resolver a ausência de navegação mobile no site
institucional (nav ul{display:none} sem substituto abaixo de 850px) e
aplicar microinterações de refinamento (hover, focus, transition)
identificadas em revisão de UX. Ver ADR-045.

**Causa raiz:** site/index.html esconde nav ul completamente no
breakpoint ≤850px, sem hambúrguer ou qualquer outro acesso aos links.
Primeiro JavaScript introduzido no site, até então 100% estático.

### Onda 17.1 — ADR de arquitetura do menu mobile

**Entregável:** ADR-045 aprovado (JS vanilla + overlay fullscreen)
antes de iniciar implementação.

- ☑ ADR-045 commitado em ADR.md
- ☑ Confirmar numeração real via git clone antes do commit

### Onda 17.2 — Implementação do menu mobile + acessibilidade

**Arquivo:** site/index.html (CSS + JS inline ou <script> próprio)

- ☑ Botão hambúrguer visível apenas em @media(max-width:850px)
- ☑ aria-label e aria-expanded dinâmicos no botão
- ☑ Painel overlay fullscreen (background: var(--green)), replica
  os links do <nav> desktop (Dados, Metodologia, O que investigamos)
  + CTA Dashboard
- ☑ Fechamento por tecla Esc
- ☑ Fechamento ao clicar em um link
- ☑ Foco movido para o primeiro link ao abrir; foco preso enquanto
  aberto
- ☐ Teste manual de navegação por teclado (Tab, Esc)

### Onda 17.3 — Microinterações

**Status:** SUPERSEDED pelo rebuild da Sprint 18 (ADR-046) — o CSS
novo já incorpora os estados de hover/focus/transition do modelo.

### Onda 17.4 — Refino .sources e touch targets mobile

**Status:** SUPERSEDED pelo rebuild da Sprint 18 (ADR-046) — layout
mobile redefinido pelo modelo; touch targets do menu (44×44px)
entregues na Onda 17.2.

### Onda 17.5 — Revisão técnica e fechamento

- ☑ Revisão técnica (Revisor Técnico)
- ☑ ADR.md, BACKLOG.md, CHANGELOG.md sincronizados
- ☑ PROJECT_CONTEXT.md atualizado se houver mudança estrutural

**Branch:** sprint/17-mobile-redesign → main (via PR #57)

**Resultado Sprint 17:** ADR-045 aceito e menu mobile acessível
entregue (Ondas 17.1–17.2). Ondas 17.3–17.4 superseded pelo rebuild
v3 da Sprint 18. Sprint FECHADA em 2026-09-05.

---

## Sprint 18 — Homepage v3 com Dados Vivos

**Objetivo:** Rebuild da inicial seguindo o modelo de referência,
com zero números estáticos — tudo via API. Ver ADR-046.

**Causa raiz:** modelo 100% estático (números fixos); produto exige
inicial sem informação estática.

### Onda 18.1 — ADR + assets

**Entregável:** ADR-046 aprovado; hero.jpg extraído para site/

- ☑ ADR-046 commitado em ADR.md
- ☑ Foto do hero extraída para site/hero.jpg (122KB, 1036×710)

### Onda 18.2 — Rebuild da página com dados vivos

**Arquivo:** site/index.html (+ site/hero.jpg)

- ☑ Estrutura do modelo (hero, métricas, panorama, rankings,
  metodologia, perguntas, footer) com paleta/tipografia v3
- ☑ Métricas via API (despesas, valor, critérios, dimensões,
  última atualização) com fallback "—"
- ☑ Rankings UF/partido via API (top 5)
- ☑ Menu mobile da 17.2 adaptado ao nav v3 (links do dashboard)

**Nota:** o CSS v3 usa breakpoint mobile em 800px (herdado do
modelo), não os 850px do CSS antigo referenciados no ADR-045 —
o toggle/overlay seguem os 800px do layout vigente.

### Onda 18.3 — Revisão técnica e fechamento

- ☑ Revisão técnica (Revisor Técnico)
- ☑ Teste manual desktop + mobile ≤800px + teclado (mock Chromium
  390×844 touch: 20 checks verdes, screenshots revisados)
- ☑ ADR.md, BACKLOG.md, CHANGELOG.md sincronizados

**Branch:** sprint/18-fechamento → main (via PR)

**Resultado Sprint 18:** homepage v3 com dados 100% vivos entregue
(Ondas 18.1–18.3). Sprint FECHADA em 2026-09-05.

---

## Lições Aprendidas

### ⚠️ Lição: Schema Bronze exige re-extração manual explícita (04/09/2026)

**Contexto:** O PR #46 adicionou o campo `url_foto` ao schema Pydantic
`SenadoBronzeParlamentar` (02/09), mas o Parquet Bronze já existia
escrito em 30/08 — sem a coluna. O pipeline scheduled não re-extrai
dados que já existem (só busca incrementos), então o Bronze antigo
persistiu sem `url_foto` por 5 dias, afetando **todos os 81
senadores** (avatar quebrado no dashboard).

**Regra:** Quando um PR adiciona campo novo a um extractor Bronze já
em produção, **a re-extração manual do Bronze é obrigatória** antes
do merge ou imediatamente após. O DAG scheduled não faz isso
sozinho.

**Checklist para PRs que mexem em extractor Bronze:**
1. Verificar se o campo novo já existe no Parquet Bronze atual
2. Se não existir: re-extrair antes de merge (ou documentar como
   item de operação pós-merge)
3. Rodar Silver + Gold para propagar
4. Validar com query antes/depois

**Caso relacionado:** Sprint 15, fix `url_foto` — re-extração
manual via MinIO (`parlamento/senado/2026-09-04.parquet`),
limpeza de rows antigas no Silver, dbt build `dim_parlamentar`.

---

## Sprint 19 — QA Dashboard + Site (lista do usuário, 05/09/2026)

**Objetivo:** Corrigir os 13 itens reportados em QA manual (Partido/
Estado 500, ML TypeError, truncamentos, anos, navegação, site).

**Causa raiz principal:** `dim_parlamentar.sigla_partido` NULL derruba
a página inteira (`ParlamentarResumo` exigia str) — Estado/SP,
Partido, buscas e seletores afetados.

### Onda 19.1 — API resiliente

- ☑ `ParlamentarResumo.sigla_partido` nullable (uma linha NULL não
  pode dar 500 na página)
- ☑ `GET /contador/visitas?increment=false` (semântica real de
  visita/dia por browser)
- ☑ `AgregacaoItem` com `sigla_partido`/`sigla_uf` no
  top-parlamentares (Análises exibe partido)

### Onda 19.2 — Dashboard UI

- ☑ ML à prova de None (hhi, risk_index, scores, proporção) + labels
- ☑ Nome/documento em texto cheio (02 Parlamentar, 05 Fornecedor);
  partido no top da Análises
- ☑ Panorama: moeda compacta (Tri/Bi) + link site no app.py
- ☑ Grafo: labels curtos + hover cheio
- ☑ Gastos com paginação (anos completos, não só 2026)

### Onda 19.3 — Site

- ☑ Moeda compacta Tri/Bi; link GitHub no footer; contador com
  `increment=false`

### Onda 19.4 — Filtro de período nos agregados (rodada 2 do QA)

- ☑ `ano` opcional em por-uf/por-partido/top-parlamentares
  (join `dim_data`, `d.ano = ?`); série filtra no cliente
- ☑ Seletor de ano na Análises (Todos + anos da série)

### Onda 19.5 — Batalha e ML (rodada 2 do QA)

- ☑ Batalha: média anual (total/anos de janela) + janelas explícitas;
  labels e radar/risk None-safe
- ☑ ML: valores compactos (Tri/Bi)

### Onda 19.6 — Revisão e fechamento formal

- ☑ CI verde + PR + CHANGELOG + validação em produção
  (mock 23/23, `R$ 1,04 bi` no ar, zero erros de console)

**Branch:** sprint/19-qa-round2 → main (via PR #66)

**Sprint 19 FECHADA em 2026-09-05.**

**Conhecido (fora de escopo):** HHI/risk de senadores ausente no Gold
(`supplier_concentration`/`risk_scores`/`network_*`, outliers zerado
p/ id 6009) — UI exibe "—"/vazio; cobertura do analytics vira item
de pipeline.

---

## Sprint 20+ — Backlog futuro (pipeline)

- ☑ Estender cobertura do analytics ao Senado (`risk_scores`,
  `supplier_concentration`, `network_*`, outliers) — CONCLUÍDO na
  Sprint 20 (Onda 20.1): causa raiz era Gold analytics stale (etapa
  lia `main.*` pré-ADR-042) + `supplier_concentration` de 2023–2026;
  rebuild cobre 2015–2026, 560 linhas Senado em `risk_scores`
  (ex.: id 6009 com risk/HHI/rede). Quarentena `nao_resolvido`
  (~119k, ex-senadores por nome) segue como item futuro de matching.
- ☐ Matching por nome do Senado p/ ex-mandatos (quarentena
  `parlamentar_nao_resolvido`, ex.: PAULO BAUER, JOSÉ SERRA) —
  fallback UF+legislatura contra versões SCD2 não-vigentes.
- ☐ `dim_parlamentar.is_current` abrange ~2010 linhas (ex-mandatos do
  backfill contam como vigentes) — rever SCD2 `is_current` vs
  `situacao_normalizada` (rosters PT 204 / SP 214 acima do real).

---

## Sprint 20 — Correções pós-QA (10/09/2026)

**Branch:** sprint/20-correcoes-senado-batalha → main
**ADR novo:** ADR-047 (janela per-parlamentar + média anual na Batalha).

☑ Onda 20.0 — Baseline: `gold.fact` 843.630 (Senado 129.224) vs
  analytics só 2023–2026 sem Senado; `main.*` stale identificado.
☑ Onda 20.1 — Senado HHI/Risk/Rede (P0): `analytics_stage.py` passa a
  ler `gold.*` (+ guardrail `alertar_analytics_vazio`); rebuild
  `supplier_concentration` (3.114, 560 Senado) + `supplier_growth` +
  `ml_staging` (843.630 fatos, risk 3.114) + 5 models analytics;
  API verificada viva (6009: HHI 0.182, risk 0.206, 322 arestas).
☑ Onda 20.2 — Batalha janela per-ID (P0, ADR-047): `api/repo.py`
  filtra `id_parlamentar`; Risk Index exibe "—" em vez de 0.0 quando
  ausente; warning `pct<0.75` reativado com janelas reais.
☑ Onda 20.3 — Partido/Estado server-side (P1): `top-parlamentares`
  ganha `partido`/`uf`/`pagina`, `no-tempo` ganha `partido`/`uf`;
  páginas reescritas (≤7 chamadas leves + `st.cache_data(300)`,
  p95 <0,25s medido: por-partido 0,23s, top-UF 0,20s, série 0,19s).
☑ Onda 20.4 — Home web/mobile (P1): nav + menu-mobile + 3 novos cards
  (Análises, Batalha, Rede); `dashboard/app.py` com atalhos
  `st.page_link` incluindo Análises/Batalha.
☑ Onda 20.5 — Validação: contrato 22/22 (4 testes novos Sprint 20);
  api+dashboard+nginx rebuildados e smoke 200 em todas as rotas.
  Pré-existentes sem relação (falham em `main` limpa):
  `test_docs_habilitado_por_padrao`, `test_tabela_com_dados_gera_csv`.

**Sprint 20 FECHADA em 2026-09-10.**

---

## Hotfix — pipeline parado + CNPJ nulo (10/09/2026)

**Branch:** fix/silver-cnpj-nulo → main

- ☑ Scheduling diário parado 06–09/09: `203/EXEC` era SELinux negando
  o spawn (`user_home_t`/`user_tmp_t` vs `init_t`) — corrigido com
  `semanage fcontext bin_t` + `restorecon`, blindado no `deploy.sh`.
- ☑ Na retomada, `executar_silver` falhou 3x seguidas em ~8s:
  Bronze novo trouxe `cnpj_cpf_fornecedor` nulo (NaN) e
  `resolve_tipo_documento` quebrava no `.strip()`. ADR-011 já manda
  ausência = `(None, None)` — implementado p/ NaN/int/bool/float.
- ☑ Em cadeia, o mesmo Bronze nulo quebrou `parse_date_multi_format`
  e irmãs (`normalize.py`, ADR-016 "nunca lança") + `astype(int64)`
  em 6 casts de `camara/senado/transform.py` (→ `Int64` nulável,
  nulo flui p/ quarentena) — guard único `_texto_ou_none`.
- ☑ Sopa de versões duckdb (scheduler 1.0.0 x Gold 1.5.5) quebrava o
  checkpoint ("field id mismatch"): pin único `duckdb==1.5.5`
  (pyproject `api` + upgrade pós-constraints no `pipeline/Dockerfile`;
  dbt-duckdb 1.8 aceita `>=1.0.0` sem teto).

---

## Hotfix — StreamlitDuplicateElementKey em Partido/Estado (13/09/2026)

**Branch:** fix/streamlit-duplicate-key-partido-estado → main

- ☑ Causa raiz (log de produção + leitura de código): em
  `dashboard/pages/03_partido.py` o `st.selectbox("Ano")` usa
  `key=f"partido_{partido}_ano"`, e `filtro_periodo(df_serie,
  key_prefix=f"partido_{partido}")` monta internamente
  `key=f"{key_prefix}_ano"` (`dashboard/ui.py`) — a mesma string.
  Dois widgets com a mesma key → `StreamlitDuplicateElementKey`,
  e a página quebra sempre que a série mensal não está vazia.
  `04_estado.py` tem o clone exato do bug (`uf_{uf}` no lugar de
  `partido_{partido}`).
- ☑ Corrigido: `key_prefix` da série virou `partido_{partido}_serie`
  / `uf_{uf}_serie` (2 linhas, sem mudança de contrato de API,
  sem ADR).
- ☑ Regressão via Streamlit `AppTest` (`ruff`/`py_compile` não pegam
  colisão de key, só um run real do app pega):
  `tests/dashboard/test_partido_estado_appstate.py` (4 casos) com
  `ApiClient` mockado e série mensal não vazia — `at.exception`
  vazio nas duas páginas + troca de partido/UF entre reruns.

---

## Hotfix — `sigla_partido` anulável em `dim_parlamentar` (14/09/2026)

**Branch:** fix/dim-parlamentar-sigla-partido-nullable → main

- ☑ Causa raiz: `not_null_dim_parlamentar_sigla_partido`
  (`pipeline/gold/models/emenda/schema.yml`, desde Sprint 9/PR #7)
  nunca havia sido exercitado com dado real do Senado antes do fix
  de schema-qualification (Sprint 20, PR #68/#70) — passou a falhar
  em 14/09/2026 com 128 resultados, todos senadores/suplentes que
  nunca assumiram mandato (legislatura 57).
- ☑ Checagem individual dos 128 contra a API do Senado (identificação
  + `filiacoes` + `mandatos`, amostra 5918/6382/4551): apenas 5/128
  têm partido resolvível via `filiacoes`; os 123 restantes não têm
  partido em nenhuma fonte — a própria API registra "S/Partido".
- ☑ Decisão (ADR-052, Aceito): teste `not_null` removido de
  `sigla_partido`; `sigla_uf` permanece `not_null`. Scraper de
  `filiacoes` (resgataria só 5/128) e extensão de
  `dim_parlamentar_quarantine` descartados por custo/benefício —
  fundamentação completa no ADR.
- Consumidores que agrupam/particionam por partido (API, dashboard,
  analytics) precisam tratar `sigla_partido IS NULL` explicitamente
  — verificação de impacto downstream ainda não feita, registrar
  como item de acompanhamento se surgir quebra.
- ☐ Follow-up (não bloqueante): sem o `not_null`, se `sigla_partido`
  voltar a vir nulo em pull futuro do roster do Senado, nada acusa —
  a dim acumula silenciosamente. Considerar `severity: warn` no
  teste ou contagem no quality report para visibilidade sem quebrar
  o build.

---

## Sprint 21 — Batalha mandato x mandato

**Branch:** feat/batalha-periodo-comum → main (PR #72, merge 12/09/2026)

**Sprint 21 FECHADA em 2026-09-14.**

- ☑ `GET /agent/parlamentar/{id}?inicio=AAAA-MM&fim=AAAA-MM`:
  métricas, top-5, anomalias, HHI e risco restritos ao recorte;
  `janela_*` segue o histórico completo; recorte ecoa em
  `recorte_inicio/fim` (envelope compatível, campos opcionais).
- ☑ Batalha com modo de comparação (padrão: período comum) +
  filtro de ano (anos de interseção) + histórico completo;
  payloads com `st.cache_data(300)` por (id, recorte).
- ☑ Partido/Estado: chave do seletor de ano renomeada (`*_ano_sel`) —
  colidia com o multiselect de `filtro_periodo` (`DuplicateElementKey`).
- ☑ Comunidades: `GET /rede/comunidades?periodo=AAAA` — payload integral
  (862 comunidades, 11,7 MB/39 s) estourava timeout e teto da API;
  página Rede escopa por ano (default: recente) com 50 nós/comunidade.
- Caso motivador: Marcos Pereira (janela 2019–2026) x Kim Kataguiri
  (2022–2026) — no período comum ambos comparam 2022-04 a 2026-08
  (R$ 1,80M x R$ 0,16M no recorte, em vez de lifetime incomparável).
- ☐ Carregado p/ Sprint 22 (validação): run 03:00 verde pós-merge
  (build 168/168 em prod) — o fix ADR-052 só vale em `main` após o merge.
- ☐ Carregado p/ Sprint 22: `severity: warn` p/ `sigla_partido`
  (item ☐ do Hotfix 14/09 acima).
- ☐ Carregado p/ Sprint 22: `_garantir_silver_cgu_vazio` cria em
  `main`, sources esperam `silver` (dormente — CGU tem dados).
- ☐ Carregado p/ Sprint 22: mecanismo do silent killer (11–13/09)
  segue em aberto; recorrência é observável via instrumentação #74.

---

## Sprint 22 — Observabilidade

**Branch:** sprint/22-observabilidade → main (PR #78, merge 15/09/2026)

**Sprint 22 FECHADA em 2026-09-15.**

> Aberta com Sprint 21 formalmente pendente (ADR-049/050 ainda
> 'Proposto'; PRs #76/#77 de fechamento e run de verificação 03:00
> ainda não confirmados em 14/09/2026) — decisão consciente do product
> owner para não bloquear observabilidade. **Complemento (não apagado):
> Sprint 21 FECHADA em 2026-09-14 via PR #76 (ADR-049/050 Aceitos).**
> Esta nota permanece como registro histórico da exceção ao processo.
>
> Escopo desta sprint: SOMENTE métricas (Fase 0 + Fase 1). Grafana,
> alertas, logs e traces ficam para sprints seguintes (pendentes, não
> descartados).

- [x] ADR-051 proposto ("Observabilidade — Métricas com Prometheus")
- [x] Onda 1 — config/observability.yaml + prometheus_client
- [x] Onda 2 — observability/pipeline_exporter.py
- [x] Onda 3 — GET /metrics na API
- [x] Onda 4 — compose + prometheus.yml (+postgres-exporter; minio
  cluster e statsd como pendências futuras)
- [x] Onda 5 — testes + docs (PROJECT_CONTEXT §1.3, CHANGELOG)
- Pendentes p/ sprints futuras: Grafana, alertas, logs, traces,
  minio cluster metrics (credencial em arquivo estático — ADR-008),
  AIRFLOW__METRICS__STATSD_ON / statsd-exporter, deps opentelemetry.

---

## Sprint 23 — Grafana + alertas

**Branch:** sprint/23-grafana → main (PR único ao final, padrão Sprint 22)

**Sprint 23 FECHADA em 2026-09-15.**

> Escopo aprovado: Grafana COM alertas (ADR-053). Workflow como na
> Sprint 22: checkpoints locais, PR único p/ `main` ao final de todas
> as ondas. Inclui o fechamento formal da Sprint 22 (commit 5926427)
> na mesma branch para PR único.

- [x] Fechamento Sprint 22 (BACKLOG FECHADA 15/09/2026, CHANGELOG
  datado, ADR-051 com PR #78 — padrão PR #76)
- [x] Onda 0 — ADR-053 proposto ("Grafana + alertas Prometheus")
- [x] Onda 1 — compose `grafana` + `.env`/`.env.example` + provisioning
  datasource Prometheus
- [x] Onda 2 — dashboard como código (latência vs 500ms, freshness vs
  24h/26h, quarentena vs 2%/5%, DQ por tabela)
- [x] Onda 3 — alertas (`infra/observability/alerts.yml` + `rule_files`,
  sem Alertmanager)
- [x] Onda 4 — testes + docs (BACKLOG, CHANGELOG, PROJECT_CONTEXT
  §1.3) + auditoria + `docker compose config`
- Pendentes p/ sprints futuras: logs, traces, roteamento de alertas
  (Alertmanager/email/webhook), minio cluster metrics (ADR-008),
  AIRFLOW__METRICS__STATSD_ON / statsd-exporter, deps opentelemetry.

---

## Sprint 24 — Quarentena do cartão

> POC empírica concluída antes do ADR (59/59 "Sem informação" na
> Bronze, crônico 2023–2026; relatório fora do repo em
> /tmp/opencode/relatorio_poc_quarentena_cartao.md). Escopo: aceitar a
> limitação via ADR + calibrar alerta por tabela + retenção da
> quarentena. Sem mudança em extrator/transform (nada a corrigir).

**Sprint 24 FECHADA em 2026-09-18.**

> POC empírica concluída antes do ADR (59/59 "Sem informação" na
> Bronze, crônico 2023–2026; relatório fora do repo em
> /tmp/opencode/relatorio_poc_quarentena_cartao.md). Escopo: aceitar a
> limitação via ADR + calibrar alerta por tabela + retenção da
> quarentena. Sem mudança em extrator/transform (nada a corrigir).

**Branch:** sprint/24-quarentena-adr → main (PR único ao final)

- [x] Onda 0 — POC Bronze + ADR-054 proposto (lacuna aceita + alerta
  por tabela + TTL quarantine_*)
- [x] Onda 1 — `alerts.yml`: régua silver_cartao 20%/25%, demais 2%/5%
- [x] Onda 2 — retenção quarantine_* (TTL por run_id, N=15 alinhado à
  retenção default do Prometheus 15d) + entrada standalone do Backlog
  Futuro absorvida (ver nota)
- [x] Onda 3 — testes + docs (CHANGELOG, BACKLOG FECHADA) + auditoria
- Nota: a entrada standalone "purga/retenção" do Backlog Futuro
  (branch `docs/backlog-quarentena-retencao`, nunca commitada) foi
  absorvida por esta sprint — branch e stash descartados no merge.

---

## Sprint 25 — Freshness real

**Branch:** sprint/25-freshness-parser → main (PR único ao final)

**Sprint 25 FECHADA em 2026-09-19.**

> Diagnóstico 19/09: pipeline verde legítimo, instrumento cego —
> parser sem `%m/%Y` invisibiliza camara/cartão; granularidade anual
> infla lag em ~260d. Escopo: parser + âncora + recalibração.

- [x] Onda 0 — ADR-055 proposto (parser %m/%Y + âncora conservadora)
- [x] Onda 1 — fix `_FORMATOS_WATERMARK` + teste parametrizado
  (9 casos, valores reais das fontes)
- [x] Onda 2 — recalibração por fonte: cartão por progresso
  (`deriv(lag)[48h] >= 0`, adendo ADR-055 padrão ADR-054); demais 24h/26h
- [x] Onda 3 — testes + docs (CHANGELOG, BACKLOG FECHADA) + auditoria

---

## Sprint 26 — Observabilidade em ondas (framework 5 níveis)

**Branch:** sprint/26-observabilidade-ondas → main (PR único ao final)

**Sprint 26 FECHADA em 2026-09-19.**

> Consolida em ondas o roadmap de 3 sprints do framework de
> observabilidade que faltava (decisão explícita do PO: tudo numa
> sprint só). Processo: ADR-056 aprovado antes de qualquer código;
> durante a execução, o PO trocou "commit local + checkpoint por onda,
> auditoria por onda" por **commit único ao final + validação única
> pós-Onda 8** (adendo no ADR-056). Fora de escopo por decisão:
> anomalias estatísticas (volume esperado×obtido, mudança de
> distribuição) — sobreposição candidata com `analytics/anomalies`,
> não implementadas.

- [x] Onda 0 — ADR-056 proposto e aprovado (8 decisões, uma por onda)
- [x] Onda 1 — `status_detalhado` (coluna nova, legado intocado) +
  `pipeline_task_runs` (instrumentação própria `medir_task`, model dbt
  incremental, `_garantir_status_detalhado`, ramo Jinja/`DESCRIBE` p/
  glob legado) + exporter `pipeline_task_duration_seconds{task}` +
  `pipeline_task_last_run_status{task,status}`
- [x] Onda 2 — `pipeline_mttr_seconds`/`pipeline_mtbf_seconds`
  (últimos 30 runs, `partial` fora, omitido quando indefinido)
- [x] Onda 3 — `pipeline_execucoes_planejadas_total`/
  `pipeline_execucoes_nao_realizadas_total` (+ `pipeline_cobertura_ratio`,
  janela móvel 7d, 1/dia de calendário)
- [x] Onda 4 — `pipeline_health_index` (40/30/20/10) +
  `pipeline_health_status{classe}` (`saudavel/atencao/alerta/critico`);
  thresholds do cartão (20%/25%) em `config/observability.yaml`
- [x] Onda 5 — dashboard v2: timeline de status, heatmap de duração,
  stat do Health, duração+P95 7d, MTTR/MTBF (exprs validadas no
  Prometheus local)
- [x] Onda 6 — Alertmanager (`prom/alertmanager:v0.28.0`,
  `127.0.0.1:9093`, destino default `blackhole` + template Slack
  desativado) + 3 regras novas (14 no total); `docker compose config`
  + boot do binário exato validados
- [x] Onda 7 — `pipeline_dq_score_{pass,warn,fail}_total` (agrega o DQ
  existente, fronteira estrita `>`)
- [x] Onda 8 — 31 testes de borda + docs (este BACKLOG FECHADA,
  CHANGELOG, PROJECT_CONTEXT §1.3, ADR-056 Aceito)
- Pendentes p/ sprints futuras: webhook Slack (pergunta ao PO —
  sem ele, `blackhole` + estrutura pronta); anomalias estatísticas
  (overlap `analytics/anomalies`); logs, traces, minio cluster metrics,
  statsd, opentelemetry (pendências herdadas).

---

## Hotfix — Canal Telegram no Alertmanager (ADR-057)

**Branch:** feat/telegram-alertmanager-adr057 → main (PR único)

- [x] Receiver `telegram_configs` + rota ativa `critical` → telegram
  (pager discipline; `warn` UI-only, promovível por adendo)
- [x] Segredo via `bot_token_file` (`secrets/`, gitignored); `chat_id`
  versionado; contrato anti-hardcode no selo de provisioning
- [x] Slack mantido como template (soma, não substitui); WhatsApp
  descartado como primário (sem receiver nativo / risco de ban)
- [x] Docs (ADR-057 Aceito, CHANGELOG, PROJECT_CONTEXT §1.3)
- Pendente do operador: bot (BotFather), `chat_id` real,
  `secrets/telegram_bot_token` (chmod 600), restart do serviço

---

## Sprint 27 — Pauta (batch + POC) + saneamento `main→control`

**Sprint 27 FECHADA em 2026-09-23.**

**Branch:** sprint/27-pauta-controle → main (base: `68f7b76`, 19/09/2026)
**Processo:** checkpoint por onda com auditoria independente por wave
(nenhuma wave fecha sem auditoria via `git clone`); sem PR único cobrindo
temas não relacionados.

**Numeração ADR (verificada contra o repo em 20/09/2026):**
ADR-054/055/056/057 já Aceitos (Sprints 24–26 + Telegram); **058**
reservado para `fact_presenca/votacao` (draft em
`/tmp/opencode/adr058_fact_presenca_votacao_draft.md`); **059** reservado
para streaming (só se o POC da Onda 0 for POSITIVO); este saneamento é
**ADR-060**. Nenhuma onda reivindica número já ocupado.

- [x] Onda 0 — POC pauta streaming — veredito INCONCLUSIVO por
  indisponibilidade estrutural (relatório em `/tmp/opencode/poc_pauta_VEREDITO.md`); gate do ADR-059
  - Tentativa 20/09 (dom, fora dos dias úteis): 0 eventos no dia;
    14–21/09 com 22 `Convocada` + 2 `Encerrada`, 0 `Em Andamento` →
    INCONCLUSIVO parcial, janela aberta à época.
  - Veredito final 23/09 (aprovado pelo PO): 0 eventos no dia, 1 na
    semana (audiência, sem pauta deliberativa), 2 em 12 dias — causa
    **recesso eleitoral** (esforço concentrado só em 10–14/08 e
    31/08–~04/09; sem cronograma p/ outubro, 1º turno 04/10, 2º 25/10),
    não falta de sorte. Ação que muda: nada a tentar até o cenário
    mudar (não "tentar amanhã").
    ADR-059 segue fechado (= nunca aberto); Onda 1 sem dependência do
    veredito. Revisita agendada: **semana de 03/11/2026** (primeira
    semana útil após o 2º turno de 25/10; 02/11 é feriado).
  - **Streaming com Redpanda (ESBOÇO CONDICIONAL — NÃO é decisão):**
    se e somente se a Onda 0 voltar POSITIVO, o desenho candidato é:
    sidecar de polling em `/eventos/{id}/pauta` durante sessão ativa
    (a Câmara não tem streaming nativo — só REST; polling vira stream
    via diff, mesma lógica do script do POC) → tópico Redpanda
    (Kafka-compatible, mais leve que Kafka puro p/ 2 OCPU/12GB) →
    consumer grava "Bronze Live" paralela (Airflow/ADR-009 intocados)
    → visão ao vivo/alertas; `fact_presenca`/`fact_votacao` (ADR-058)
    seguem fonte histórica. Nada existe (sem código, schema de tópico
    ou consumer group) — só vira concreto dentro do ADR-059, e só
    após POSITIVO. Sem detalhar mais até terça confirmar a necessidade.
- [x] Onda 1 — ADR-058 `fact_presenca`/`fact_votacao` batch (draft existente)
  - ADR-058 Aceito (grão, gate Encerrada, normalização, seguiu_partido,
    quarentenas, Bronze incremental Decisão 7); Bronze/Silver/Gold + 3
    suítes de teste verdes; `normalize.py` +%H:%M; `garantir_tabela_silver`
- [x] Onda 2 — Limpeza `main` (Fase 1, sem mudança de contrato):
  DROP dinâmico das 23 tabelas stale via `duckdb_tables() WHERE
  schema_name='main' AND table_name != 'data_quality_report'`
  (lista gerada, nunca manual; zero views de usuário em `main`
  confirmado via `duckdb_views()` — só 14 views de sistema);
  preserva `main.data_quality_report`. Executado em 20/09 contra
  `data/silver/observatorio.duckdb` com backup prévio
  (`data/backups/observatorio_pre_sprint27_onda2_20260920.duckdb`);
  `main` restante = só `data_quality_report` (93 linhas, paridade
  com `gold`); `gold.fact_despesa` intacto (958.298).
  Guardrail `gold/tests/main_sem_residuos.sql` (ESTADO 1: permite
  `data_quality_report`; verificado falha-com-resíduo/passa-limpo).; backup `cp` prévio obrigatório
- [x] Onda 3 — ADR-060 `main→control` (Fase 2): `CREATE SCHEMA control` +
  `CREATE TABLE control.data_quality_report AS SELECT * FROM
  main.data_quality_report` + validação de contagem/colunas (93/93) +
  `DROP TABLE main.data_quality_report` (**não usar `RENAME TO` entre
  schemas — POC DuckDB 1.4.5: Parser Error; `SET SCHEMA` → Not
  implemented**). Executado em 20/09 com backup prévio
  (`data/backups/observatorio_pre_sprint27_onda3_20260920.duckdb`);
  `main` vazio, `control` = só `data_quality_report`.
  Código: `silver.py` (`control.*` + schema garantido na conexão),
  `sources.yml` (`schema: control`), `data_quality_report.sql`,
  `profiles.yml` dev (`schema: gold`), `_garantir_silver_cgu_vazio`
  (silver-qualificado — era poluente ativo de `main`),
  `run_e2e_local` (resumo `control`), seed do contrato de integração
  (`control.*`), guardrail ESTADO 2 (conjunto vazio).
  ADR-060 Aceito; docs sincronizados no mesmo diff
  (PROJECT_CONTEXT §5/§6, data_dictionary §2, arch_er, BACKLOG, CHANGELOG).

**Correção 1 — guardrail com dois estados (Revisor Técnico):**
guardrail parametrizado por `EXPECTED_MAIN_TABLES`, não condição única:
- Onda 2: permitido = `{'data_quality_report'}` — falha se
  `duckdb_tables() WHERE schema_name='main'` tiver qualquer outra tabela
  de usuário (evita quebrar a CI antes da Onda 3 existir).
- Onda 3: permitido = `{}` (vazio) — falha se qualquer tabela de usuário
  em `main`.
Transição Onda 2→3 atualiza a constante no mesmo diff do rename.

**Correção 2 — conflito `sources.yml` Onda 1 × Onda 3:**
draft 058 não declara `source()` novos nem cita `sources.yml`, mas fatos
novas (`fact_presenca`/`fact_votacao`) inevitavelmente exigirão sources
Silver — conflito real nesse arquivo com a Onda 3 (`schema: main` →
`control`, linha 27). Por isso **checkpoint por onda com auditoria
independente** (não PR único): PR único para POC + fato batch + limpeza
de schema impediria revert pontual por onda. Se na Onda 1 se confirmar
que 058 não toca `sources.yml`, PR único volta a ser aceitável —
decisão registrada aqui, não assumida.

**Aceite Onda 3 (técnico + documental, drift = defeito bloqueante) — verificado em 20/09:**
- [x] `main` vazio (só objetos de sistema); `control.data_quality_report`
  = `gold.data_quality_report` = 93 linhas (query direta no banco vivo;
  81 era a contagem da cópia de inspeção de 17/09 — 3 runs diários × 4
  tabelas desde então; fonte única: banco vivo em 20/09)
- [x] `dbt build` PASS=213/ERROR=0 (core, `--exclude` analytics, em cópia
  do banco vivo pós-cargas Silver votação); `SET search_path='gold'`
  inalterado; `GET /qualidade/relatorio` e `GET /pipeline/status` 200
  (total=93, run e314a9ac)
- [x] Nenhum `grep "main\."` restante fora de comentário histórico
  (2 menções históricas intencionais: `data_quality_report.sql:2`,
  `analytics_stage.py:59`; 1 stale corrigido: `test_gold_risk.py:18`
  `main.risk_scores` → `gold.risk_scores`)
- [x] Rebuild limpo não recria tabelas em `main` (guardrail
  `main_sem_residuos` ESTADO 2 PASS na cópia pós-build; `_garantir_*`
  silver-qualificado)
- [x] Docs sincronizados **no mesmo diff**: `PROJECT_CONTEXT.md §5/6/7`,
  `docs/data/data_dictionary.md`, `docs/architecture/arch_er.md:268`,
  este BACKLOG e `CHANGELOG.md` (todos com `control`, grep confirma)

---

## Pós-Sprint 26 — pendências SRE (trabalho futuro)

- ☑ **Recalibração do Freshness (dívida do ADR-055) — RESOLVIDA na
  Sprint 28 (ADR-061):** réguas absolutas aposentadas; anual
  (graça Jan/Fev, promoção objetiva), mensal (graça 1 mês),
  cartão por progresso; limiares no yaml; anti-recaída testada.

---

## Sprint 28 — Freshness granular

**Branch:** sprint/28-freshness-granular → main (PR único ao final)

**Sprint 28 FECHADA em 2026-09-30.**

> Executa a dívida do ADR-055 (spam real no Telegram). Aposenta
> 24h/26h absolutas; granular por fonte; sem série nova.

- [x] Onda 0 — ADR-061 proposto e aprovado (4 ajustes auditoria:
  relação ADRs, graça Jan/Fev, promoção objetiva, repeat_interval
  fora de escopo; supersessão parcial da 053 registrada)
- [x] Onda 1 — `alerts.yml` (16 regras, promtool ok) + limiares em
  `config/observability.yaml` com espelho pydantic (`forbid`) +
  exprs validadas contra prod (quietas) e no promtool
- [x] Onda 2 — testes (espelho alerts↔yaml, anti-recaída por fonte,
  nomes) + painel freshness mantido observacional (decisão ADR-061/5)
- [x] Onda 3 — docs (CHANGELOG, BACKLOG FECHADA, pendência SRE
  marcada resolvida) + auditoria

---

## Sprint 29 — Revisão do `risk_index` (ADR-062)

**Branch:** `sprint/29-risk-index` → `develop` (Ondas 0–1 publicadas em `3b2ef72`)

**Sprint 29 ABERTA em 08/10/2026.** Revisa o `risk_index` sem rótulo
(Regressão/XGBoost seriam circulares contra a `regra_anomalia`).

- [x] Onda 0 — **ADR-062 Aceito (rev. 2):** híbrido C (CRITIC + IF
  complementar); supersede ADR-003 (pesos 0.2 → derivados dos dados);
  altera ADR-027 (`D_p` de média simples p/ ponderada por valor);
  esclarece ADR-002 (dois IFs: despesa inalterado + risco novo,
  contínuo); 6º score `V` (volume por pares, z robusto em log);
  `λ = 0,25`, limiares 0,90/0,70 e `model_version` próprio como
  baselines a calibrar; linguagem "indicador p/ investigação" mantida
- [x] Onda 1 — calibração offline rodada na Gold real (janela B
  2023–2025, 535/529/553 pontuados, zero drop): `risk_calibration.py` +
  `risk_calibration.yaml` (`scores_source = gold.risk_scores`,
  `n_min_pares = 8`) + 41 testes (98% do módulo, ruff limpo);
  `duckdb>=1.0.0` no grupo `analytics` (mesmo especificador do
  `pipeline`, ADR-006). Relatório adotado **47c704df** (base 8; o
  8679aa6a, base 10, está SUPERADO). Pesos pool C 0.174 / D 0.174 /
  E 0.164 / A 0.114 / N 0.231 / V 0.143 (V por ano 0.110 / 0.182 /
  0.131; E 0.186 / 0.131 / 0.148); D antigo vs novo ρ 0,30 / 0,30 /
  0,35 (sinal novo, nota de migração obrigatória); `Spearman(C,D)`
  0,16–0,22 (redundância não se materializou); 10x mora nas caudas
  (residual p99/p1 42 / 13 / 20x; meses+UF+casa explicam 9,5–14,7%
  de ln(total)); fallback casa-level 28% / 27% / 17% (Câmara e
  Senado; Senado 27/27 grupos sempre abaixo de `n_min`); Jaccard do
  top-10% do V entre `n_min` 8 e 10 = 0,74 / 0,77 / 0,56 (cauda
  sensível à regra de fallback); 499 SCD2 puladas = benignas
  (`starts_after_horizon`, janela 2026 — sem defeito, sem regra
  nova); `delta_uf` 6,5 / 9,1 / 6,8pp (gatilho de partial pooling
  disparado → ADR-063, Onda 2)
- [x] Onda 1c — documentação: ADR-062 no `ADR.md` (+ anexo de
  calibração e conformidade com ADR-029), notas em ADR-002/003/027,
  PROJECT_CONTEXT §8/§9, RF-03 e CU-05 ("5 → 6 scores")
- [ ] Onda 2 — (1) ADR-063 **Rejeitado em 16/10/2026** (k_search concluído:
  argmin camara 8 / senado 4; A1 FAIL Câmara 2023–2024 — pooled deixa
  mais resíduo de UF que a regra binária — e A2 FAIL Câmara —
  LOO-MAE pooled acima da regra; veredito pré-travado executado:
  vale a regra do ADR-062 (`V` final; `--stage baseline` é o padrão),
  `n_min_pares` = 8); (2) a fazer, sobre o `V` do baseline:
  bootstrap dos pesos + CRITIC sobre postos (diff 2:
  `bootstrap_samples`, `random_state`) e distribuições empíricas por
  score + sensibilidade do `risk_index` por peso (ADR-029)
- [ ] Onda 3 — IF multivariado [C,D,E,N,V], SHAP restrito à camada ML
  (build ARM ok: shap 0.49.1, 0,2s, pico ~209 MB), `model_version` +
  artefato MinIO, `control.risk_model_diagnostics`, `risk_scores.sql`,
  remoção de `risk.pesos`, "5 → 6 scores" em registry/`analytics.yaml`,
  casos públicos (4 categorias, recall top-k, sem nomes da memória) e
  ranking histórico `risk_index` antes (0.2) × depois (ADR-029);
  ativação só com os critérios PENDENTES do ADR-029 atendidos
- [ ] ADR futuro (backlog) — partial pooling **só no Senado**: no
  ADR-063 o Senado é 100% casa (sem nível de UF na regra do ADR-062)
  e o resíduo de UF é forte (baseline 0,243/0,504/0,387 →
  0,070/0,277/0,265 com k = 4; LOO-MAE 0,5676 → 0,5455); exige ADR
  novo com critérios travados antes e validação temporal (k escolhido
  em dois anos, testado no terceiro) — não reabre o ADR-063.
- [x] **Correção documental avulsa (19/12/2026):** corrigir a documentação
  do hardening da VPS — `firewalld` real, sem `ufw`; restrição de SSH
  apenas na Security List da OCI.

---

## Hotfix — Certificado TLS do nginx (24–25/11/2026)

- [x] **ADR-067 — ativação de certificado no nginx:** reload
  condicional por `NGINX_CERT_RELOAD_INTERVAL_SECONDS` (default
  21600; inteiro > 0), hash de `fullchain.pem` + `privkey.pem`,
  `nginx -t` antes do reload e nginx como PID 1; critérios A1–A3 do
  contrato.
- [x] **ADR-066 — `blackbox_exporter` + 3 alertas:** alvo interno
  `https://nginx:443` com SNI/Host do domínio e health endpoint leve;
  dois jobs (`https_verified`, `https_expiry`); `CertExpiringSoon`
  (critical, 21 dias, repeat 24h), `CertExpired` (critical) e
  `EndpointDown` (critical); limiares em `config/observability.yaml`;
  `promtool test rules` (A4, `infra/observability/alerts_test.yml`)
  e critério empírico A5.
- [ ] **Probe externo de certificado/disponibilidade:** validar a
  rota externa (Security List, firewalld, DNS) por um check agendado
  fora da VPS.
