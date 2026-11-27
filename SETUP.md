# Day 1 setup (run these yourself)

```bash
cd ~/Documents/recchaos

# 1. Python env + docs
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt -r requirements-docs.txt
mkdocs serve            # open http://127.0.0.1:8000 to check the site

# 2. Git
git init -b main
git add .
git commit -m "Day 1: repo scaffold, docs site, ADR-001"

# 3. GitHub (log in with your own account first: gh auth login)
gh repo create recchaos --public --source . --push

# 4. Docs on GitHub Pages
#    The workflow in .github/workflows/docs.yml deploys on every push to main.
#    After the first push: GitHub repo → Settings → Pages → Source: "Deploy from a branch" → gh-pages / root.
```

If your GitHub username isn't `leninjacobregi`, fix `repo_url` in `mkdocs.yml`.

Then: create a GitHub Projects board (Todo / Doing / Done) and add the Day 1 checklist from `docs/roadmap.md`.
