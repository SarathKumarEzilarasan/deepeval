"""Typer CLI providing eval, benchmark, rag-eval, and rag-benchmark commands.

Usage:
    python -m testing eval          --agent science_qa_agent
    python -m testing benchmark     --agent science_qa_agent
    python -m testing rag-eval      --agent science_qa_rag
    python -m testing rag-benchmark --agent science_qa_rag
"""

from datetime import datetime

import typer
from dotenv import load_dotenv

from testing import reporter, runner, rag_runner

load_dotenv()

app = typer.Typer(
    name="testing",
    help="Agent evaluation and benchmarking CLI powered by DeepEval.",
    add_completion=False,
)

_DEFAULT_HOST = "http://local.in:9000"
_DEFAULT_MODEL = "gpt-4o"

_BANNER = r"""
  ____                  _____            _
 |  _ \  ___  ___ _ __ | ____|_   ____ _| |
 | | | |/ _ \/ _ \ '_ \|  _| \ \ / / _` | |
 | |_| |  __/  __/ |_) | |___ \ V / (_| | |
 |____/ \___|\___| .__/|_____| \_/ \__,_|_|
                 |_|    Agent Testing CLI
"""


def _print_banner(agent: str, mode: str, host: str) -> None:
    typer.echo(_BANNER)
    typer.echo(f"  Mode   : {mode.upper()}")
    typer.echo(f"  Agent  : {agent}")
    typer.echo(f"  Host   : {host}")
    typer.echo(f"  Started: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")


def _print_eval_summary(results: list) -> None:
    total = len(results)
    passed = sum(1 for r in results if r.status == "passed")
    failed = sum(1 for r in results if r.status == "failed")
    errors = sum(1 for r in results if r.status == "error")
    rate = f"{passed / total * 100:.1f}%" if total else "—"

    typer.echo("\n" + "=" * 50)
    typer.echo("  Test Summary")
    typer.echo("=" * 50)
    typer.echo(f"  Total Tests : {total}")
    typer.echo(f"  Passed      : {passed}")
    typer.echo(f"  Failed      : {failed}")
    typer.echo(f"  Errors      : {errors}")
    typer.echo(f"  Pass Rate   : {rate}")
    typer.echo("=" * 50)


def _print_benchmark_summary(results: list) -> None:
    devs = [r.deviation for r in results if r.deviation is not None]
    total = len(results)
    avg = f"{sum(devs) / len(devs):+.1f}%" if devs else "—"
    mn = f"{min(devs):+.1f}%" if devs else "—"
    mx = f"{max(devs):+.1f}%" if devs else "—"

    typer.echo("\n" + "=" * 50)
    typer.echo("  Benchmark Summary")
    typer.echo("=" * 50)
    typer.echo(f"  Total Tests     : {total}")
    typer.echo(f"  Avg Deviation   : {avg}")
    typer.echo(f"  Min Deviation   : {mn}")
    typer.echo(f"  Max Deviation   : {mx}")
    typer.echo("=" * 50)


@app.command()
def eval(
    agent: str = typer.Option(..., help="Agent name (matches CSV filename without .csv)"),
    host: str = typer.Option(_DEFAULT_HOST, help="Base URL for the agent API"),
    verbose: bool = typer.Option(False, "--verbose", "-v", help="Print each result as it runs"),
    llm_model: str = typer.Option(_DEFAULT_MODEL, "--llm-model", help="LLM model used as evaluator"),
    no_banner: bool = typer.Option(False, "--no-banner", help="Suppress the ASCII banner"),
) -> None:
    """Run regression (eval) tests for an agent."""
    if not no_banner:
        _print_banner(agent, "eval", host)

    started_at = datetime.now()
    typer.echo(f"Running eval tests for '{agent}'...\n")

    results = runner.run(
        mode="eval",
        agent_name=agent,
        host=host,
        verbose=verbose,
        llm_model=llm_model,
    )

    for r in results:
        icon = "[PASSED]" if r.status == "passed" else "[FAILED]" if r.status == "failed" else "[ERROR] "
        typer.echo(f"  {icon} {r.id}")
        if r.status != "passed" and r.reason:
            typer.echo(f"           Reason: {r.reason[:120]}")

    _print_eval_summary(results)

    csv_path = reporter.write_csv(results, "eval", agent)
    html_path = reporter.write_html(results, "eval", agent, llm_model, started_at)

    typer.echo(f"\n  Results CSV  : {csv_path}")
    typer.echo(f"  HTML Report  : {html_path}\n")


@app.command()
def benchmark(
    agent: str = typer.Option(..., help="Agent name (matches CSV filename without .csv)"),
    host: str = typer.Option(_DEFAULT_HOST, help="Base URL for the agent API"),
    verbose: bool = typer.Option(False, "--verbose", "-v", help="Print each result as it runs"),
    llm_model: str = typer.Option(_DEFAULT_MODEL, "--llm-model", help="LLM model used as evaluator"),
    no_banner: bool = typer.Option(False, "--no-banner", help="Suppress the ASCII banner"),
) -> None:
    """Run benchmark (performance) tests for an agent."""
    if not no_banner:
        _print_banner(agent, "benchmark", host)

    started_at = datetime.now()
    typer.echo(f"Running benchmark tests for '{agent}'...\n")

    results = runner.run(
        mode="benchmark",
        agent_name=agent,
        host=host,
        verbose=verbose,
        llm_model=llm_model,
    )

    for r in results:
        dev = f"{r.deviation:+.1f}%" if r.deviation is not None else "—"
        typer.echo(f"  {r.id:<35}  deviation={dev}  score={r.metric_score:.4f}")

    _print_benchmark_summary(results)

    csv_path = reporter.write_csv(results, "benchmark", agent)
    html_path = reporter.write_html(results, "benchmark", agent, llm_model, started_at)

    typer.echo(f"\n  Results CSV  : {csv_path}")
    typer.echo(f"  HTML Report  : {html_path}\n")


