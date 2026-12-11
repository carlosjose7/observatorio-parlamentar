#!/usr/bin/env python3
"""Encerra runs não-terminais de uma DAG no metadata do Airflow (ADR-068).

Uso (dentro do container do scheduler, com o banco acessível):

    python /opt/airflow/scripts/reap_stale_runs.py observatorio_pipeline

O perfil `pipeline` é efêmero: o scheduler é removido ao fim de cada
execução. Se o processo for interrompido (SIGTERM, timeout, SIGKILL ou
reboot), o run fica `running`/`queued` no metadata e o próximo scheduler
o retoma como task zumbi, podendo executá-lo em paralelo ao run novo e
disputar o lock de escrita do DuckDB. Como não existe task viva quando o
scheduler novo sobe, todo run não-terminal é órfão e pode ser encerrado.
"""

from __future__ import annotations

import sys

from airflow.models import DagRun
from airflow.utils.session import create_session
from airflow.utils.state import DagRunState, TaskInstanceState

ACTIVE_DAG_RUN_STATES = (DagRunState.QUEUED, DagRunState.RUNNING)
TERMINAL_TASK_STATES = frozenset(
    {
        TaskInstanceState.SUCCESS,
        TaskInstanceState.FAILED,
        TaskInstanceState.SKIPPED,
        TaskInstanceState.UPSTREAM_FAILED,
        TaskInstanceState.REMOVED,
    }
)


def reap(dag_id: str) -> list[str]:
    reaped: list[str] = []
    with create_session() as session:
        runs = (
            session.query(DagRun)
            .filter(
                DagRun.dag_id == dag_id,
                DagRun.state.in_(ACTIVE_DAG_RUN_STATES),
            )
            .all()
        )
        for run in runs:
            for ti in run.get_task_instances(session=session):
                if ti.state not in TERMINAL_TASK_STATES:
                    ti.set_state(TaskInstanceState.FAILED, session=session)
            run.set_state(DagRunState.FAILED)
            session.flush()
            reaped.append(run.run_id)
    return reaped


def main() -> int:
    if len(sys.argv) > 2:
        print("uso: reap_stale_runs.py [dag_id]", file=sys.stderr)
        return 2
    dag_id = sys.argv[1] if len(sys.argv) == 2 else "observatorio_pipeline"
    reaped = reap(dag_id)
    run_ids = ",".join(reaped) if reaped else "-"
    print(f"runs_orfaos_encerrados={len(reaped)} dag_id={dag_id} run_ids={run_ids}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
