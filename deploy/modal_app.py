"""Deploy the synthetic CPU demo: python -m modal deploy deploy/modal_app.py."""

import os
from pathlib import Path

import modal

ROOT = Path(__file__).resolve().parents[1]
APP_NAME = "bidnexus-ai"
# Match the active workspace. Override only when deploying to another Modal account.
PUBLIC_ORIGIN = os.environ.get(
    "BIDNEXUS_PUBLIC_ORIGIN", "https://trungnghia1862--bidnexus-ai-web.us-east.modal.run"
)

image = (
    modal.Image.from_registry("node:22-bookworm-slim", add_python="3.11")
    .pip_install_from_requirements(str(ROOT / "deploy" / "requirements.txt"))
    .add_local_dir(
        ROOT / "frontend", "/app/frontend", copy=True,
        ignore=["node_modules", "dist", ".vite", ".env", ".env.*"],
    )
    .run_commands("cd /app/frontend && npm ci && npm run build && rm -rf node_modules")
    .add_local_dir(
        ROOT / "backend" / "src", "/app/backend/src", copy=True,
        ignore=["**/__pycache__", "**/*.pyc"],
    )
    .add_local_file(
        ROOT / "backend" / "pyproject.toml", "/app/backend/pyproject.toml", copy=True
    )
    # The PDF sandbox runs Python with -I, so source must be installed rather than
    # exposed only through PYTHONPATH (which isolated Python deliberately ignores).
    .run_commands("python -m pip install --no-deps /app/backend")
    .add_local_dir(ROOT / "data" / "synthetic", "/app/data/synthetic", copy=True)
    .env({
        "BIDNEXUS_DEMO_DIR": "/app/data/synthetic",
        "DEMO_PUBLIC_ORIGIN": PUBLIC_ORIGIN,
    })
)

app = modal.App(APP_NAME, image=image)


@app.function(cpu=1, memory=1024, timeout=60, scaledown_window=120, max_containers=2)
@modal.asgi_app(label="bidnexus-ai-web")
def web():
    from bidnexus.main import create_app
    from bidnexus.static import mount_frontend

    application = create_app()
    mount_frontend(application, Path("/app/frontend/dist"))
    return application