# ---------------------------------------------------------------------------
# RAG commands
# ---------------------------------------------------------------------------

def _print_rag_eval_summary(results: list) -> None:
    total = len(results)
    passed = sum(1 for r in results if r.status == "passed")
    failed = sum(1 for r in results if r.status == "failed")
    errors = sum(1 for r in results if r.status == "error")
    rate = f"{passed / total * 100:.1f}%" if total else "—"

    typer.echo("\n" + "=" * 50)
    typer.echo("  RAG Test Summary")
    typer.echo("=" * 50)
    typer.echo(f"  Total Tests : {total}")
    typer.echo(f"  Passed      : {passed}")
    typer.echo(f"  Failed      : {failed}")
    typer.echo(f"  Errors      : {errors}")
    typer.echo(f"  Pass Rate   : {rate}")
    typer.echo("=" * 50)


def _print_rag_benchmark_summary(results: list) -> None:
    devs = [r.deviation for r in results if r.deviation is not None]
    total = len(results)
    avg = f"{sum(devs) / len(devs):+.1f}%" if devs else "—"
    mn = f"{min(devs):+.1f}%" if devs else "—"
    mx = f"{max(devs):+.1f}%" if devs else "—"

    typer.echo("\n" + "=" * 50)
    typer.echo("  RAG Benchmark Summary")
    typer.echo("=" * 50)
    typer.echo(f"  Total Tests     : {total}")
    typer.echo(f"  Avg Deviation   : {avg}")
    typer.echo(f"  Min Deviation   : {mn}")
    typer.echo(f"  Max Deviation   : {mx}")
    typer.echo("=" * 50)


@app.command(name="rag-eval")
def rag_eval(
    agent: str = typer.Option(..., help="Agent name (matches RAG CSV filename without .csv)"),
    host: str = typer.Option(_DEFAULT_HOST, help="Base URL for the RAG agent API"),
    verbose: bool = typer.Option(False, "--verbose", "-v", help="Print each result as it runs"),
    llm_model: str = typer.Option(_DEFAULT_MODEL, "--llm-model", help="LLM model used as evaluator"),
    no_banner: bool = typer.Option(False, "--no-banner", help="Suppress the ASCII banner"),
) -> None:
    """Run regression (eval) tests for a RAG agent."""
    if not no_banner:
        _print_banner(agent, "rag-eval", host)

    started_at = datetime.now()
    typer.echo(f"Running RAG eval tests for '{agent}'...\n")

    results = rag_runner.run(
        mode="eval",
        agent_name=agent,
        host=host,
        verbose=verbose,
        llm_model=llm_model,
    )

    for r in results:
        icon = "[PASSED]" if r.status == "passed" else "[FAILED]" if r.status == "failed" else "[ERROR] "
        scores_str = "  ".join(f"{k}={v:.3f}" for k, v in r.metric_scores.items())
        typer.echo(f"  {icon} {r.id}  {scores_str}")
        if r.status != "passed" and r.reason:
            typer.echo(f"           Reason: {r.reason[:120]}")

    _print_rag_eval_summary(results)

    csv_path = reporter.write_csv(results, "rag-eval", agent)
    html_path = reporter.write_html(results, "rag-eval", agent, llm_model, started_at)

    typer.echo(f"\n  Results CSV  : {csv_path}")
    typer.echo(f"  HTML Report  : {html_path}\n")


@app.command(name="rag-benchmark")
def rag_benchmark(
    agent: str = typer.Option(..., help="Agent name (matches RAG CSV filename without .csv)"),
    host: str = typer.Option(_DEFAULT_HOST, help="Base URL for the RAG agent API"),
    verbose: bool = typer.Option(False, "--verbose", "-v", help="Print each result as it runs"),
    llm_model: str = typer.Option(_DEFAULT_MODEL, "--llm-model", help="LLM model used as evaluator"),
    no_banner: bool = typer.Option(False, "--no-banner", help="Suppress the ASCII banner"),
) -> None:
    """Run benchmark (performance) tests for a RAG agent."""
    if not no_banner:
        _print_banner(agent, "rag-benchmark", host)

    started_at = datetime.now()
    typer.echo(f"Running RAG benchmark tests for '{agent}'...\n")

    results = rag_runner.run(
        mode="benchmark",
        agent_name=agent,
        host=host,
        verbose=verbose,
        llm_model=llm_model,
    )

    for r in results:
        dev = f"{r.deviation:+.1f}%" if r.deviation is not None else "—"
        scores_str = "  ".join(f"{k}={v:.3f}" for k, v in r.metric_scores.items())
        typer.echo(f"  {r.id:<35}  deviation={dev}  [{scores_str}]")

    _print_rag_benchmark_summary(results)

    csv_path = reporter.write_csv(results, "rag-benchmark", agent)
    html_path = reporter.write_html(results, "rag-benchmark", agent, llm_model, started_at)

    typer.echo(f"\n  Results CSV  : {csv_path}")
    typer.echo(f"  HTML Report  : {html_path}\n")
