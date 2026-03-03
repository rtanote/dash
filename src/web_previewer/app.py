"""Flask application for the DASH camera path previewer."""

from __future__ import annotations

from pathlib import Path

from flask import Flask

from .api import api


def create_app() -> Flask:
    """Create and configure the Flask app."""
    app = Flask(
        __name__,
        template_folder=str(Path(__file__).parent / "templates"),
        static_folder=str(Path(__file__).parent / "static"),
    )
    app.register_blueprint(api, url_prefix="/api")

    @app.route("/")
    def index():
        from flask import render_template
        return render_template("index.html")

    return app


def main():
    """Entry point for the web previewer."""
    app = create_app()
    print("DASH Previewer: http://localhost:5000")
    app.run(host="127.0.0.1", port=5000, debug=True)


if __name__ == "__main__":
    main()
