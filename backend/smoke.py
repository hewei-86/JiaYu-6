"""Run against an isolated SQLite process. No live secrets or API calls."""
import os
import tempfile


def main():
    with tempfile.TemporaryDirectory() as folder:
        os.environ.update(DATABASE_URL="sqlite://", MEDIA_ROOT=folder, ENVIRONMENT="test",
                          COMMUNITY_VECTOR_ENABLED="false")
        from fastapi.testclient import TestClient
        from app.main import app, migrate
        from app.config import settings
        from app.db import engine
        if engine.dialect.name != "sqlite":
            raise RuntimeError("Smoke tests require SQLite")
        migrate()
        # No lifespan: avoid seed writes and background workers.
        with_client = TestClient(app)
        try:
            health=with_client.get("/health")
            assert health.status_code==200 and health.json()["status"]=="ok"
            assert health.headers["x-request-id"]
            for path in ["/admin/metrics/system","/membership/me","/assistant/threads"]:
                response=with_client.get(settings.api_prefix+path)
                assert response.status_code in (401,403), (path,response.status_code)
            assert with_client.get("/openapi.json").status_code==200
        finally:
            with_client.close()
            engine.dispose()
    print("Smoke checks passed")


if __name__=="__main__":
    main()
