import click
from flask import Flask

from app.services.auth_service import AuthService
from app.utils.errors import ApiError


def register_cli_commands(app: Flask) -> None:
    @app.cli.command("create-user")
    @click.option("--email", required=True, help="Account email address.")
    @click.option(
        "--role",
        required=True,
        type=click.Choice(["doctor", "admin"]),
        help="Privileged account role.",
    )
    def create_user(email: str, role: str) -> None:
        """Provision a doctor or admin account from the trusted CLI."""
        password = click.prompt(
            "Password (12-128 characters)",
            hide_input=True,
            confirmation_prompt=True,
        )
        try:
            user = AuthService().provision_user(
                email=email,
                password=password,
                role=role,
            )
        except ApiError as error:
            raise click.ClickException(error.message) from error
        click.echo(f"Created {user.role} account for {user.email}.")
