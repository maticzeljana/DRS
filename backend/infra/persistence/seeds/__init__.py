
import importlib
import pkgutil

import click

from backend.bootstrap.extensions import db


def run_all_seeds() -> None:
    modules = [
        importlib.import_module(f"{__name__}.{m.name}")
        for m in pkgutil.iter_modules(__path__)
    ]
    for module in sorted(modules, key=lambda m: getattr(m, "ORDER", 100)):
        if hasattr(module, "seed"):
            click.echo(f"Seeding {module.__name__.rsplit('.', 1)[-1]} ...")
            module.seed()
            db.session.commit()


def register_seed_command(app) -> None:
    @app.cli.command("seed")
    def seed_command():
        run_all_seeds()
        click.echo("Gotovo.")

    @app.cli.command("demo-data")
    def demo_data_command():
        """Seed-ovi i dodatni podaci za odbranu."""
        from backend.infra.persistence.seeds.demo_data import load_demo_data

        load_demo_data()
        click.echo("Demo podaci su spremni.")
