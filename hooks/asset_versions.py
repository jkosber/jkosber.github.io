import re
from hashlib import sha256
from pathlib import Path


def on_env(env, *, config, files):
    docs_dir = Path(config["docs_dir"])
    env.globals["portfolio_asset_versions"] = {
        name: sha256((docs_dir / path).read_bytes()).hexdigest()[:12]
        for name, path in {
            "css": "stylesheets/portfolio.css",
            "js": "javascripts/portfolio.js",
        }.items()
    }
    return env


def on_post_build(*, config):
    """Publish the stylesheet without its comments and indentation; the source keeps both."""
    path = Path(config["site_dir"]) / "stylesheets" / "portfolio.css"
    css = re.sub(r"/\*.*?\*/", "", path.read_text(encoding="utf-8"), flags=re.DOTALL)
    path.write_text(re.sub(r"\s*\n\s*", "\n", css).strip() + "\n", encoding="utf-8")
