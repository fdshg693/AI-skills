# /// script
# requires-python = ">=3.11"
# dependencies = [
#     "requests",
#     "typer",
# ]
# ///
"""Unified Typer entry point for this skill's bundled web-reference script(s).

Dependencies are declared in the PEP 723 block above. Run `uv run webref_cli.py`.
`uv run python webref_cli.py` does not read that block.

Adapted from writing-skill-web's scripts/webref_cli.py template. This skill
only bundles a download script (see SKILL.md's "no llms-full.txt-style full
text dump" note for why the excerpt/section-extraction templates were not
copied here), so SUBCOMMANDS below has a single row.

    uv run webref_cli.py download
    uv run webref_cli.py download --force
"""

from __future__ import annotations

import importlib
import sys
from types import ModuleType

import typer

SUBCOMMANDS: dict[str, tuple[str, str]] = {
    "download": (
        "download_langchain_reference",
        "Fetch the LangChain llms.txt / llms-full.txt snapshot (freshness-checked, --force to refetch).",
    ),
}

app = typer.Typer(
    add_completion=False,
    no_args_is_help=True,
    help="Unified entry point for this skill's bundled web-reference scripts.",
)


@app.callback()
def _root() -> None:
    """No-op callback.

    Typer collapses a Typer() app to a bare single Command (dropping the
    subcommand name entirely, e.g. `download --force` would parse `download`
    itself as a stray positional arg) whenever exactly one @app.command() is
    registered and no callback exists. Registering this callback forces Typer
    to always build a Group, so `uv run webref_cli.py download ...` keeps
    working even while this skill only bundles one subcommand.
    """


def _load(module_name: str) -> ModuleType:
    return importlib.import_module(module_name)


def _make_forwarder(module_name: str):
    def _run(ctx: typer.Context) -> None:
        module = _load(module_name)
        original_argv = sys.argv
        sys.argv = [module_name, *ctx.args]
        try:
            exit_code = module.main()
        finally:
            sys.argv = original_argv
        raise typer.Exit(code=exit_code if isinstance(exit_code, int) else 0)

    return _run


for _name, (_module_name, _help) in SUBCOMMANDS.items():
    app.command(
        name=_name,
        help=_help,
        context_settings={
            "allow_extra_args": True,
            "ignore_unknown_options": True,
            "help_option_names": [],
        },
    )(_make_forwarder(_module_name))


if __name__ == "__main__":
    app()
