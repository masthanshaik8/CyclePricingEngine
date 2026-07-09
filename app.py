from flask import Flask
from config import Config
from extensions import db


def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)

    db.init_app(app)

    from routes.dashboard import dashboard_bp
    from routes.components import components_bp
    from routes.bicycles import bicycles_bp
    from routes.quotations import quotations_bp

    app.register_blueprint(dashboard_bp)
    app.register_blueprint(components_bp)
    app.register_blueprint(bicycles_bp)
    app.register_blueprint(quotations_bp)

    with app.app_context():
        db.create_all()  

    return app


app = create_app()

if __name__ == "__main__":
    app.run(
        host="127.0.0.1",
        port=5001,
        debug=True,
        use_reloader=False
    )
