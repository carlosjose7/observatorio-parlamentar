# Changelog

Plataforma de Inteligência Parlamentar Brasileira.

Histórico das alterações, organizado por sprint (ver
`docs/governance/sprint_rules.md`). Segue as boas práticas do
[Keep a Changelog](https://keepachangelog.com/).

---

## Correção documental — hardening da VPS (Sprint 29, 19/12/2026)

### Docs
- Corrigida a descrição do hardening da VPS para refletir a configuração
  real: Oracle Linux (usuário `opc`), `firewalld` ativo com
  `ssh`/`http`/`https` liberados sem restrição de origem, e restrição da
  porta 22 somente na Security List da OCI — sem `ufw` e sem "defesa em
  profundidade" local. Atualizados `PROJECT_CONTEXT.md`,
  `docs/guia_provisionamento_oci.md`, `docs/guia_deploy_operacao.md`,
  `infra/cloud-config.yaml` (comentário) e `BACKLOG.md`.
- Adicionado o procedimento de troca de IP de administração na Security
  List da OCI e itens de backlog para Tailscale/WireGuard e
  DDNS/automação da Security List. Sem ADR: correção factual, sem nova
  decisão arquitetural.

### Fix
- `scripts/deploy.ps1`: usuário SSH `ubuntu` → `opc`, alinhando com a
  imagem Oracle Linux e com `scripts/deploy.sh`. Nenhuma outra lógica
  do script foi alterada.

---

## Hotfix — Certificado TLS servido pelo nginx expirado (18–25/11/2026)

### Contexto
- Em 18/11/2026 15:02 UTC o leaf servido pelo nginx expirou — emitido
  em 20/08/2026, com validade até 18/11/2026.
- O `certbot` renovou o certificado no volume compartilhado por volta
  de 20/10/2026 (novo leaf válido até 18/01/2027), mas o nginx só lê o
  certificado no start ou no reload; continuou servindo o antigo.
- Detecção em 24/11/2026 23:45 (aviso de certificado expirado no
  navegador); correção aplicada em 25/11/2026 com reload manual do
  nginx.

### Causa raiz
- Ativação não automatizada: a renovação estava coberta pelo container
  `certbot`, mas nenhum deploy-hook recarregava o nginx, não havia
  reload periódico e nenhum alerta media o certificado efetivamente
  servido.

### Fix aplicado (25/11/2026)
- **Hotfix manual:** `nginx -t` + `nginx -s reload` no container
  `observatorio-parlamentar-nginx-1`; o nginx passou a servir o
  certificado válido até 18/01/2027, sem restart.
- **ADR-067 (Aceito e implementado):** reload condicional no container
  nginx por hash de `fullchain.pem` + `privkey.pem`, com `nginx -t`
  antes do reload e PID 1 preservado.
- **ADR-066 (Aceito e implementado):** `blackbox_exporter` + 3 alertas
  (`CertExpiringSoon`, `CertExpired`, `EndpointDown`); o primeiro é
  `critical` com `repeat_interval` de 24h. A5 validado na imagem
  pinada; A4 em `infra/observability/alerts_test.yml`.

### Correção pós-merge (27/11/2026)
- CI da `main` falhou em `tests/integration/test_observability_exporter.py`:
  `config/observability.yaml` já tinha `slos.cert_expiring_soon_dias`,
  mas o campo não existia em `ObservabilitySlosSettings` (loader com
  `extra="forbid"`). Campo adicionado ao schema.
- A4 (`promtool test rules`) adicionado em
  `infra/observability/alerts_test.yml` e ao job de testes do CI.
- Contagem de alertas corrigida para 19 em `PROJECT_CONTEXT.md` —
  o ADR-061 já elevara o total para 16 antes do ADR-066 (+3).

### Prevenção em aberto
- Validar o probe externo (Security List, firewalld, DNS) como item de
  BACKLOG.

---

## Sprint 29 — Revisão do `risk_index` (ADR-062) (em andamento, 08/10/2026)

### Adicionado
- **ADR-062 (Aceito, rev. 2):** `risk_index` sem rótulo via híbrido
  (CRITIC + Isolation Forest complementar); supersede ADR-003,
  altera ADR-027 (`D_p` ponderado por valor), esclarece ADR-002
  (dois IFs); 6º score `V` (volume por pares); `model_version` próprio.
- **Calibração offline** (`analytics/parliamentarians/risk_calibration.py`,
  `config/risk_calibration.yaml`, 73 testes, 99% do módulo):
  rodada na Gold 2023–2025 (run adotado 47c704df, `n_min_pares = 8`;
  o 8679aa6a, base 10, está superado) — pesos pool C 0.174 /
  D 0.174 / E 0.164 / A 0.114 / N 0.231 / V 0.143; relatório
  `.json`/`.md` em `reports/risk_calibration/`.
- **Nota de retrato (Gold):** os relatórios olham retratos diferentes
  da Gold: `47c704df` (08/10), `721888cc` (16/10) e `c21c193e` /
  `a9212439` (20/10, `data_fingerprint` `9c1285c2…`). O de 16/10 é o
  ponto fora da curva (peso do `A` 0,1212 contra 0,1142 em 08/10 e
  20/10; diferença máxima nos pesos 7e-3 contra 4e-5 entre 08/10 e
  20/10). O passo analítico é determinístico, então a mudança veio
  da entrada; a causa está detalhada no item seguinte. O
  `model_version` 1 será calibrado sobre um retrato com
  `data_fingerprint` registrado.
- **Investigação da anomalia de 16/10 (entrada confirmada):**
  reprodução — baseline na cópia da Gold de 17/10 reproduz os pesos
  de 16/10 a 4,5e-6 e difere dos de 20/10 em 7,0e-3. O insumo que
  mudou é o `A` em `gold.risk_scores` (599 linhas da janela; soma de
  2024 86,95 → 66,97; runs `6aab26af` 17/10 06:57Z e `8cd7170f`
  20/10 06:55Z, mesmo `pipeline_version` 0.1.0, sem commits de
  pipeline no intervalo); `E` e `N` intactos na janela (só mudam em
  2026) e o conteúdo monetário da Gold por parlamentar-ano idêntico
  (hashes `totals`/`groups`/`intervals` iguais). O `A` bruto moveu-se
  de forma ampla em 2024 (521/529 parlamentares, média −0,038; o
  top-5 dos deltas explica só 5% do movimento total) — não é
  amplificação Min-Max de poucos extremos. Motor provável, não
  confirmado: os critérios de anomalia 1–3 (z-score, Isolation Forest
  com semente fixa, fornecedor com poucos clientes) são globais e
  recalculam estatísticas sobre toda a base; a sensibilidade a
  qualquer refresh não está demonstrada (08/10 e 20/10 concordam a
  4e-5 apesar de 12 dias de ingestão) e a comparação de flags entre
  os retratos ficou contaminada pelo run de determinismo `det-2`
  (17/10 18:28Z), que reescreveu o `expense_outliers` da cópia. O
  critério 4 (empresa < 12 meses, CNPJ) não acusa em nenhum dos dois
  retratos. Aberto: a causa exata da carga de 16/10 (histórico de
  runs do Airflow de 08→16/10 não verificado) e a periodicidade (só
  2 snapshots). O piso de ruído do passo de anomalias foi medido em
  21/10 (item 6 do ADR-064) e mostra que desvios da ordem de 7e-3
  surgem sob perturbações benignas — ver o item do ADR-064 abaixo.
- **Documentação:** ADR-062 no `ADR.md` com anexo de calibração e
  conformidade com o ADR-029; notas em ADR-002/003/027;
  PROJECT_CONTEXT §8/§9, RF-03 e CU-05.
- **ADR-063 (Rejeitado em 16/10/2026):** partial pooling no `V`
  não adotado — A1 FAIL (Câmara 2023–2024) e A2 FAIL (Câmara);
  vale a regra do ADR-062 (`n_min_pares` = 8); `V` final para o
  bootstrap = regra ADR-062 (`--stage baseline` é o padrão;
  `k_search`/`full` ficam opt-in).
- **ADR-064 (Aceito):** contrato do `model_version` do `risk_index`:
  identificador `risk-MAJOR.MINOR` imutável, manifesto com hashes de
  código, dados e fontes (hash `external` decomposto por score),
  registro em `control.risk_model_registry` (um único `active`),
  ativação condicionada a ADR-029 + estabilidade + aprovação humana, e
  `τ_w` provisório 5e-3 condicionado ao piso de ruído do passo de
  anomalias (item 6); nenhum código antes do desenho. Item 6 executado
  em 21/10 (cópia da Gold de 20/10, n=20 por perturbação; baseline =
  `c21c193e` a 8e-17): p95 do desvio máximo dos pesos = 7,0e-3 (ordem
  das linhas), 8,7e-3 (`random_state` do IF), 6,7e-3 (312 despesas
  removidas). Toda perturbação benigna já produz desvio da ordem de
  7e-3 — cláusula de alerta do item 6 disparada; abre-se item no
  domínio do ADR-002 (estabilidade do `A`) antes de qualquer
  ativação, e o `τ_w` efetivo sobe para ≈1,4e-2 (2 × p95). Nota
  completa no ADR-064. Nota 21/10 no ADR-002 estabiliza o `a_p`
  (seed configurável, ordem canônica, `max_samples` explícito
  `None`) como pré-condição de ativação — altera os flags e exige
  recalibração MINOR (ADR-064, item 7) antes da comparação
  0.2 × novo.
- **ADR-065 (Aceito):** modelo de anomalia de despesas congelado e
  versionado — estabilização do `a_p`. Motivo: com o piso medido acima,
  qualquer perturbação benigna move os pesos CRITIC ~7e-3, da ordem da
  anomalia de 16/10. Decisões: (1) ordem canônica — vetor de treino
  ordenado por valor antes do `fit` (supersede a chave `id_despesa` da
  nota ADR-002, B(i)); (2) IF treinado por comando explícito em anos
  fechados, serializado (joblib) e registrado como artefato
  `anomaly-MAJOR.MINOR` sob o contrato ADR-064 (duas famílias no
  registro, um `active` por família), passo de anomalias
  inferência-only; (3) hiperparâmetros inalterados
  (`random_state=42`, `n_estimators=100`, `max_samples='auto'`,
  `contamination=0.05`) em `config/analytics.yaml`
  (`analytics.anomalias`), mudança = MAJOR na família `anomaly-*`
  (emenda à regra MINOR-de-parâmetros do ADR-064, que segue valendo
  para `risk-*`); (4) seed = parâmetro de treino medido e registrado;
  (5) retreino só por decisão humana, monitor de deriva informativo;
  (6) recalibração obrigatória (ADR-064, item 7) antes da comparação
  0.2 × novo; (7) critérios A1–A3 travados antes do dado real (A1
  shuffle → 0 flags e pesos ≤1e-9; A2 ±0,03% → 0 flags e p95 ≤1e-3;
  A3 `τ_w` ≤5e-3). Emenda a nota 21/10 do ADR-002 (B(ii), C, D(ii) e o
  mecanismo de B(i); `max_samples=None` é rejeitado pelo scikit-learn)
  com nota de status no ADR-002. Verificação: dados sintéticos (1.8 e
  1.9.1) reproduzem os números do ADR; run real sobre
  `gold.fact_despesa` (960.707 linhas) — com o modelo congelado,
  Δscore 0,0e+00 e 0 flips, contra 808 flags sob embaralhamento e
  8,0–12,1% por troca de seed no modelo retreinado.
- **Implementação do ADR-065 (PR #94, Onda 3):** código de treino/
  registro/ativação/inferência (`analytics/anomalies/model.py`,
  inferência-only em `anomalies.py`), config `analytics.anomalias`
  (2 YAMLs, `max_samples: 'auto'` validado — `null` rejeitado) e
  monitor de deriva `diagnose` →
  `control.anomaly_model_diagnostics` (nunca retreina). A1–A3
  confirmados no dado real com o artefato ativo (61 draws): A1
  shuffle 0 flags (Δscore 0,0; dev. máx 1,4e-16 ≤1e-9); A2 drop/add
  de 312 (0,032%) — componente IF 0 flips e p95 8,8e-5 / 4,8e-5
  (≤1e-3; era 6,7e-3), predicado composto com 75–82 flips/draw
  (≤0,009%, efeito de lote real dos critérios 1/3/5); A3 τ_w 5e-3
  (era ≈1,4e-2). Treino determinístico (reproduz o mesmo sha256 do
  artefato). **Migração:** exige bootstrap antes da primeira carga —
  `python -m analytics.anomalies.model train --db … --anos
  2023,2024,2025` + `activate --referencia …` (sem modelo ativo o
  passo falha de propósito); `data/models/` gitignorado — em deploy,
  persistir o store (volume ou `ANOMALY_MODEL_STORE`) além do
  bootstrap do registro.
- **`duckdb>=1.0.0` no grupo `analytics`** (mesmo do `pipeline`, ADR-006).

### Alterado (previsto, com nota de migração)
- `D` antigo vs novo: Spearman ≈ 0,30 (sinal novo — ranking mexe).
- "5 scores" → "6 scores" (§9, RF-03, CU-05, registry, `analytics.yaml`).
- `risk.pesos` será removido na integração (`RiskSettings` nova).
- `n_min_pares` 10 → 8 (config-only; fallback casa-level cai de
  34–39% para 17–28%, na Câmara e no Senado).

## Sprint 28 — Freshness granular (30/09/2026)

### Corrigido
- **Freshness por fonte (ADR-061, dívida do ADR-055):** aposentadas
  as réguas absolutas 24h/26h (categoria errada p/ watermarks
  mensais/anuais — spam no Telegram sem incidente). Novas:
  `FreshnessAnualStale/Critical` (graça Jan/Fev, promoção objetiva
  em 2 anos), `FreshnessCamaraWarn/Critical` (graça 1 mês);
  cartão segue por progresso. Limiares em `config/observability.yaml`.
- **Supersessão parcial da ADR-053** registrada (só a implementação
  dos alertas absolutos; SLOs e Health intocados).

## Sprint 27 — Onda 1: presença/votação (ADR-058) (20–23/09/2026, sprint FECHADA)

### Onda 0 — POC pauta streaming: INCONCLUSIVO estrutural
- Veredito 23/09 (relatório em `/tmp/opencode/poc_pauta_VEREDITO.md`):
  0 eventos no dia, 2 não-deliberativos em 12 dias — causa recesso
  eleitoral (1º turno 04/10, 2º 25/10), não falta de sorte. ADR-059
  segue fechado; revisita agendada p/ a semana de 03/11/2026.
- POC live-capture Câmara/Senado à parte
  (`/tmp/opencode/relatorio_poc_live_capture.md`): sem sinal "ao vivo"
  em nenhuma fonte (Câmara sem validador/timestamp de publicação;
  Senado republica arquivo anual em lote) — streaming inviável,
  ADR-009 intacto.

### Adicionado
- **ADR-058 (Aceito):** `fact_presenca` (grão parlamentar/evento, `presente`/
  `ausente` derivado, `is_ausencia_injustificada` sempre NULL) e `fact_votacao`
  (grão parlamentar/votação, `seguiu_partido` NULL quando não comparável);
  regra "só Encerrada conta", normalização `nao_mapeado` (padrão ADR-024),
  pontes efêmeras de classificação + quarentenas por construção (ADR-018).
- **Bronze/Silver (Câmara):** extractors (`eventos`, presença em lote,
  `votacoes`/`votos`/`orientacoes` em cascata com isolamento por evento),
  5 Silver (`silver_evento`, `silver_presenca`, `silver_votacao`,
  `silver_voto`, `silver_orientacao`) com gate Pandera; watermark próprio
  `watermark_camara_votacao` fora de FONTES/PipelineRun (precedente
  parlamentares); `garantir_tabela_silver` (tabela nasce mesmo sem dados).
- **`normalize.py`:** formato `%Y-%m-%dT%H:%M` (eventos omitem segundos).
- **Testes:** `test_votacao_extract` (HTTP mockado), `test_transform_votacao`
  (de-para + carga), `test_gold_presenca_votacao` (dbt de verdade).
- **Docs:** `data_dictionary.md` §§2.9–2.10, BACKLOG Onda 1.

### Onda 2 — limpeza `main` (Fase 1, sem mudança de contrato)
- DROP das 23 tabelas stale em `main` (lista dinâmica, preserva
  `main.data_quality_report`); backup
  `data/backups/observatorio_pre_sprint27_onda2_20260920.duckdb`.
- Guardrail `gold/tests/main_sem_residuos.sql` (ESTADO 1).

### Onda 3 — rename `main→control` (ADR-060)
- `control.data_quality_report` (COPY+DROP validado, 93 linhas);
  `main` vazio por construção (guardrail ESTADO 2).
- Código: Silver escreve `control.*`, source `control`, profile dev
  `schema: gold`, `_garantir_silver_cgu_vazio` silver-qualificado
  (era poluente ativo de `main`).
- Docs sincronizados: PROJECT_CONTEXT §5/§6, data_dictionary §2, arch_er.

---

## Hotfix — Canal Telegram no Alertmanager (19/09/2026)

### Adicionado
- **Telegram (ADR-057):** receiver `telegram_configs` com rota ativa
  para `severity = critical` (pager discipline — `warn` segue UI-only);
  token via `bot_token_file` (`secrets/`, gitignored, mount `:ro`),
  `chat_id` versionado (placeholder até o operador trocar pelo real).
  Slack mantido como template desativado (soma, não substitui).
- **Contrato:** `test_alertmanager_telegram_sem_segredo_versionado`
  (sem `bot_token` inline, rota critical→telegram, mount no compose).

### Decisão
- **WhatsApp descartado como primário:** sem receiver nativo; via
  oficial exige Business + templates, gateways não-oficiais têm risco
  de ban — inadequados para alerta de produção.
- **Pendente do operador:** criar o bot (BotFather), `chat_id`,
  `secrets/telegram_bot_token` (chmod 600) e restart do serviço.

## Sprint 26 — Observabilidade em ondas (19/09/2026)

### Adicionado
- **Status granular (ADR-056 D1):** coluna nova `status_detalhado`
  (7 valores; legado `success/partial/failed` intocado) do Bronze ao
  Gold (`pipeline_runs`) e à API (`/pipeline/status`).
- **Duração por task (ADR-056 D1):** instrumentação própria
  (`medir_task`), controle `pipeline_task_runs` (grão `run_id×task`) e
  exporter `pipeline_task_duration_seconds{task}` +
  `pipeline_task_last_run_status{task,status}`.
- **MTTR/MTBF (D2):** `pipeline_mttr_seconds`/`pipeline_mtbf_seconds`
  (últimos 30 runs; omitidas quando indefinidas, nunca zeradas).
- **Cobertura (D3):** `pipeline_execucoes_planejadas_total`/
  `pipeline_execucoes_nao_realizadas_total` (+ `pipeline_cobertura_ratio`,
  1 execução/dia, janela móvel 7d).
- **Health Index (D4):** `pipeline_health_index` (40/30/20/10) +
  `pipeline_health_status{classe}` (`saudavel/atencao/alerta/critico`);
  régua do cartão (20%/25%) em `config/observability.yaml`.
- **Grafana (D5):** dashboard v2 — timeline de status, heatmap de
  duração, stat do Health, duração+P95 7d, MTTR/MTBF.
- **Alertmanager (D6):** serviço `prom/alertmanager:v0.28.0`
  (`127.0.0.1:9093`, destino default `blackhole` + template Slack
  desativado via `.env`) + 3 regras novas (14 no total).
- **Score DQ agregado (D7):**
  `pipeline_dq_score_{pass,warn,fail}_total` por tabela.

### Decisão
- **ADR-056 (processo):** commit único ao final + validação única
  pós-Onda 8 (decisão do PO durante a execução, em adendo).
- **Fora de escopo:** anomalias estatísticas (overlap candidata com
  `analytics/anomalies`) — pendência registrada, não implementada.
- **Pendente do PO:** webhook Slack (sem ele, `blackhole` + estrutura pronta).

## Sprint 25 — Freshness real (19/09/2026)

### Corrigido
- **Parser de watermark (ADR-055):** `%m/%Y` adicionado a
  `_FORMATOS_WATERMARK` — camara (`09/2026`) e cartão (`06/2014`)
  voltam a ser observáveis; teste parametrizado com 9 casos reais
  trava a regressão (gap nomeado: parser nunca testado até a 22).
- **Freshness por fonte:** cartão em backfill medido por progresso
  (`FreshnessCartaoStalled`, `deriv[48h] >= 0`); demais fontes mantêm
  24h/26h absolutos. Âncora conservadora (dia 1º).

## Sprint 24 — Quarentena do cartão (18/09/2026)

### Adicionado
- **Alertas por tabela (ADR-054):** `silver_cartao` com régua própria
  (warn 20%/critical 25% — quarentena crônica ~17–20% por lacuna
  declarada da fonte); demais tabelas mantêm 2%/5%.
- **Retenção da quarentena:** `purgar_quarentena_antiga()` em
  `pipeline/silver.py` (TTL por `run_id`, N=15 alinhado à retenção
  default do Prometheus 15d; purga nunca derruba carga).

### Decisão
- **ADR-054 (lacuna aceita):** POC 59/59 com `"Sem informação"` literal
  da CGU (2023–2026) — `not_nullable` em `data_transacao` mantido,
  sem mudança em extrator/transform.

## Hotfix — Nginx preserva path com DNS dinâmico (15/09/2026)

### Corrigido
- **Nginx:** o `proxy_pass` com variável da #81 não faz prefix-stripping
  do location — todo `/api/*` chegava à API como `GET /` (200 com o JSON
  da raiz), quebrando o contador de visitas, os dados vivos da homepage
  e o `/docs` (404). `/api/` agora usa `rewrite ^/api/(.*)$ /$1 break`
  + `proxy_pass` sem URI; `/docs` e `/openapi.json` usam `proxy_pass`
  sem sufixo (`default.conf` e `bootstrap.conf`). DNS dinâmico mantido.

## Hotfix — Nginx com DNS dinâmico p/ api/dashboard (15/09/2026)

### Corrigido
- **Nginx:** `upstream` estático resolvia `api`/`dashboard` uma vez no
  start — após cada recreate (deploy) os IPs mudavam e o proxy seguia
  discando os velhos (502 recorrente, 2x em 15/09/2026). Trocado por
  `resolver 127.0.0.11 valid=10s` + `proxy_pass` via variável
  (`default.conf` e `bootstrap.conf`); Nginx re-resolve a cada TTL.

## Sprint 23 — Grafana + alertas (15/09/2026)

### Adicionado
- **Grafana (ADR-053, Fase 2):** serviço `grafana`
  (`grafana/grafana:13.2`, UI em `127.0.0.1:3000`, sem Nginx, admin via
  `.env`) com provisioning como código (datasource Prometheus +
  dashboard SLOs: p95 vs 500ms, freshness vs 24h/26h, quarentena vs
  2%/5%, DQ por tabela).
- **Alertas:** `infra/observability/alerts.yml` (8 regras espelhando os
  SLOs de `config/observability.yaml`, `for:` 5m–15m) via `rule_files`
  no `prometheus.yml`; sem Alertmanager (roteamento p/ sprint futura).

## Sprint 22 — Observabilidade (15/09/2026)

### Adicionado
- **Métricas (ADR-051, Fase 0+1):** `observability/pipeline_exporter.py`
  (loop 60s, Gold `read_only`, `run_id` nunca como label) e `GET /metrics`
  na API (`http_requests_total{rota,status}`, `http_latency_seconds`,
  `gold_indisponivel_total`, `gold_tabelas_ok`).
- **Infra:** serviços `pipeline-exporter`, `node-exporter` (arm64),
  `cadvisor` (arm64), `prometheus` (UI em `127.0.0.1:9090`) e
  `postgres-exporter` (perfil `pipeline`); scrape a cada 15s
  (`infra/observability/prometheus.yml`).
- **Config:** `config/observability.yaml` (SLOs: sucesso 0.95, freshness
  24h/alerta 26h, quarentena 2%/5%, p95 500ms; `fk_orfa_threshold_pct`
  referenciado de `config/pipeline.yaml`, não duplicado).

## Sprint 21 — Batalha mandato x mandato (14/09/2026)

### Adicionado
- **API:** `GET /agent/parlamentar/{id}` aceita `?inicio=AAAA-MM&fim=AAAA-MM`
  (opcionais; `inicio>fim` → 422) restringindo métricas, top, anomalias,
  HHI e risco ao recorte; `recorte_inicio/fim` no envelope.
- **Dashboard:** Batalha com modos Período comum (padrão), Ano específico
  e Histórico completo; recorte com cache de 5 min.

### Corrigido
- **Pipeline (observabilidade):** logs das tasks do Airflow
  persistidos no host (`./logs/airflow`, #73) e output do filho dbt
  capturado com erro útil (`dbt_build_falhou`, #74) — sem isso o
  `gold_core` morreu 3 manhãs sem deixar traceback.

---

## Hotfix — `sigla_partido` anulável em `dim_parlamentar` (14/09/2026)

### Alterado
- **Gold (ADR-052):** removido o teste `not_null` de `sigla_partido`
  em `dim_parlamentar` (`pipeline/gold/models/emenda/schema.yml`).
  128 senadores/suplentes (legislatura 57) sem partido em nenhuma
  fonte da API do Senado (identificação, filiações, mandatos) —
  partido nulo é estado legítimo da fonte ("S/Partido"), não falha
  de extração. `sigla_uf` permanece `not_null`.

### Observação
- Consumidores que agrupam/particionam por partido devem tratar
  `NULL` explicitamente a partir desta versão.

---

## Hotfix — StreamlitDuplicateElementKey em Partido/Estado (13/09/2026)

### Corrigido
- **Dashboard:** `/app/partido` e `/app/estado` quebravam com
  `StreamlitDuplicateElementKey` sempre que a série mensal não estava
  vazia — o `selectbox("Ano")` (`partido_{partido}_ano` / `uf_{uf}_ano`)
  colidia com o multiselect montado dentro de `filtro_periodo`
  (`{key_prefix}_ano`, mesmo prefixo). Prefixo da série renomeado para
  `partido_{partido}_serie` / `uf_{uf}_serie`, sem mudança de contrato.
- **Testes:** regressão via `AppTest` em
  `tests/dashboard/test_partido_estado_appstate.py` (4 casos: série
  não vazia + troca de partido/UF entre reruns nas duas páginas).

---

## Hotfix — pipeline parado + CNPJ nulo (10/09/2026)

### Corrigido
- **Infra:** spawn do pipeline negado pelo SELinux (4 dias em 203/EXEC);
  contexto `bin_t` + regra fcontext, reaplicados pelo `deploy.sh`.
- **Pipeline:** `resolve_tipo_documento` e parsers de `normalize.py`
  aceitam NaN (ADR-011/016), casts `Int64` nuláveis com quarentena, e
  pin único `duckdb==1.5.5` (fim da sopa de versões no checkpoint) —
  destravando `executar_silver`.

---

## Sprint 20 — Correções pós-QA (10/09/2026)

### Corrigido
- **Pipeline (20.1):** etapa analytics lia `main.*` stale pré-ADR-042
  em vez de `gold.*` — Senado ausente em risk/HHI/rede/outliers
  apesar de promovido no fato. Schema-qualified + rebuild completo
  (risk 3.114 linhas, 560 do Senado, 2015–2026); guardrail
  `alertar_analytics_vazio` mira `gold.*` (antes nunca disparava).
- **API (20.2, ADR-047):** `GET /agent/parlamentar/{id}` com janela
  per-parlamentar (era global) — Batalha volta a calcular
  `pct_cobertura` real e a média anual usa o mandato, não o Gold.
- **API (20.3):** `top-parlamentares` com `partido`/`uf`/`pagina`;
  `no-tempo` com `partido`/`uf` (opcionais, sem quebra de contrato).
- **Dashboard (20.3):** Partido/Estado reescritas server-side
  (fim do fan-out N+1 que causava "API indisponível"); cache 300s.
- **Dashboard (20.2):** Risk Index "—" quando ausente (era 0.0).
- **Dashboard (20.4):** atalhos `st.page_link` na inicial, incluindo
  Análises e Batalha.
- **Site (20.4):** nav + menu mobile + cards de Análises, Batalha e Rede.
- **Testes (20.5):** 4 novos contratos (senado no agent, janela
  per-ID, filtros+paginação do top, filtros da série).

---

## Sprint 19 — QA Dashboard + Site (05/09/2026)

### Corrigido
- **API:** `sigla_partido` nullable (uma linha NULL dava 500 na página
  inteira — Partido/Estado/buscas); contador com `?increment=false`;
  top-parlamentares com partido/UF.
- **API (19.4):** filtro `ano` opcional em por-uf/por-partido/
  top-parlamentares (join `dim_data`); seletor de ano na Análises.
- **Dashboard:** ML à prova de None (TypeError no HHI de senadores);
  nomes/documentos em texto cheio; Panorama compacto (Tri/Bi) + link
  site; grafo com labels curtos; gastos paginados (anos completos).
- **Dashboard (19.5):** Batalha com média anual (total ÷ anos de
  janela) + janelas explícitas; ML em moeda compacta.
- **Site:** moeda Tri/Bi/Mil; link GitHub no footer; contador sem
  inflar; grupo NESTA PÁGINA no menu mobile.
- **Infra:** pin `streamlit==1.62.0` (addendum ADR-006); volume
  `visitas-data` p/ o contador; burst alto em `/app/static/`.

---

## Sprint 18 — Homepage v3 com Dados Vivos (05/09/2026) — FECHADA

### Adicionado
- **Rebuild da inicial** (`site/index.html`, ADR-046): layout do modelo
  de referência (DM Sans, paleta v3, hero com foto, métricas, panorama,
  rankings, metodologia, perguntas, footer) com **zero números
  estáticos** — métricas via `/agent/context`, `/agent/anomalias` e
  `/agent/parlamentar`; rankings top 5 via `/agregacoes/por-uf` e
  `/por-partido`; fallback "—" sem API.
- **Foto do hero** (`site/hero.jpg`, 122KB) extraída do base64 do modelo.
- **Menu mobile adaptado** ao nav v3 (10 links do dashboard, ≤800px).

### Corrigido
- Seções-âncora (`#dados`, `#metodologia`, `#perguntas`) e cadeias de
  métricas resilientes (fallback no relatório de qualidade; dimensões
  via top anomalia).
- Overlay mobile fora do `header` (o `backdrop-filter` criava containing
  block e quebrava o fullscreen) e `.brand-name` oculto em ≤520px
  (especificidade).

## Sprint 17 — Menu Mobile do Site Institucional (05/09/2026) — FECHADA

### Adicionado
- **ADR-045** (aceito): overlay fullscreen com JS vanilla, Esc, foco
  preso, `aria-expanded` dinâmico.
- **Menu mobile** no site (Ondas 17.1–17.2).

### Removido (superseded)
- Ondas 17.3/17.4 (microinterações e refino mobile) — superseded pelo
  rebuild v3 da Sprint 18 (ADR-046).

---

---

## Infraestrutura — Deploy automático via GitHub Actions (27/08/2026)

### Adicionado
- **Workflow `deploy.yml`** (`.github/workflows/deploy.yml`): deploy automático
  a cada merge na branch `main`, executado por self-hosted runner na VPS.
  Fluxo: pull do código → build das imagens Docker → restart dos containers.
- **Self-hosted runner** (`github-runner.service`): agente GitHub Actions
  rodando como serviço systemd na VPS, usuário `opc`, labels
  `self-hosted,linux,arm64`.
- **Branch protection** em `develop` e `main`: status checks obrigatórios
  (Gitleaks, Ruff, pytest), review obrigatório (≥1 aprovação), dismiss
  stale reviews. `main` com enforce_admins (sem bypass).
- **ADR-037**: documenta a decisão de deploy via self-hosted runner, riscos
  de segurança em repo público e mitigações aplicadas.

### Infraestrutura
- Repositório clonado fresh do `develop` no diretório
  `/home/opc/observatorio-parlamentar` (substituindo cópia manual anterior).
- Chave SSH dedicada de deploy gerada (`~/.ssh/deploy_key`), deploy key
  adicionada no GitHub com write access.
- GitHub Secrets configurados: `VPS_HOST`, `VPS_USER`, `VPS_SSH_KEY`,
  `VPS_PORT`.

---

## Correção — deploy.yml publicava develop em vez de main (27/08/2026)

### Corrigido
- `deploy.yml`: `git reset --hard origin/develop` → `origin/main`.
  Deploys anteriores ao commit e52cc39 publicavam o conteúdo de
  `develop` mesmo quando disparados por merge em `main`, contornando
  o gate de review do PR.

---

## Incidente — Sprint 14 nunca rodou em produção (01/09/2026) — CORRIGIDO

### Contexto

A Sprint 14 (ADR-042, separação de schemas Silver/Gold) foi marcada
como "FECHADA" no BACKLOG.md e CHANGELOG.md em 31/08/2026, com PR #44
mergado em `main` (squash, commit `4f4e19b`). No entanto, as Ondas
1–5 foram executadas contra uma **cópia local do DuckDB**, não contra
o arquivo de produção na VPS (`data/silver/observatorio.duckdb`).

### Descoberta

Em 01/09/2026, o endpoint `/rede/comunidades` retornou "API
indisponível". Investigação revelou:
- `SET search_path = 'gold'` falhava: schema `gold` não existia
- `information_schema` mostrava todas as tabelas em `main.*`
- `pipeline_runs` vazio de evidências de Sprint 14
- `git log -- data/silver/observatorio.duckdb` retornava vazio
  (arquivo nunca commitado)
- Birth do arquivo: `2026-08-28` (criado antes das Ondas)

### Causa raiz

Nenhuma das Ondas 1–5 persistiu no arquivo de produção. O `dbt build
--full-refresh` e a migração Silver foram executados em diretório de
trabalho do opencode ou container temporário — o DuckDB de produção
nunca recebeu as alterações.

### Fix aplicado (01/09/2026)

- **Silver**: 4 tabelas base + 4 quarantines/dedup migradas de
  `main.*` para `silver.*` (zero perda: 3.220.815 linhas)
- **Gold**: `dbt build --full-refresh` + 2 tabelas manuais
  (`fact_cartao_cpgf`: 1.178.642 rows, `fact_cartao_cpgf_quarantine`:
  328.094 rows) + `pipeline_runs` populada de `main` (9 runs)
- **Limpeza**: 4 duplicatas dropadas de `main` (`desp_parlamento`,
  `desp_parlamento_quarantine`, `emenda_autor`,
  `emenda_autor_quarantine`)
- Estado final: silver=8, gold=28, main=22, ml_staging=5 (63 total)

### Pendências registradas

1. **Segunda rodada de limpeza**: 21 duplicatas restantes em `main`
2. **Root cause `pipeline_runs`**: var `bronze_pipeline_runs_dir`
   aponta pra path local em vez de MinIO/S3 — `INSERT` manual é
   vulnerável ao próximo `dbt build` agendado
3. **Root cause `cartao_unidade`**: efêmero quebrado impede dbt de
   reconstruir `fact_cartao_cpgf*` — cópias manuais vulneráveis ao
   mesmo risco

### Lição de processo

"FECHADA" no BACKLOG.md não é evidência de deploy. A partir de agora,
a validação de Sprint inclui verificação de que o DuckDB de produção
reflete o estado documentado (query `information_schema` + contagens
de linha).

---

## Sprint 14 — Separação de Schemas Silver/Gold (31/08/2026) — FECHADA

### Adicionado
- **ADR-042**: formaliza a separação de Silver e Gold em schemas
  próprios (`silver.*`, `gold.*`) dentro do mesmo arquivo DuckDB
  (`data/silver/observatorio.duckdb`), alinhando ao padrão já usado
  pelo `ml_staging` (ADR-026) e ao padrão de mercado de isolamento
  por schema/catálogo por camada.
- **Schemas `silver` e `gold`** criados no arquivo de produção,
  coexistindo com `ml_staging` (5 tabelas) e `main` (reduzido a
  1 tabela — `data_quality_report`, controle vivo, ADR-015).
- **Smoke check de startup** (`api/_verificar_tabelas_gold`):
  confirma as 12 tabelas Gold em `gold.*` na primeira conexão da
  API; falha explícita (`RuntimeError`) em vez de fallback
  silencioso para `main`.
- Backup `observatorio_pos_onda4.duckdb` (347MB) — estado íntegro
  pós-cutover da API, antes do `DROP` das tabelas antigas.

### Alterado
- `pipeline/silver.py`: toda escrita Silver qualificada com
  `silver.*` (exceção deliberada: `data_quality_report` permanece
  em `main`).
- `pipeline/gold/dbt_project.yml` + `generate_schema_name.sql`:
  todos os model groups materializam em `gold.*`.
- `pipeline/gold/models/sources.yml`: source `silver` aponta para
  schema `silver`; novo source `control` (schema `main`, apenas
  `data_quality_report`).
- `api/repo.py`: `_conexao()` seta `SET search_path = 'gold'` — as
  66 queries de leitura (12 tabelas) passam a resolver contra
  `gold.*` sem prefixo explícito.
- `PROJECT_CONTEXT.md` (§5, §6, §7) e `docs/data/data_dictionary.md`:
  documentam a localização física real das camadas pós-ADR-042.

### Corrigido
- Regressão em 4 arquivos de teste (`test_quality.py`,
  `test_transform_camara.py`, `test_transform_senado.py`,
  `test_transform_transparencia.py`): 8 queries sem schema
  qualificado, quebradas pela migração da Onda 1.
- `pipeline/silver.py`: `_criar_tabela_se_necessario` consultava
  `information_schema` com `table_schema = 'silver'` hardcoded,
  ignorando tabelas legitimamente fora desse schema (ex:
  `data_quality_report` em `main`).
- Colisão de nome catálogo/schema no DuckDB 1.5.x: arquivos de
  teste nomeados `silver.duckdb` colidiam com o schema `silver`;
  renomeados para `observatorio.duckdb`.

### Removido
- 23 tabelas obsoletas do schema `main` (cópia pré-ADR-042 da
  Gold), após validação de zero divergência de linhas contra
  `gold.*` e confirmação de que a API já lia de `gold.*` havia
  sido validada (Onda 4). `data_quality_report` preservada
  deliberadamente — é fonte viva do dbt (`source('control', ...)`),
  não uma cópia obsoleta.

### Migração
- 12 tabelas Silver migradas de `main` para `silver` — zero perda
  de linha (1.670.529 despesas, 1.506.736 cartões e demais tabelas
  auditadas individualmente).
- `dbt build --full-refresh` reconstruiu 28 tabelas em `gold.*`
  (24 equivalentes às antigas + 4 novas: `desp_parlamento`,
  `desp_parlamento_quarantine`, `emenda_autor`,
  `emenda_autor_quarantine`) — zero divergência de linha contra as
  24 tabelas antigas de `main`.

### Backups
- `observatorio_pre_sprint14.duckdb` (290MB) — estado pré-ADR-042.
- `observatorio_pos_onda3.duckdb` (347MB) — pós-build da Gold.
- `observatorio_pos_onda4.duckdb` (347MB) — pós-cutover da API,
  pré-`DROP`.

---

## Sprint 13 — Hardening CI, urlFoto e Fotos do Dashboard (30/08/2026) — FECHADA

### Adicionado
- **Gitleaks v3.0.0**: substitui v2 em `ci.yml` (SHA-pinned).
- **Dependabot semanal** (`.github/dependabot.yml`): monitoramento automático
  de Actions do GitHub.
- **Actions pinadas por SHA** em `ci.yml`: `checkout@v4.2.2`,
  `setup-python@v5.6.0`, `gitleaks-action@v3.0.0`.
- **Extra `dev-dashboard`** em `pyproject.toml` para testes de UI local.
- **Pipeline urlFoto** Bronze→Silver→Gold→API:
  - Bronze: `CamaraBronzeDeputado.url_foto` + extração em `_construir_deputado()`.
  - Silver: `url_foto` em `COLUNAS_SILVER_PARLAMENTAR` + DDL + transform.
  - Gold: `url_foto` em `dim_parlamentar.sql` (todas as CTEs Câmara).
  - API: `url_foto` em `PerfilParlamentar`, `ParlamentarResumo`, `AgentParlamentar`.
  - Resultado: 513/513 Câmara com URL, 81/81 Senado NULL (API não fornece).
- **`avatar_parlamentar()`** em `ui.py`: componente reutilizável de foto
  circular com fallback SVG silhouette cinza (`_SILHOUETTE_URI`).
- **CSS `.op-avatar` / `.op-avatar-sm`** em `theme.py`: borda circular 2px
  sólida, border-radius 50%.
- **Foto do parlamentar** nas páginas 02 (perfil), 08 (ML/risco), 12 (batalha).

### Corrigido
- **"Voltar ao Início"**: `href="/app/"` → `href="/"` em `botao_voltar()` (`ui.py`).
- **`Field` import** faltando em `api/schemas/agent.py`.
- **Senado transform**: `url_foto=None` em `construir_silver_parlamentar()` (prevenia `KeyError` no Silver).
- **4 erros ruff pre-existing**: I001 em `api/repo.py`, F401 em `12_batalha.py`, F401 em `test_comparacao.py`.

### Nota
- `config/pipeline.yaml`: `validacao.habilitado` temporariamente `true`
  (histórico Bronze completo causa OOM; a ser revertido com otimização).

---

## Sprint 12 — Batalha Parlamentar, Contador de Visitas e Congresso (29/08/2026) — FECHADA

### Adicionado
- **`botao_voltar()`** em `ui.py`: botão reutilizável "Voltar ao Início".
- **ADR-040**: contador global de visitas via backend DuckDB dedicado
  (`data/visitas.duckdb`), com deduplicação por sessão.
- **`api/schemas/contador.py`**, **`api/routers/contador.py`**,
  **`api/repo.py::incrementar_visitas()`**: endpoint `GET /api/contador/visitas`.
- **Fetch do contador** no frontend `site/index.html` com deduplicação
  por sessão (cache 24h no navegador).
- **CSS Congresso Nacional**: duplas cúpulas, 6 colunas, bandeira
  desenrolada com estrelas via CSS puro.
- **ADR-041**: comparabilidade de período — `SobreposicaoPeriodo` em
  `dashboard/comparacao.py` com cálculo de meses de sobreposição.
- **Página 12 — Batalha Parlamentar** (`dashboard/pages/12_batalha.py`):
  comparativo lado a lado de dois parlamentares.
- **Extra `dev-dashboard`** em `pyproject.toml`.

### Corrigido
- **`_tratar_erro_gold`**: NameError em `api/repo.py:106` — decorator
  referenciado antes da definição da função.
- **Cálculo de sobreposição** (commit `130b996`): denominador revertido
  para "menor período" conforme ADR-041.

---

## Sprint 11 — Identidade Visual e Experiência Analítica (29/08/2026) — FECHADA

### Adicionado
- **ADR-038**: padronização de motor de gráficos — Altair (padrão
  estatístico) + Plotly (grafo de rede e radar, complemento cirúrgico).
- **ADR-039**: Landing page consome dados agregados via API em runtime
  (emenda ao ADR-036) — fallback estático obrigatório, timeout 3s.
- **`dashboard/theme.py`**: design system unificado — paleta como
  constantes únicas no lado Python (navy/verde/dourado), CSS expandido
  (chrome, tabs, dataframes, expanders, inputs, sidebar), `cabecalho_pagina()`
  (kicker mono + título + lede), `aplicar_identidade()` re-exportado
  para backward compat.
- **`dashboard/charts.py`**: biblioteca de builders tematizados —
  `barras_ranking`, `serie_mensal`, `barras_vert` (Altair), `radar_risco`,
  `grafo_rede` (Plotly).
- **`tests/dashboard/test_apptest.py`**: 15 AppTest smoke tests — todas
  as 11 páginas + fluxo busca→seleção (02/05/06/08).

### Alterado
- **Migração de gráficos default para `charts.py`**: `grafico_mensal`
  (02–05), `07_anomalias.py`, `06_rede.py`, radar de `08_ml.py`,
  `11_analises.py` — zero `st.bar_chart`/`st.line_chart` remanescente.
- **`pyproject.toml`**: `plotly>=5.22.0` no extra `dashboard`
  (ADR-006 — nunca no Dockerfile).
- **Página 06 (rede)**: grafo interativo Plotly (hover/zoom/pan)
  substituindo matplotlib, sobre NetworkX layout (ADR-030 preservado).
- **Página 08 (ML)**: radar Plotly (`radar_risco`) substituindo
  matplotlib `#e74c3c` — agora usa paleta verde (`#187A52`).
- **`matplotlib`** restrito à exportação PDF de tabelas em `ui.py`
  (único uso remanescente, ADR-038 item 5).
- **Landing dinâmica** (`site/index.html`): Panorama agora busca
  `/api/agregacoes/por-uf` e `/por-partido` em runtime com fallback
  estático e timeout 3s (ADR-039 — emenda ao ADR-036). Se a API
  estiver indisponível, o HTML estático permanece visível.

### Corrigido
- **`deploy.yml`**: backup/restore de `data/silver` e `data/gold` antes
  do `git reset --hard` — impede perda do DuckDB e dados MinIO durante
  o deploy.
- **`pipeline/Dockerfile` + `docker-compose.yml`**: extra `analytics`
  incluído no build do `airflow-scheduler` (`.[pipeline,analytics]`) e
  volume `./analytics` montado — corrige ausência de `scikit-learn`/
  `networkx` que impedia a execução das ondas de ML (ondas 2–4),
  resultando em tabelas Gold (`expense_outliers`, `network_*`,
  `risk_scores`, `politician_similarity`) ausentes e HTTP 503 nos
  endpoints de rede, risco e agent/context.
---

## Sprint 10 — Despesas por fornecedor com filtros temporais (26/08/2026)

### Adicionado
- **Endpoint `GET /fornecedores/{cnpj_cpf_valor}/gastos`**: despesas recebidas
  por um fornecedor, com o parlamentar pagador. Espelho de `listar_gastos`
  na direção fornecedor→parlamentar. Filtro opcional `?ano=` sobre
  `dim_data.ano`. Paginação padrão (100 itens/página).
- **Schema `GastoFornecedorItem` + `GastosFornecedor`**
  (`api/schemas/fornecedores.py`): contrato de resposta com data, ano, mês,
  tipo_despesa, dados do parlamentar e valores.
- **UI helpers** (`dashboard/ui.py`): `filtro_periodo(df, key_prefix)` —
  multiselects de ano e mês lado a lado (todos marcados por padrão);
  `grafico_mensal(df)` — gráfico de barras do total por mês (AAAA-MM).
- **Páginas 02-05** atualizadas: filtros ano/mês e gráfico de barras
  mensal em parlamentar, partido, estado e fornecedor.

### Corrigido
- **Página 05 (fornecedor)** agora consome `/gastos` em vez de
  `/parlamentares` — despesas com filtro ano/mês e gráfico, derivando os
  parlamentares via agregação (antes endpoint indisponível sem dados).

---

## Redesign visual, análises agregadas e correção do fluxo de ML (26/08/2026)

### Adicionado
- **Landing institucional** (`site/index.html`): vitrine estática servida pelo
  nginx em `/`, com identidade editorial (DM Sans/IBM Plex Mono, paleta
  navy/verde/dourado), seção "Panorama" com barras reais do Gold e CTA para o
  dashboard. O Streamlit moveu-se para `/app/` (`--server.baseUrlPath`,
  healthcheck e rotas nginx atualizadas).
- **Endpoints de agregação** (`GET /agregacoes/por-uf|por-partido|
  top-parlamentares|no-tempo`): GROUP BY sobre o Gold (ADR-026) com schemas
  `extra="forbid"` — sustentam os gráficos do dashboard.
- **Página "Análises"** no dashboard (`11_analises.py`): quatro gráficos Altair
  na identidade visual (gastos por UF, por partido, série mensal e top
  parlamentares).
- **Tema do dashboard**: `.streamlit/config.toml` com a paleta da landing +
  `aplicar_identidade()` injetando tipografia/cartões nas 10 páginas.

### Corrigido
- **Ondas de ML nunca executavam (ADR-035):** o DAG encadeava só
  bronze→silver→gold(dbt) e ninguém invocava as cargas que populam
  `ml_staging` — Gold analítico (`expense_outliers`, `network_*`,
  `risk_scores`) nascia vazio em toda execução; Anomalias/Rede/Risco zerados.
  DAG agora roda gold_core → `executar_analytics`
  (`pipeline/analytics_stage.py`) → gold_analytics, com guardrail
  `alertar_analytics_vazio`. Backfill aplicado: 2.418 outliers, 5.803 arestas,
  432 risk_scores.

---

## Segurança — Hardening pós-auditoria (25/08/2026)

### Segurança
- **Console MinIO removida do proxy público:** `location /minio/` publicava a
  console administrativa do object storage (login com credenciais root) para a
  internet, anulando o bind local `127.0.0.1:9001`. Acesso operacional agora é
  exclusivamente via SSH tunnel (`nginx/default.conf`, `nginx/bootstrap.conf`).
- **Rate limit por IP no nginx:** `limit_req` (10r/s, burst 20, nodelay) e
  `limit_conn` nas rotas `/api/`, `/docs`, `/openapi.json` e dashboard — mitiga
  brute force e DoS de aplicação.
- **Headers de segurança** com flag `always`: HSTS (1 ano, includeSubDomains),
  `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`,
  `Referrer-Policy: strict-origin-when-cross-origin`.
- **WebSocket do Streamlit:** `proxy_read_timeout` de 86400s (24h) → 60s; o
  ping nativo do Streamlit (30s) mantém a conexão viva — fecha vetor slowloris.
- **Containers não-root:** imagens da API e do dashboard criam usuário dedicado
  (uid 10001) em vez de rodar como root.
- **`no-new-privileges:true`** em todos os serviços do compose (antes só o
  MinIO tinha).
- **Volume da API read-only:** `./data:/app/data:ro` — a fronteira de leitura
  do ADR-026 vale também no mount; nem sob RCE o container altera o Gold.
- **Env mínimo por serviço:** a API lê `.env.api` e o dashboard `.env.dashboard`
  (templates commitados). O dashboard não recebe mais `CGU_API_KEY`,
  `CPF_HMAC_SECRET_KEY`, `POSTGRES_PASSWORD` nem credenciais Airflow — RCE no
  Streamlit não vira comprometimento total de segredos.
- **Admin do Airflow sem senha na linha de comando:** entrypoint custom que
  passava `--password "$AIRFLOW_ADMIN_PASSWORD"` (visível em `ps aux`) foi
  substituído pelo mecanismo oficial da imagem (`_AIRFLOW_DB_MIGRATE` +
  `_AIRFLOW_WWW_USER_CREATE/_AIRFLOW_WWW_USER_USERNAME/PASSWORD/EMAIL`);
  criação idempotente e falhas visíveis. `AIRFLOW_ADMIN_EMAIL` configurável.
- **Rotação de segredos em HML** executada antes do deploy (console MinIO
  estava pública → credenciais tratadas como comprometidas): MinIO root,
  Postgres, admin Airflow e Fernet key renovados com CSPRNG na própria VPS;
  E2E verde pós-rotação. PRD aguarda este deploy.

### Adicionado
- **`API_DOCS_ENABLED`** (env, default `true`): desabilita `/docs`, `/redoc` e
  `/openapi.json` em produção para não autodocumentar a superfície de ataque.
  `api/main.py` expõe factory `criar_app()`; testes cobrem os dois estados.
- **`.env.api.example` / `.env.dashboard.example`:** templates dos ambientes
  mínimos por serviço.

### Corrigido
- **Overlay HML (`docker-compose.hml.yml`):** porta 18080 publicada
  simultaneamente no `airflow-webserver` e no `airflow-scheduler` — conflito de
  bind quando ambos sobem; bloco removido do scheduler.

---

## Pós-Sprint 9 — Hotfix em produção

### Corrigido
- **Busca por ID cru em `08_ml.py` e `06_rede.py` (reportado como bug de
  UX):** as duas páginas exigiam que o usuário informasse o
  `id_parlamentar` numérico diretamente (`st.number_input`), sem busca
  por nome — inconsistente com o padrão já estabelecido em
  `02_parlamentar.py`/`05_fornecedor.py`, e causava erro genérico
  (`Erro na consulta: Parlamentar {id} não encontrado`) para qualquer ID
  que o usuário não soubesse de cor. Corrigido substituindo o
  `number_input` pelo mesmo fluxo de busca+seleção (nome/UF/partido →
  `st.selectbox`) já usado em `02_parlamentar.py`, reaproveitando
  `client.listar_parlamentares` — sem endpoint novo. `08_ml.py` usa a
  sidebar (`ml_*` como prefixo de `session_state`, isolado das outras
  páginas); `06_rede.py` idem (`rede_*`), aplicado dentro da aba "Rede
  do parlamentar" (a aba "Comunidades" não depende de ID). Varredura
  completa por `number_input` no restante de `dashboard/pages/` não
  encontrou mais ocorrências do padrão. Sem novo ADR — alinhamento de UX
  a um padrão já em produção, não decisão arquitetural nova.

- **`KeyError: None` em `dashboard/pages/05_fornecedor.py`:** o seletor de
  fornecedor (`st.selectbox(..., key="forn_sel")`) é precedido, no fluxo de
  nova busca, por `st.session_state["forn_sel"] = None` — reset válido do
  Streamlit para forçar seleção vazia após uma nova busca, já usado com
  segurança em `02_parlamentar.py`. Diferente de `02_parlamentar.py`,
  porém, `05_fornecedor.py` não tinha a guarda `if sel is None: return
  None` após o `st.selectbox`, então `opcoes[sel]` explodia com
  `KeyError: None` no primeiro render pós-busca (antes do usuário
  interagir com o dropdown). Auditados os demais `selectbox` do
  dashboard (`03_partido.py`, `04_estado.py`) — não usam esse padrão de
  reset via `key`, não afetados. Corrigido replicando a guarda já
  validada em produção em `02_parlamentar.py`. Sem teste de regressão
  automatizado ainda — o projeto não usa `streamlit.testing.AppTest` para
  as páginas (`tests/dashboard/` cobre `client.py`/`ui.py`, não as
  páginas); registrado como pendência no BACKLOG.
- **Documentação retroativa — `.gitattributes` (commit `1b54475`):** o
  fix de CRLF nos scripts shell (`nginx/entrypoint.sh` crashava com
  `exit 127` no rebuild via checkout Windows) foi commitado sem entrada
  correspondente aqui, apesar do próprio `.gitattributes` referenciar
  "Ver CHANGELOG". Registrado agora: `.gitattributes` (`*.sh text
  eol=lf`) garante LF em todo `.sh` versionado, eliminando a
  reintrodução de CRLF em checkouts Windows.
- **Decimal serializado como string em JSON:** campos monetários da API
  (`valor_liquido`, `valor_glosa`, `valor_liquido_total`, `total_gasto`)
  eram tipados como `Decimal` puro nos schemas Pydantic; o Pydantic v2
  serializa `Decimal` para JSON como string (`"150.30"`), não número
  (`150.3`). Quebrava `dashboard/pages/02_parlamentar.py` em produção
  (`ValueError: Unknown format code 'f' for object of type 'str'` em
  `formatar_moeda`) e, de forma latente, `05_fornecedor.py` e
  `07_anomalias.py`. Corrigido com o novo tipo `Moeda`
  (`api/schemas/_common.py`, `PlainSerializer` no modo JSON) aplicado em
  `api/schemas/parlamentares.py`, `anomalias.py` e `fornecedores.py`.
  `Decimal` continua sendo o tipo interno; apenas o encoder JSON da API
  passa a emitir número. Sem impacto de precisão, sem novo ADR (correção
  de implementação, não reabertura de decisão arquitetural).
---

## Sprint 9 — Deploy + Documentação — FECHADA

### Adicionado
- **ADR-034** — execução diária do pipeline via `systemd timer` na VPS Oracle
  (Opção B); GitHub Actions restrito a CI (sem CD).
- **`ci.yml`** (substitui `pipeline.yml` placeholder) — Gitleaks + Ruff +
  `pytest --cov` com gate 80% em PR/push em `develop`/`main`. No CI o Airflow
  existe → `test_dag.py` roda como barreira real (379 testes esperados).
- **`scripts/run_pipeline_daily.sh`** — sobe perfil `pipeline` (postgres +
  scheduler), healthcheck `list-import-errors`, unpause explícito, trigger com
  `run_id` determinístico, polling via `list-runs --output json` (compatível
  com Airflow 2.9), `down` garantido no trap EXIT.
- **`infra/observatorio-pipeline.service`/`.timer`** — oneshot às 03:00
  America/Sao_Paulo, `Persistent=true`.
- **Gate 3 — Ruff estrito:** habilitados `I`, `W292`, `UP017/UP035/UP037`;
  auto-fix aplicado (113 correções). Deferidos: `E501` (massivo), `B904/B905`
  (semânticos).
- **Gate 4 — Documentação:** `README.md` §II.6 (observabilidade) e §III
  (case com dados reais), `docs/guia_deploy_operacao.md`, healthchecks no
  `docker-compose.yml`.

### Corrigido
- **`pipeline_dag.py::_executar_gold`** — `NameError` latente: o snippet do
  subprocesso dbt usava `json.dumps`/`sys.path` sem importar `json`/`sys`
  (quebraria o Gold em produção). Import adicionados ao snippet.
- **Duplicação de agendamento (Gate 2):** o DAG tinha `schedule="@daily"`
  simultaneamente ao timer `systemd` — dois relógios independentes disparando
  o mesmo pipeline (scheduler interno do Airflow + timer externo), causando
  execuções concorrentes na primeira tentativa de backfill em produção.
  Corrigido para `schedule=None` — agendamento passa a ser **exclusivamente
  externo** via `observatorio-pipeline.timer` (ADR-034). `test_dag.py`
  atualizado para refletir o novo contrato (`schedule_interval is None`).
- **Reconciliação de cobertura:** medição anterior de 87% (pós-fixes E2E
  HML) era resultado de `.coverage` acumulado/sujo entre execuções.
  Medição limpa (`rm -f .coverage` + suíte completa) no commit `61c4c66`:
  **374 passed, 93,53% cobertura** — valor de referência para o fechamento
  da sprint.
- **`pipeline_runs` vazio em produção (ADR-019):** a Bronze grava o
  controle no MinIO (storage MinIO, ADR-007), mas o dbt Gold lia o glob
  local `data/bronze/...` → 0 arquivos. Fix: `httpfs` + secret S3 no
  `profiles.yml` (endpoint SEM scheme — DuckDB 1.0.0 quebra URL com
  `http://`) e `get_dbt_vars()` injetando `bronze_pipeline_runs_dir` S3
  quando `MINIO_ENDPOINT` configurado.
- **Gold falha sem dados CGU:** `_garantir_silver_cgu_vazio` cria
  `silver_cartao`/`silver_emenda` vazias (schema de `schemas_silver.py`)
  quando a CGU não retorna dados — o dbt build falhava com "table does not
  exist".
- **Deploy:** `chmod +x scripts/run_pipeline_daily.sh` no passo 4/6 do
  `deploy.sh` (unit sem prefixo `bash` → 203/EXEC sem o bit).
- **SELinux (Oracle Linux):** systemd falhava com 203/EXEC mesmo com o bit
  +x (contexto `user_home_t`). `chcon -t bin_t` no script.
- **Permissões de dados:** `chmod -R a+rwx data/` para o container airflow
  (uid 50000) escrever no DuckDB da Gold (dono `opc`, uid 1000).

### Adicionado (fechamento)
- **Ambiente HML portado** (`docker-compose.hml.yml`, `config.hml/`,
  `.env.hml.example`, `scripts/run_hml_e2e.sh`) da branch `hml` órfã para
  `develop`, com isolamento corrigido (`*_ENV_FILE` → `.env.hml`).

Resultado da Sprint 9 (verificado por auditoria direta em `61c4c66` +
fixes até `9ad47c2`): **Gates 1–5 concluídos e comprovados** (CI real,
Ruff estrito **374 passed/93,53% cobertura**, README/guias completos, TLS
ao vivo, execução diária via systemd). **Gate 2 fechado em 25/08:** timer
`enabled`/`active (waiting)`, execução via systemd `SUCCESS` (run_id
`4e52260e`, 1676s), `pipeline_runs` populado via MinIO/S3 —
`GET /api/pipeline/status` → `{"total":3}` (linha nova no topo);
`GET /api/agent/context` → `pipeline.run_id=4e52260e` com dados novos na
Gold (`total_gasto` 608.742.032 → 608.821.853). **Sprint 9 FECHADA.**

---

## Sprint 8 — Testes e Qualidade — FECHADA

### Adicionado
- **`tests/pipeline/test_gold_contracts.py`** — cobertura de todos os contratos
  Pydantic Gold, com casos válidos e campos obrigatórios; `pipeline/gold.py`
  alcançou 100% de cobertura.
- **`tests/pipeline/test_storage.py`** — Local/MinIO fake, deduplicação mensal
  e anual, arquivo de controle e seleção de backend; `storage.py` alcançou 99%.
- **Gates locais** — Ruff no extra `dev` (`python -m ruff check .`) e
  `fail_under = 80` no coverage, agora incluindo `dashboard`.

### Corrigido
- Imports não utilizados e nomes mortos apontados pelo conjunto inicial do
  Ruff, preservando o comportamento dos testes existentes.

### Segunda entrega
- **Watermark** — cobertura dos stores JSON, namespace e Airflow fake (import
  lazy e serialização), sem depender da instalação opcional do Airflow.
- **Pseudonimização** — regressões para CPF vazio, chave HMAC ausente e lotes
  sem CPF, que não devem consultar segredo.
- **Senado e API** — carga Bronze→Silver vazia/delegada e tradução uniforme de
  indisponibilidade da Gold em HTTP 503 nas rotas individuais de parlamentares
  e fornecedores.

Recorte validado: **57 passed**; os cinco módulos priorizados desta etapa
atingiram 100% de cobertura.

### Terceira entrega (gate consolidado de fechamento)

Suíte completa reexecutada com `.coverage` limpo — **374 passed, 1 skipped
(Airflow)** e cobertura global de **93,58%** (0:18:31). `anomalies.py`
confirmado em 100%: o valor de 87% anteriormente registrado era artefato de
medição (`.coverage` acumulado de execuções anteriores), não uma lacuna real —
os testes de fronteira/persistência já cobriam os ramos listados.

Resultado da Sprint 8: **374 passed, 1 skipped (Airflow)**, cobertura
global **93,58%** (0:18:31). O conjunto estrito de regras de estilo/import
ordering do Ruff foi conscientemente postergado para uma migração própria
(item de backlog explícito).

### Itens aceitos e deferidos (registro explícito de fechamento)
- **Ruff estrito (import ordering/estilo)** — conjunto `E4/E7/E9/F` aplicado;
  regras de estilo/`I` (import ordering) **deferidas como item de backlog**
  (migração própria, não ficam como observação solta desta sprint).
- **`pipeline/storage.py` em 99%** (1 ramo parcial, `188->190`) — **aceito**;
  acima do limiar global, não exige 100%.
- **`dashboard/ui.py` em 62%** — **aceito** (acima do limiar global de 80%);
  cobertura de utilitários de exportação fica como dívida registrada no backlog.
- **`dashboard/app.py` em 0%** — entrypoint Streamlit (`if __name__ ==
  "__main__"`), não importado por testes; característica normal, não é lacuna.
- Nenhum ADR novo necessário — sem decisão arquitetural, apenas qualidade/teste.

### Fechamento da Sprint 8
**Sprint 8 — DONE / QA APPROVED.** Testes e qualidade: contratos Gold (100%),
persistência Parquet (99%), watermark/pseudonimização/Senado/routers/anomalias
(100%), gates locais de Ruff (`dev` extra) e coverage (`fail_under = 80` com
`dashboard` no source). **374 testes verdes, 1 skip Airflow, 93,58% de
cobertura global** em medição limpa (0:18:31). Commit de fechamento
(progresso + encerramento): `fdad9c0`. ADRs vigentes: 001-033.

---

## Sprint 7 — Dashboard (Streamlit) — FECHADA

### Adicionado
- **`dashboard/client.py`** — cliente HTTP da API REST (RF-05, ADR-026):
  um método por endpoint (`/parlamentares`, `/fornecedores`, `/anomalias`,
  `/rede`, `/qualidade`, `/pipeline/status`, `/agent/*`), com `ApiError`
  (erro de negócio com `detail`) e `ApiIndisponivel` (rede offline). A base
  URL vem de `API_URL` (config ADR-008, default `http://localhost:8000`).
- **`dashboard/ui.py`** — componentes reutilizáveis: `formatar_moeda`
  (pt-BR), `carregar_com_feedback` (spinner + erro amigável), `estado_api`,
  `metricas_seguras` e `tabela_exportavel` (CSV/Excel/PDF, RF-08).
- **`config/dashboard.yaml`** + `DashboardSettings` (`pipeline/config.py`) —
  fonte única de configuração do dashboard (ADR-008): título, base URL via
  env var, timeout e formatos de exportação.
- **Página 01 (Visão Geral)** — `dashboard/app.py`: KPIs globais (total
  gasto, transações, fornecedores, parlamentares, anomalias), períodos com
  dados, status dos serviços e execuções recentes do pipeline (RF-12).
- **Página 02 (Parlamentar)** — perfil SCD2 + despesas com filtro por ano.
- **Páginas 03/04 (Partido/Estado)** — agregação de parlamentares por
  partido/UF com total gasto.
- **Página 05 (Fornecedor)** — perfil + top parlamentares (ADR-011/033:
  CNPJ claro, CPF pseudonimizado).
- **Página 06 (Rede)** — grafo parlamentar-fornecedor (NetworkX) + 
  comunidades (ADR-030).
- **Página 07 (Anomalias)** — agregados por ano/critério + lista com
  threshold de z-score (ADR-002).
- **Página 08 (ML/Risco)** — scores de risco (radar, ADR-029), risk index e
  top fornecedores via `/agent/parlamentar/{id}` (ADR-032).
- **Página 09 (Qualidade)** — Data Quality Report do Gold (ADR-033).
- **Página 10 (Metadados)** — catálogo de fontes e execuções (RF-12).
- **`tests/dashboard/`** — 20 testes do client (rotas, erros, base URL) e
  dos utilitários de UI.
- **`pyproject.toml`** — extra `dashboard` com `openpyxl`/`matplotlib`;
  `[tool.setuptools.packages.find]` declarado (flat-layout).

### Resultado
Suíte completa: **336 passed, 1 skipped** (20 novos do dashboard + 316
anteriores). Dashboard validado com `AppTest` contra o DuckDB dev (dados do
E2E real): KPIs com dados reais (total gasto R$ 4,5M, 8.983 transações),
perfil/risco de parlamentar real, DQ report e execuções.

### Auditoria técnica (gates de revisão) — Sprint 7
Correções de robustez/segurança/performance após revisão de Tech Lead:

- **Gate 1 — HTTP client (`dashboard/client.py`):** corpo 2xx não-JSON
  vira `ApiError` (antes `JSONDecodeError` escapava para o Streamlit); retry
  limitado para transitórios (5xx/rede, GET idempotente) — 4xx NUNCA é
  retried (contractual); limite de tamanho de resposta (`resposta_max_bytes`,
  config ADR-008); mensagens de erro amigáveis sem expor URL interna.
- **Gate 2 — Exportações (`dashboard/ui.py`):** Excel/PDF limitados a
  `exportacao_max_linhas` (config) com aviso de truncamento — CSV mantém o
  dataset completo; evita DoS de memória/CPU com datasets grandes.
- **Gate 3 — Rede/NetworkX:** página 06 limita arestas/nós renderizados
  (`_MAX_ARESTAS`/`_MAX_NOS_COMUNIDADE`); **API `/rede/comunidades` ganhou
  `limite_nos`** (default 200, teto 1000, enforced no SQL via
  `row_number() over (partition by comunidade_id, periodo order by pagerank
  desc)`) — o payload nunca explode com grafos reais.
- **Gate 4 — CNPJ em URL:** `_codificar_path` faz URL-encode de segmentos de
  path (`/` de CNPJ mascarado não quebra a rota); regressão para CNPJ
  mascarado/espaços.
- **Gate 5 — E2E real:** `tests/dashboard/test_integracao_api.py` sobe a
  FastAPI real (uvicorn em subprocesso, socket TCP) sobre DuckDB Gold
  semeado e conecta o `ApiClient` via HTTP real — SEM mock de resposta.
  8 cenários (parlamentares, perfil/gastos, agent/risco, contexto, fornecedor,
  anomalias/qualidade, 404→`ApiError`, comunidades com limite).
- **Dívida registrada (não resolvida pela Sprint 7):** autenticação/TLS
  permanecem pendentes (ADR-007) — o dashboard amplia a superfície da API;
  proteger em deploy público (VPN/reverso TLS) antes de expor fora de
  rede confiável. Item no BACKLOG.

### Resultado da auditoria
Suíte completa: **349 passed, 1 skipped** (13 novos dos gates: 8 E2E HTTP +
5 robustez + anteriores). `tests/api/` 58 passed (limite_nos compatível).

### Fechamento da Sprint 7
**Sprint 7 — DONE / QA APPROVED.** Dashboard Streamlit completo: 10 páginas
(visão geral, parlamentar, partido, estado, fornecedor, rede, anomalias,
ML/risco, qualidade, metadados), cliente HTTP (RF-05), exportações
CSV/Excel/PDF (RF-08), config externa via `config/dashboard.yaml` (ADR-008).
Auditoria técnica (Gates 1-5) concluída: client HTTP robusto, exportações
com teto, rede limitada na API e no dashboard, CNPJ URL-encoded, E2E HTTP
real sem mock. **349 testes verdes** (1 skip Airflow, mesmo padrão da
Sprint 6.5). Dívida técnica registrada e não bloqueante: autenticação/TLS
pendentes (ADR-007, a resolver na Sprint 9). Commit de fechamento:
`bdf1cb3`. ADRs vigentes: 001-033.

---

## Sprint 6.5 — Validação End-to-End (manutenção estrutural) — FECHADA

### Adicionado — Validação E2E real (Bronze→Silver→Gold com APIs reais)
- `scripts/run_e2e_local.py`: runner completo em modo validação (`limite 2`,
  watermark em namespace `validacao:`, `--reset` para rebuild determinístico).
  Exercita a cadeia ponta-a-ponta com as quatro fontes e `dbt build` completo
  no subprocesso.
- Corretivos encontrados na validação real (com regressões):
  - **BUG-007** — coluna de texto toda nula (Câmara `nome_parlamentar`)
    era inferida `INTEGER` no DuckDB ao criar a tabela, derrubando o INSERT
    do Senado (`ConversionException`). `silver.py::_criar_tabela_se_necessario`
    normaliza colunas `object` → `string` (VARCHAR) na inferência.
  - **BUG-008** — cartões CGU (2012-2013) rejeitados por limite de sanidade
    do parser e gate Pandera; limites ajustados para 2012 (`normalize.py`,
    `quality.py`). Transações pré-2015 no Gold seguem para `fact_cartao_cpgf_
    quarantine` (horizonte `dim_data` 2015-2035 — limitação conhecida).
  - **BUG-009** — `ml_staging` ausente quebrava o `dbt build` completo
    (ADR-026, escrita exclusiva dos scripts de ML); o runner cria o schema
    vazio antes do build (mesmo contrato do selo de contrato).
  - **BUG-010** — `pipeline_runs` Gold vazio (glob `bronze_pipeline_runs_dir`
    resolvido relativo ao cwd, não ao arquivo do banco) e consolidação de
    arquivos com `fontes_com_erro` de tipos mistos (`INTEGER[]` legado vs
    `VARCHAR[]`). `dbt_project.yml` com caminho relativo ao repo root;
    `pipeline_runs.sql` com `union_by_name = true` + `cast(... as varchar[])`.
  - **BUG-011** — runner E2E: `import json`/`import sys` faltantes no
    subprocesso do build e `→` incompatível com cp1252 no `--reset`.
- Resultado da validação: Bronze `success` (4 fontes), Silver Câmara 9.350 +
  Senado 63.874 despesa / parlamentar 514+162 / cartão ~120k / emenda 45.799,
  Gold `dbt build` PASS=224 ERROR=0, `pipeline_runs` 12 linhas no dev.

### Corrigido (alinhamento documental de segurança — BUG-DOC-001)
- **README/PROJECT_CONTEXT/ADR-004 alinhados ao ADR-033.** A documentação
  ainda afirmava que o CPF era pseudonimizado "antes de qualquer persistência
  — inclusive na Bronze" (postura do ADR-004 original). ADR-033 mudou a
  fronteira para a Silver: a Bronze mantém o CPF bruto equivalente-público
  sob acesso restrito, e Silver/Gold/API só expõem o hash. Corrigidos
  `README.md §II.5`, `PROJECT_CONTEXT.md` (RF-06 + RNF Segurança/LGPD) e a
  redação do ADR-004 (Status/Decisão) com a nota de refinamento pelo ADR-033.

### Segurança (CWE-798 — resolução da pendência de rotação/histórico)
- **Varredura do histórico concluída (872 blobs):** o único secret
  versionado foi uma Fernet key curta (13 chars, inválida como Fernet) no
  `docker-compose.yml` — nenhuma senha real, chave CGU ou
  `CPF_HMAC_SECRET_KEY` esteve em commits. **Decisão: não reescrever o
  histórico** (sem valor de exploração; force-push sem benefício).
- **Gitleaks no CI:** job `secret-scan` em `.github/workflows/pipeline.yml`
  (dispara em `workflow_dispatch` + `pull_request`) com `.gitleaks.toml`
  próprio — regra extra para Fernet key e campos de secret do projeto
  (`CPF_HMAC_SECRET_KEY`, `CGU_API_KEY`, `MINIO_ROOT_PASSWORD`,
  `POSTGRES_PASSWORD`, `AIRFLOW_FERNET_KEY`, `AIRFLOW_ADMIN_PASSWORD`),
  allowlist de placeholders. Previne regressão da CWE-798.
- **Rotação documentada:** valores que já estiveram em repositório público
  tratam-se como comprometidos — gerar nova Fernet key
  (`Fernet.generate_key()`) e substituir no `.env`; mesma regra para
  `CGU_API_KEY`/`CPF_HMAC_SECRET_KEY` caso alguma cópia do `.env` com
  valores reais tenha sido compartilhada.

### Status final da sprint (QA approved)
**Sprint 6.5 — DONE / QA APPROVED.** Functional PASS · Integration PASS ·
E2E real PASS · Data Quality (Gold 224/0) PASS · Security Secret Audit
(872 blobs + teste de controle 3/3) PASS · Regression (316 passed + 1 skipped) PASS ·
Documentation PASS · Working tree CLEAN.
Recomendação de hardening (fora da sprint, monitorar na Sprint 9 quando o
CI real entrar): garantir proteção da branch `develop` exigindo o job
`secret-scan` (Gitleaks) como check obrigatório em qualquer caminho de
merge/commit — hoje ele dispara em `workflow_dispatch` + `pull_request`.

### Corrigido (corretivos do prompt de QA)
- **BUG-001 — progressão incremental da Bronze presa em reextração.** A
  execução incremental avançava para o período seguinte ao watermark mesmo
  quando ele ainda não existia (mês/ano futuro): a fonte só era reextraída
  quando o novo período já "existia" (senão nada era produzido e o watermark
  nunca se consolidava). `pipeline/bronze.py` ganhou `_proximo_mes_competencia`
  e `_proximo_ano_competencia`: o período seguinte ao watermark é extraído
  **apenas se já existe** (≤ mês/ano da execução); caso contrário o período
  corrente é reextraído (republicação — a dedup por chave absorve).
  `run_pipeline(..., execution_timestamp)` para testes determinísticos.
  Regressão: `test_incremental_camara_avanca_mes_seguinte_ao_watermark`,
  `test_incremental_camara_reextrai_mes_corrente_quando_proximo_nao_existe`,
  `test_incremental_emendas_reextrai_ano_corrente_sem_ano_futuro`.
- **BUG-003 — Silver não idempotente por chave de negócio.** Re-execuções
  duplicavam registros (`cod_documento`-novo) ao invés de substituir.
  `pipeline/silver.py::escrever_validos_duckdb` virou **UPSERT por chave**:
  DELETE das linhas já consolidadas (`USING tmp_validos` na chave de negócio)
  seguido de INSERT — correções de registro refletem sem duplicar. Regressão:
  `test_reexecucao_mesma_chave_upsert_nao_duplica`,
  `test_correcao_de_registro_em_reexecucao_reflete`.
- **BUG-004 — Silver sem migração de schema legado.** Tabela criada por
  versão anterior (menos colunas) falhava/desalinhava o INSERT posicional.
  `pipeline/silver.py::_criar_tabela_se_necessario` agora adiciona as colunas
  novas do DataFrame via `ALTER TABLE ADD COLUMN` (tipo inferido pelo DuckDB)
  e todos os INSERTs (`escrever_validos_duckdb`, `escrever_quarentena_duckdb`,
  `escrever_dedup_removidas_duckdb`, `persistir_qualidade_report`) passaram a
  ser **por nome** (`_insert_por_nome`) — mapeamento campo-a-campo, nunca
  posicional. Regressão: `test_migracao_de_schema_em_tabela_legada` (contrato
  com banco de schema legado).
- **BUG-005 — `fontes_com_erro` tipada como string na API.** A Bronze grava a
  lista de fontes com erro como `LIST(VARCHAR)`; o schema `api/schemas/
  pipeline.py` declarava `str | None` (a API recebia a lista sem serializar) e
  o ramo vazio de `pipeline_runs.sql` usava `cast(null as varchar)`,
  incompatível com a lista do Parquet no MERGE incremental. Corrigido para
  `list[str] | None` e `cast(null as varchar[])`; seeds e asserções de
  `tests/api` atualizados (ex.: `["camara"]`, `["senado", "cgu_emenda"]`).
- **BUG-006 — limite do endpoint `GET /pipeline/status`.** O `limite` já está
  dentro do teto configurado (`Query(ge=1, le=config.limite_maximo)`),
  confirmado e coberto por `test_limite_de_execucoes`.

### Adicionado (ADR-033)
- **ADR-033 — pseudonimização de CPF movida da Gold (plugin UDF) para a
  Silver.** O plugin `pipeline/gold/hmac_udf.py` (UDF `hmac_sha256_cpf`
  registrada no `profiles.yml`) foi **removido**; o Gold agora apenas repassa
  o valor já hasheado pela Silver (`pipeline/pseudonymize.py`:
  `pseudonymize_cpf`/`pseudonymize_cpf_column`). CPF é hashado uma única vez
  na Silver com a chave de `EnvSettings.cpf_hmac_secret_key` (leitura
  preguiçosa — cargas CNPJ-only não exigem env); o Gold faz JOIN por igualdade
  (sem hash-de-hash, evita re-pseudonimização inconsistente). Seeds dos testes
  Gold carregam o hash, preservando as asserções de dimensão. O transform de
  estabelecimento (transparência) também passa a pseudonimizar CPF.
- **Condições de acesso ao Bronze registradas no ADR-033 (BUG-002):**
  acesso restrito **satisfeito** (MinIO apenas em `127.0.0.1:9000/9001`,
  rede interna `observatorio-net`, `no-new-privileges`) e **criptografia em
  repouso do MinIO NÃO implementada** — registrada como dívida consciente em
  item explícito do `BACKLOG.md` (Sprint 6.5).

### Movido
- **Módulos analíticos realocados de `pipeline/` para `analytics/`**
  (padrão canônico do `PROJECT_CONTEXT.md §6`, que já previa o pacote como
  destino dos módulos analíticos — scaffold morto agora povoado):
  - `pipeline/analytics.py` → `analytics/parliamentarians/analytics.py` (Onda 1)
  - `pipeline/risk.py` → `analytics/parliamentarians/risk.py` (Onda 4)
  - `pipeline/anomalies.py` → `analytics/anomalies/anomalies.py` (Onda 2)
  - `pipeline/network.py` → `analytics/network/network.py` (Onda 3)
  - `pipeline/features.py` → `analytics/features.py` (contrato Feature Store, ADR-028)
  - `git mv` (histórico preservado); imports internos (`risk`→`analytics.parliamentarians.analytics`, demais→`analytics.features`), docstrings e comentários ativos sincronizados (SQL do Gold, `sources.yml`, `schema.yml`, `feature_store/registry.yaml`, `pipeline/config.py`, `docs/architecture/arch_pipeline.md`). Registros históricos (ADR/BACKLOG/CHANGELOG) preservados.
- **Removida referência a `pipeline/pipeline.py`** (entrypoint inexistente) da árvore §6 — os entrypoints reais são o DAG (`pipeline/dags/pipeline_dag.py`) e `scripts/run_e2e_local.py`.
- **Árvore §6 atualizada**: `analytics/` documentado com a estrutura real; `pipeline/` sem os módulos analíticos; suíte **306 testes verdes** (230 pipeline + 58 API + 18 integração) após a realocação.

### Adicionado (fechamento Sprint 6.5)
- **`tests/pipeline/test_dag.py` — import-test do DAG com Airflow `DagBag`**
  (sem subir o scheduler): valida o parsing de `pipeline/dags/pipeline_dag.py`,
  a estrutura de dependências (ordem Bronze→Silver→Gold), a configuração do
  DAG (`@daily`, sem catchup, tags) e a integridade XCom (`executar_silver`
  consome o `run_id` de `executar_bronze`). O módulo é importado via
  `pytest.importorskip("airflow")` — o Airflow é optional-dependency (extra
  `pipeline`), então em dev local sem o extra o teste é pulado; em
  CI/containers com o extra instalado vira barreira real.
- **Fechamento da Sprint 6.5**: suíte completa **308 passed** (232 pipeline +
  58 API + 18 integração), sem regressões.

---

## Sprint 6 — API (FastAPI / Onda 4 — agent-ready ADR-032)

### Adicionado
- **Onda 4 — endpoints agent-ready RF-05** (`tests/api/test_agent.py`, 8 testes;
  selo 14→18; suíte 276→**288**): `/agent/parlamentar/{id}` (perfil vigente do
  SCD2 + métricas §8 `total_gasto`/`gasto_medio`/`num_transacoes`/
  `num_fornecedores`/`valor_maximo`/`valor_mediano`/`percentil_95` +
  `hhi_recente`/`hhi_periodo` de `supplier_concentration` + `risk_index` e 5
  scores do período mais recente de `risk_scores` + contagem/proporção de
  anomalias + top-5 fornecedores por valor),
  `/agent/fornecedor/{cnpj_cpf_valor}` (perfil `dim_fornecedor` + agregados
  `total_recebido`/`gasto_medio`/`valor_maximo`/`num_transacoes`/
  `num_parlamentares` + top-5 parlamentares; CPF só HMAC, ADR-011),
  `/agent/anomalias` (**resumo agregado**, não espelho paginado: total, por
  ano, por critério disparado e top-10 por zscore com nome do parlamentar) e
  `/agent/context` (**retrato sistêmico**, CU-07: métricas globais do Gold,
  períodos com dados, resumo do último `data_quality_report` e da última
  execução `pipeline_runs`). Schemas `api/schemas/agent.py`
  (`extra="forbid"`), 4 funções em `api/repo.py` (agregações SQL read-only
  sobre o Gold materializado — nenhuma métrica recalcula por request,
  ADR-030), router `api/routers/agent.py` (mesmo padrão `_erro_gold` →503,
  404 nominal).
- **ADR-032** (novo registro no `ADR.md`): agent-ready ≠ espelho dos
  endpoints de negócio — payloads **semânticos** que refletem a Camada
  Semântica §8 e os scores §9/ADR-027/028, na mesma fronteira read-only do
  ADR-026. **Decisão de escopo**: `taxa_ausencia`/`indice_alinhamento` ficam
  fora (dependem de `fact_presenca`/`fact_votacao`, ainda inexistentes);
  `hhi` vem de `supplier_concentration` (grão ano×parlamentar). Aprovado na
  revisão da Onda 4 (a `docs/architecture/ai_architecture.md` era stub só de
  rotas; §11 não definia contrato).
- **Selo de contrato estendido à Onda 4** (`tests/integration/
  test_api_gold_contrato.py`, 14→18): seed de `ml_staging.risk_scores`
  atravessa o model dbt até a Gold; `supplier_concentration` derivada do dbt
  a partir de `fact_despesa` (hhi ≈ 0.5556 em 2023); bind das colunas de
  risco/concentração/fato/dimensão no `top_fornecedores` com join
  `is_current` do SCD2.

---

## Sprint 6 — API (FastAPI / Onda 3 — anomalias, comunidades, qualidade e status)

### Adicionado
- **Onda 3 — os 4 endpoints restantes do §11** (`50d7ef8`):
  `GET /anomalias?threshold=` (despesas sinalizadas da Gold `expense_outliers`,
  ADR-002/§10 — leitura de resultado, nunca re-execução de inferência; o
  `threshold` foi fixado na revisão desta Onda 3 como **piso de `zscore`**
  sobre o conjunto já sinalizado, coerente com o exemplo `?threshold=2.5` do
  §11; negativo/não-numérico → 422, mesmo contrato de erro da Onda 2);
  `GET /rede/comunidades` (agrupamento por `comunidade_id` dos nós já
  materializados em `network_nodes`, ADR-030 — nome resolvido das dimensões,
  parlamentar na versão vigente do SCD2, ADR-020);
  `GET /qualidade/relatorio` (Data Quality Report através de **ADR-031** —
  ver abaixo; `regras_violadas` desserializada em `list[str]`, filtro
  `tabela` + paginação);
  `GET /pipeline/status` (controle `pipeline_runs`, ADR-019 — execuções mais
  recentes primeiro, API observadora passiva do orquestrador). Schemas
  `api/schemas/anomalias.py`/`rede.py`/`qualidade.py`/`pipeline.py`
  (`extra="forbid"`), routers em `api/routers/` (mesmo padrão `_erro_gold`
  →503), quatro arquivos de teste em `tests/api` (19 testes). Suíte
  completa `tests` — **276 passed** (212 pipeline + 50 API + 14 integração).
- **Selo de contrato estendido à Onda 3** (`tests/integration/
  test_api_gold_contrato.py`, 10→14): valida contra o **dbt real** o bind das
  colunas de `expense_outliers` e `network_nodes` (200 honesto com staging
  vazio, ADR-030) e a promoção de `data_quality_report` + `control.pipeline_runs`
  (linha da Silver atravessa o model Gold e chega à API desserializada).
- **ADR-031** (`pipeline/gold/models/control/data_quality_report.sql` + novo
  registro no `ADR.md`): `data_quality_report` da Silver (ADR-015) promovida à
  Gold pelo mecanismo da Opção A do ADR-026 (dbt consome source → materializa
  Gold; precedente `pipeline_runs`). Reconcilia a leitura "direta" do ADR-015
  (pré-ADR-026) com a fronteira Gold-only do ADR-026 (posterior), superseding
  a interpretação literal. `schema.yml` do model declara `not_null` de
  `run_id`/`tabela`/totais.

### Corrigido
- **Materialização `table` para `data_quality_report`** (achado do próprio
  selo, `50d7ef8`): `control` configura `incremental` e a tabela Silver de mesmo
  nome no schema `main` já existia — o dbt fazia `INSERT INTO` na existente
  (append: duplicava linhas e mantinha `execution_timestamp` VARCHAR em vez
  do TIMESTAMP do `try_cast`). Ao materializar como `table` (full replace,
  cria a Gold a partir da silver a cada build), a Gold emite 1 linha e
  coluna TIMESTAMP — o endpoint desserializa corretamente.

---

## Sprint 6 — API (FastAPI / Onda 2 — perfil, rede e fornecedores)

### Adicionado
- **Onda 2 — endpoints de negócio sobre o Gold materializado** (`9e3cb43`):
  `GET /parlamentares/{id}` (perfil vigente do SCD2, ADR-020 — resolve as
  colunas `sigla_partido`/`sigla_uf`/`situacao_normalizada` emitidas pelo
  `dim_parlamentar.sql`); `GET /parlamentares/{id}/rede` (consome
  `network_nodes`/`network_edges` **já promovidos ao Gold pelo dbt**, com join
  em `dim_fornecedor` para o nome — nunca recalcula PageRank/comunidades por
  request, ADR-030; staging de rede vazio ⇒ 200 honesto com listas vazias);
  `GET /fornecedores` (paginado, filtros `nome` ILIKE + `tipo_documento`
  validado em `^(CNPJ|CPF)$`); `GET /fornecedores/{cnpj_cpf_valor}` (dimensão
  + agregados sobre `fact_despesa`: `num_despesas`, `valor_liquido_total`);
  `GET /fornecedores/{cnpj_cpf_valor}/parlamentares` (parlamentares vigentes
  que gastaram no fornecedor, `total_gasto` desc). CNPJ exposto em claro; CPF
  **apenas pelo hash HMAC** (ADR-011) — buscar pelo número cru devolve 404
  honesto, nunca vaza dado pseudonimizado. Contratos `api/schemas/
  fornecedores.py` (novo) + extensão de `api/schemas/parlamentares.py`
  (`PerfilParlamentar`, `NoRede`, `ArestaRede`, `RedeParlamentar`, todos
  `extra="forbid"`). `api/repo.py` com `_tratar_erro_gold` centralizado sobre
  as 8 queries; routers `fornecedores.py` (novo) e `parlamentares.py` (estendido).
  Fixture determinística consolidada em `tests/api/conftest.py` (schema real
  do Gold, incl. `network_nodes`/`network_edges`, ADR-009).
- **Selo de contrato estendido à Onda 2** (`tests/integration/
  test_api_gold_contrato.py`, 5→10): agora valida, contra o **dbt real** do
  Gold, o perfil vigente (SCD2 → `PARTIDO B`), a listagem de fornecedores
  (CNPJ claro × CPF HMAC), o agregado parlamentar↔fornecedor e o **bind das
  colunas de rede** (`pagerank`/`degree_centrality`/`valor_total` do schema
  emitido) — uma coluna renomeada em `network_*.sql` quebra a suíte.
- Testes: `tests/api/test_parlamentares.py` 16→21; `tests/api/
  test_fornecedores.py` 10 (novo). Suíte completa `tests` — **253 passed**
  (212 pipeline + 31 API + 10 integração).

### Registrado
- **Dívida técnica aceita (backlog 6/6.5)** — paridade automatizada
  dbt model → `schema.yml` → Pydantic → API: os contratos são escritos à mão
  e já divergiram do schema emitido (`DimParlamentar` → `sigla_partido`/
  `sigla_uf`; `DimData` → `data`). O selo de contrato é a barreira detecta-
  falsos; a automação da paridade fica para o backlog. Não mexe no escopo da
  Onda 2.

---

## Sprint 6 — API (FastAPI / Onda 1 — infra + parlamentares)

### Adicionado
- **Onda 1 — Infra da API + contratos + endpoints `/parlamentares` e
  `/parlamentares/{id}/gastos`** (`61968f6`):
  `config/api.yaml` + `ApiSettings` em `pipeline/config.py` (ADR-008 —
  identificação da API, host/porta, paginação e `ano_minimo_consulta` como
  régua de recurso; nenhum limite hardcoded). Camada read-only `api/repo.py`
  com fronteira de leitura exclusiva do Gold via `DUCKDB_DATABASE_PATH`
  (ADR-026 — nunca Bronze/Silver/`ml_staging`); falhas de driver/esquema
  degradam como `GoldIndisponivel` → HTTP 503 (schema Gold desatualizado não
  vaza 500 ao cliente). Contratos de resposta em `api/schemas/parlamentares.
  py` (`extra="forbid"`, selo de contrato) espelhando as colunas REALMENTE
  emitidas pelos modelos dbt — ex.: `dim_parlamentar.sql` emite
  `sigla_partido`/`sigla_uf`/`situacao_normalizada`, divergente do contrato
  estrutural `gold.py:DimParlamentar` (registro consciente do descompasso
  schema-declarado vs. schema-emitido). Endpoints paginados no router
  `parlamentares.py`: lista de vigentes do SCD2 (`is_current`, ADR-020) com
  filtros nome (`nome_normalizado` ILIKE, accent/case insensitive) / uf /
  partido; gastos com dimensões resolvidas (`dim_data`, `dim_categoria_
  despesa`, `dim_fornecedor`), filtro por ano, ordenação por data desc,
  404 de parlamentar inexistente e 422 de validação de query. `api/main.py`
  consome a config (título/versão) e preserva `/` e `/health` (sem regressão
  do scaffold v0.1). Testes `tests/api/test_parlamentares.py` (16, fixture com
  DuckDB determinístico de schema real do Gold + TestClient) cobrindo SCD2,
  filtros, paginação, dimensões de gastos, 404/422/503. Suíte completa
  `tests` — **228 passed** (212 pipeline + 16 API).

### Corrigido
- **Selo de contrato pipeline → Gold → API** (`5f4131f`): a revisão da Onda 1
  apontou que provávamos "API × Gold" mas não "Gold produzido pelo pipeline
  atual × API". Criado `tests/integration/test_api_gold_contrato.py` (5), que
  roda o **dbt real do projeto Gold** (mesma seleção comprovada
  `_SELECAO_FATO` de `test_gold_despesa.py`) via subprocesso (o adaptador
  dbt-duckdb mantém conexão read-write por processo; isolando o build, a API
  reabre o arquivo estritamente `read_only` — ADR-026, como em produção) e
  direciona a API ao Gold construído. O selo **apanhou drift real**: a API
  lia `dim_data.data_completa`, mas o modelo emite `dim_data.data` (mais um
  caso do descompasso `gold.py:DimData.data_completa` vs. schema-emitido) — a
  consulta de gastos foi corrigida para `d.data` e o fixture de
  `tests/api/test_parlamentares.py` alinhado ao schema real. Agora qualquer
  mudança de coluna/nome dos modelos Gold quebra a suíte. Suíte completa
  `tests` — **233 passed** (212 pipeline + 16 API + 5 integração).

---

## Sprint 5 — Analytics + ML + Redes (Onda 4 — `risk_scores`)

### Adicionado
- **Onda 4 — Scores de risco + `risk_index`** (`7192692`):
  `pipeline/risk.py` — os 5 scores individuais do ADR-027 consumindo os
  raws das Ondas anteriores no grão `(periodo, id_parlamentar)` (sem
  redesenhar fórmula): `supplier_concentration_score` (HHI da Gold
  `supplier_concentration`, ADR-021), `political_exposure_score`
  (média_{f∈F_p}(n_f−1) sobre `fact_despesa` promovido, ADR-018),
  `supplier_dependency_score` (média de `dep_f = Σ_p share²` do fornecedor,
  BACKLOG item 173), `expense_anomaly_score` (`a_p` = anomalias/despesas de
  p via `is_anomalia` do `ml_staging.expense_outliers`), `network_
  influence_score` (PageRank do nó parlamentar em `ml_staging.network_nodes`).
  Normalização **Min-Max por período** em [0,1] via feature reutilizável
  `normalizar_minmax` (`minmax` do registry, ADR-003/028; série constante →
  0.0; raw ausente → 0.0 sem sinal) e composição `risk_index = Σ_i w_i ·
  score_i` com pesos de `config/analytics.yaml → risk.pesos` (ADR-029, 0.2
  uniforme baseline; `RiskSettings` Pydantic valida chaves exatas, >0 e
  soma 1). Escrita exclusiva em `ml_staging.risk_scores` (ADR-026, Opção A).
  Model dbt Gold `risk_scores.sql` (`exists` contra `dim_parlamentar`, sem
  inner join por SCD2 — ADR-020) + contrato `RiskScores` em `gold.py` +
  `sources.yml`/`schema.yml` (not_null de scores/`risk_index`, FK
  `fk_orphan_pct` warn). Testes: `test_risk.py` (19) + `test_gold_risk.py`
  (2, fluxo dbt em 2 fases: Gold vazia com staging vazio → split de scores
  com o staging populado, risco = 0.2×Σ scores). Suíte completa
  `tests/pipeline` — **210 passed**.

### Corrigido
- **Granularidade da média do `political_exposure_score`** (`9ab951b`):
  `_df_exposure()` mediava no grão da DESPESA, mas o ADR-027 define
  `média_{f∈F_p} (n_f − 1)` — média sobre o conjunto `F_p` de fornecedores
  DISTINTOS de p no período. A versão antiga dava peso proporcional ao nº de
  lançamentos do fornecedor (P1: F1 com 1 despesa e F2 com 3 → 1,75 em vez
  de 1,5). Corrigido reduzindo o fato a `(periodo, id_parlamentar,
  id_fornecedor)` distinto antes da média; teste de contrato
  `test_df_exposure_media_sobre_fornecedores_distintos` prova que a média
  por fornecedor difere da média por despesa.
- **Contrato de não-negatividade do `valor_liquido` para o HHI**:
  `supplier_dependency_score` (e `supplier_concentration`) pressupõem
  `v_{p,f} >= 0` (share ∈ [0,1], `dep_f ∈ [1/n, 1]`). Essa premissa já era
  garantida pelo gate Silver Pandera (`quality.py`, `Check.ge(0)`, ADR-013 —
  negativos vão à quarentena) e agora é reafirmada no Gold com o test
  genérico `nao_negativo` em `fact_despesa.valor_liquido` (`warn`, ADR-022.3a)
  + invariante executável `test_df_dependency_invariante_hhi_nao_negativo`.
  **212 passed**.

---

## Sprint 5 — Analytics + ML + Redes (Ondas 1–3 — implementação)

### Adicionado
- **Onda 1 — Feature Store + Analytics estatística** (`84de54d`):
  `pipeline/features.py` (ADR-028) — modelo Pydantic `Feature`/
  `FeatureRegistry` + enum `FeatureCategoria` (`agregado|ml|composicao|
  funcao`), validação do `feature_store/registry.yaml` (campos
  obrigatórios: nome, descricao, formula, origem, tipo, categoria,
  ultima_atualizacao, consumidores; só `funcao` dispensa `tabela`);
  primeiras features registradas (as 5 fórmulas de score do ADR-027,
  `risk_index` como composição, funções derivadas `minmax`/`regra_anomalia`
  — ADR-002/§10). `pipeline/analytics.py` — estatística descritiva
  (ResumoEstatistico: média, mediana, desvio padrão, percentil 95 etc.)
  e correlações, puras e determinísticas, consumindo fatos Gold no grão
  correto e correspondendo a features do registry. Testes:
  `test_features.py` (registry válido + feature não-órfã, ADR-028.5)
  e `test_analytics.py`.
- **Correção de lineage no Feature Registry** (`a6b239e`): `supplier_
  concentration_score` ajustado no `registry.yaml` — `origem:
  supplier_concentration` (não `fact_despesa`), alinhando com ADR-021.
- **Onda 2 — Detecção de anomalias `expense_outliers`** (`6a2e957`):
  `pipeline/anomalies.py` — definição formal de anomalia do §10/ADR-002:
  despesa é **anomalia** quando satisfaz **pelo menos 2 dos 6 critérios**
  (`is_anomalia = num_criterios >= 2`); critérios: Z-score > 2.5 vs.
  histórico do parlamentar, Isolation Forest score < −0.1 (contamination
  0.05 — hiperparâmetro de **treino**; threshold é regra de **decisão em
  inferência**, distinção ADR-002 preservada), fornecedor < 3 clientes,
  empresa < 12 meses, valores idênticos ≥ 3 no mês, dia sem sessão; reusa
  a feature `regra_anomalia` do registry (ADR-028). Escrita exclusiva em
  `ml_staging.expense_outliers` (ADR-026). Model dbt Gold
  `expense_outliers.sql` (só `is_anomalia=true` promovido, inner join com
  `fact_despesa` — ADR-018) + contrato `ExpenseOutliers` em `gold.py` +
  `sources.yml`/`schema.yml`. Testes: `test_anomalies.py` +
  `test_gold_expense_outliers.py`.
- **Onda 3 — Rede + clusterização** (`76ce55b`): `pipeline/network.py` —
  grafo **bipartido** parlamentar↔fornecedor a partir de `fact_despesa`
  (nós `p:`/`f:`, aresta `v_{p,f}` agregada no período = peso); por
  período (grão ano) calcula PageRank **global** (ADR-030.1 — `network_
  influence_score` cru, ADR-027.5), centralidade de grau, comunidades
  (`greedy_modularity`, determinísticas — RF-12) e similaridade de
  cosseno entre parlamentares por sobreposição de fornecedores
  (`politician_similarity`, §7/CU-08, ordem canônica a<b); escrita
  exclusiva em `ml_staging.network_edges|network_nodes|politician_
  similarity` (ADR-026/030); disjuntor `rede.limite_arestas_recorte`
  (50000, `config/analytics.yaml` → `get_analytics()`, ADR-008/030.3).
  `pipeline/config.py` ganhou `AnalyticsSettings`/`RedeSettings` +
  `load_analytics_settings()`. Models dbt Gold `network_edges.sql`/
  `network_nodes.sql`/`politician_similarity.sql` — `exists` contra as
  dimensões (SCD2 `dim_parlamentar`, never inner join);
  `network_nodes.id_no` polimórfico condicionado a `tipo_no`. Contratos
  `NetworkEdges`/`NetworkNodes`/`PoliticianSimilarity` em `gold.py` +
  `sources.yml`/`schema.yml` (`accepted_values` para `tipo_no`, FK
  `fk_orphan_pct` warn). Testes: `test_network.py` (18) +
  `test_gold_network.py` (2, fluxo dbt em 2 fases com cenário de
  fornecedor compartilhado). Suíte completa `tests/pipeline` — **189
  passed**.

---

## Sprint 5 — Analytics + ML + Redes (Onda 0 — Arquitetura)

### Adicionado
- ADR-026 — Fronteira de escrita dbt ↔ Python/ML no Gold: Python
  (`pipeline/analytics/`) escreve exclusivamente em schema `ml_staging`
  (DuckDB, single-writer); dbt consome como `source()` e materializa
  `risk_scores`, `expense_outliers`, `network_edges`, `network_nodes`,
  `politician_similarity` como models Gold regulares (`schema.yml` +
  `relationships` + `fk_orphan_pct` ADR-022.3a). Opção C (models dbt
  `language: python`) avaliada e descartada.
- ADR-027 — Fórmulas explícitas dos 5 scores individuais (§9):
  `supplier_concentration_score` (norm(hhi), ADR-021),
  `political_exposure_score`, `supplier_dependency_score`,
  `expense_anomaly_score` (proporção de anomalias §10; Isolation Forest
  é um dos 6 critérios, não o score isolado), `network_influence_score`
  (PageRank). Fecha o ciclo do ADR-003.
- ADR-028 — Contrato da Feature Store: `pipeline/features.py` (Pydantic
  `Feature`/`FeatureRegistry`, enum `FeatureCategoria`) validando
  `feature_store/registry.yaml`; campos obrigatórios fecham
  `ml_feature.md`; `test_features.py` garante registry válido e feature
  não-órfã.
- ADR-029 — Revisão de pesos do `risk_index`: baseline 0.2 vigente
  durante a Sprint 5 (configurável via `config/analytics.yaml`); a
  revisão empírica ocorre **após a Sprint 6.5** (≥12 meses de
  `fact_despesa` real), via ADR de amendment do ADR-003.
- ADR-030 — Materialização do grafo NetworkX: recálculo **total por
  execução** (`run_id, periodo`) em `ml_staging`, models dbt Gold
  clean-slate; limite de arestas como disjuntor com alerta no DQ Report.

---

## Sprint 4 — Camada Gold (trilhas A e B)

### Adicionado
- ADRs 018–023: dbt Core no Gold com quarentena por construção,
  `pipeline_runs` DuckDB, SCD2 `dim_parlamentar` (Onda 2), tabelas
  analíticas §7, contrato de qualidade Gold e Silver sem caminho de
  carga (lacuna Sprints 2/3 → absorvida como ADR-023/Sprint 4).
- Gold dbt em `pipeline/gold/` (`profiles.yml`, `dbt_project.yml`,
  `models/sources.yml`, `models/dimensions/`) — `dim_data`,
  `dim_orgao` (seed), `dim_fornecedor`, `dim_categoria_despesa`, suas
  quarentenas por construção e `pipeline_runs` (incremental) —
  `dbt build` 35/35 verde.
- Plugin `pipeline/gold/hmac_udf.py` — UDF `hmac_sha256_cpf` (HMAC-SHA256
  sobre CPF na Gold; chave de `CPF_HMAC_SECRET_KEY`, sem vazar ao SQL).
- `pipeline/camara/transform.py`, `pipeline/senado/transform.py` e
  `pipeline/transparencia/transform.py` — caminho de carga Silver das 3
  fontes (ADR-023), incluindo `normalizar_nome_proprio` em `normalize.py`.
- Task `executar_silver` no `pipeline_dag.py` — conecta Bronze→Silver.
- Agregados analíticos puros do ADR-021 (Onda 3) — `pipeline/gold/models/analytics/`
  (`supplier_concentration` HHI por parlamentar/ano, `supplier_growth`
  crescimento YoY por fornecedor/ano) com contrato em `pipeline/gold.py`
  (`SupplierConcentration`, `SupplierGrowth`) e testes
  `tests/pipeline/test_gold_analytics.py`.

### Corrigido
- `sources.yml` do Gold sem `database:` explícito — catálogo DuckDB é o
  nome do arquivo (`observatorio`), não `main`; `schema: main` mapeia as
  fontes Silver.
- **`hmac_udf.py` — registro da UDF reescrito (regressão da Trilha B).** O
  original usava `con` (NameError) dentro de `try/except Exception: pass` —
  o erro real era mascarado (_anti-padrão §15_) e o registro era silencioso.
  Agora: guarda de idempotência consultando `duckdb_functions()` (sem
  casamento frágil de string de erro) e `null_handling=SPECIAL` (NULL /
  string vazia retornam NULL limpo em vez de falhar o build). Teste de
  regressão isolado `tests/pipeline/test_gold_hmac_udf.py` (5 cenários:
  digest, NULL/vazio, idempotência, chave ausente, erro real propagado).

---

## [Não publicadas] — pendências da Sprint 2

- ☐ CGU Emendas: conferir o comportamento de rollover de ano no
  incremental após o backfill (ver `BACKLOG.md`, Sprint 2).

---

## Sprint 2 — Pipeline Bronze

### Adicionado
- Extração e persistência em Bronze das três fontes
  (`pipeline/camara`, `pipeline/senado`, `pipeline/transparencia`) —
  Parquet + MinIO local, retry `tenacity` (ADR-009).
- Deduplicação por chave natural na escrita (read-merge-write,
  keep-first-seen) e `pipeline_runs` não-particionado por `run_id`.
- Watermark em store isolável (`JsonFileStore`,
  `AirflowVariableStore`, `NamespaceWatermarkStore`), persistido
  **após** escrita bem-sucedida (versionamento.md §2.1).
- Carga histórica na primeira execução (watermark vazio) via
  `carga_historica` por fonte em `config/sources.yaml`.
- Modo de validação (`validacao:` em `config/pipeline.yaml`) — janela
  truncada para `limite_periodos` + watermark em namespace isolado
  (Opção B).
- Schema de configuração Pydantic (ADR-008): `pipeline/config.py`,
  `config/sources.yaml`, `config/pipeline.yaml`.
- Smoke tests do pipeline Bronze (15 cenários, HTTP mockado).

### Corrigido
- Watermark do backfill de cartões: `_agregar_resultados` usava
  `max()` lexicográfico sobre `MM/AAAA`, escolhendo `12/2025` em vez
  de `08/2026` ao cruzar anos — agora usa o último período cronológico
  da janela, evitando que o incremental fique preso reprocessando o
  mesmo mês.

---

## Sprint 1 — Modelagem de Dados

### Adicionado
- ADR-010 — Dimensão institucional `dim_orgao` + `dim_unidade_gestora`
  (SIAFI-ready).
- ADR-011 — Refinamento da pseudonimização CPF/CNPJ (string vazia →
  NULL, distinção por comprimento).
- ADR-012 — Separação de fatos por domínio de negócio (constelação:
  `fact_despesa`, `fact_emenda`, `fact_cartao_cpgf`).
- Identificação do código SIAFI do Senado Federal (UG 020001,
  Gestão 00001).
- Confirmação de `codDocumento` (Câmara) em formato GUID (VARCHAR).
- Contratos Pydantic Bronze/Silver/Gold por fonte
  (`pipeline/camara/schemas.py`, `pipeline/senado/schemas.py`,
  `pipeline/transparencia/schemas.py`, `pipeline/gold.py`) e
  compartilhados em `pipeline/contracts.py`.
- Modelo ER completo em `docs/architecture/arch_er.md`.
- `docs/data/data_dictionary.md` — schemas Gold completos.
- Estratégia consolidada de watermark e versionamento
  (`docs/engineering/versionamento.md`, RF-01/RF-12).
- Convenção de código (comentários/docstrings em português;
  variáveis/funções/classes em inglês) em `PROJECT_CONTEXT.md §15`.

---

## Sprint 0B — Arquitetura da Solução

### Adicionado
- Provisionamento da VPS Oracle Cloud (Always Free,
  VM.Standard.A1.Flex 2 OCPU/12GB) com Docker, SSH hardening e
  Security List/UFW restritos.
  Nota de reconciliação (19/12/2026): a restrição por `ufw` nunca foi
  aplicada. A VM é Oracle Linux com `firewalld`; a restrição de IP da
  porta 22 existe somente na Security List da OCI. Registro histórico
  mantido.
- Revisão da stack tecnológica — versões fixas, dependências em
  `pyproject.toml`, Dockerfiles com grupos opcionais.
- Diagramas de alto nível: `docs/architecture/arch_medalhao.md`,
  `arch_deploy.md`, `arch_pipeline.md`.
- ADR-005 (Organização da documentação), ADR-006 (Stack e
  dependências), ADR-007 (Containers e deploy), ADR-008 (Configuração
  externa), ADR-009 (Batch/Lambda).
- `PROJECT_CONTEXT.md` v1.0 — stack, diagramas, diretórios e ADRs
  001-009.
- `docs/data/data_dictionary.md` — schemas reais da Câmara e Senado.
- Exploração da API da CGU — 3 endpoints documentados (emendas,
  cartões, órgãos).

---

## Sprint 0A — Descoberta e Produto

### Adicionado
- Visão do produto, 5 personas e casos de uso (CU-01 a CU-08).
- Requisitos funcionais (RF-01 a RF-12) e não funcionais (9
  categorias).
- Critérios de sucesso (Sprint 0A + produto) e escopo explícito da
  v1/MVP.
- Roadmap de 12 sprints (`docs/governance/sprint_rules.md` +
  `PROJECT_CONTEXT.md §13`).
- ADR-002 (contamination vs. threshold de score), ADR-003 (pesos do
  `risk_index`), ADR-004 (pseudonimização HMAC-SHA256 com salt fixo).
- `docs/data/data_dictionary.md` (estrutura inicial); deprecação de
  `docs/data/semantic_layer.md` em favor de `PROJECT_CONTEXT.md §8`.
- Aprovação dos papéis de desenvolvimento (Sprints 6.5, 7 e 9).
