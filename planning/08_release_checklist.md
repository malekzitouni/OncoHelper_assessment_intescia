# Release checklist

Before sharing the repository link:

- [ ] Add a valid `GEMINI_API_KEY` locally only; never commit `.env`.
- [ ] Install dependencies in a clean Python 3.11 environment.
- [ ] Run `python -m src.helpers.init_vectorstore`.
- [ ] Run `uvicorn src.server.app:app --reload`.
- [ ] Run `python -m src.user_interface.app` in a second terminal.
- [ ] Verify one demo question end-to-end.
- [ ] Run `python -m pytest -q` and confirm all tests pass.
- [ ] Confirm `git status` is clean.
- [ ] Push the repository to a **public** GitHub repository.
- [ ] Open the public repo in an incognito/private browser window to verify access.
- [ ] Record a short demo video using `planning/07_demo_script.md`.
- [ ] Open the video link in an incognito/private window to verify access.
- [ ] Share the public repository link and demo-video link.

Recommended message contents:

- Public GitHub repository link.
- Demo video link.
- One sentence noting that `planning/` contains the working notes/handoffs and `agent_logs/` contains the available coding-agent artifacts.
