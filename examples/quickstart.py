"""Velox Full-Stack Quickstart Example."""
import os

from velox import (
    API,
    AdminPanel,
    CORS,
    Cache,
    Column,
    Database,
    DebugToolbar,
    JWTManager,
    Model,
    ModelView,
    Namespace,
    Resource,
    SecurityHeaders,
    Velox,
    jsonify,
)

app = Velox(
    __name__,
    secret_key=os.getenv("VELOX_SECRET_KEY"),
    debug=os.getenv("VELOX_DEBUG", "0").lower() in ("1", "true", "yes"),
)
CORS(app)
SecurityHeaders(app)
DebugToolbar(app)
cache = Cache(app)
jwt = JWTManager(app)
db = Database(os.getenv("VELOX_DATABASE_URI", ":memory:"), app=app)


@db.register
class Project(Model):
    __tablename__ = "projects"
    id = Column("INTEGER", primary_key=True)
    name = Column("TEXT", nullable=False)
    status = Column("TEXT", default="active")


db.create_all()
db.add(Project(name="Velox Core", status="stable"))

admin = AdminPanel(app, title="Velox Admin")
admin.add_view(ModelView(Project, db))

api = API(app, title="Velox Demo API", version="2.0.0")
ns = Namespace("projects", path="/projects")


@ns.route("/")
class ProjectList(Resource):
    def get(self):
        """List all projects."""
        return jsonify([p.to_dict() for p in db.all(Project)])


api.add_namespace(ns)


@app.get("/")
def home():
    return jsonify({"framework": "Velox", "docs": "/docs", "admin": "/admin", "api": "/api/projects/"})


if __name__ == "__main__":
    app.run(
        host=os.getenv("VELOX_HOST", "127.0.0.1"),
        port=int(os.getenv("VELOX_PORT", "8000")),
    )
