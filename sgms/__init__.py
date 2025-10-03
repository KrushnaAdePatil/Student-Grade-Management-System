"""Student Grade Management System (SGMS) application package."""

from __future__ import annotations

from flask import Flask

from config import Config
from sgms.database import close_db, init_db
from sgms.routes.api import api_bp
from sgms.routes.web import web_bp


def create_app(config_class=Config, seed_data: bool = True) -> Flask:
    """Application factory creating and configuring the Flask SGMS application."""
    app = Flask(
        __name__,
        template_folder="templates",
        static_folder="static",
    )
    app.config.from_object(config_class)

    app.teardown_appcontext(close_db)
    app.register_blueprint(web_bp)
    app.register_blueprint(api_bp)

    with app.app_context():
        init_db(seed=seed_data)

    return app
