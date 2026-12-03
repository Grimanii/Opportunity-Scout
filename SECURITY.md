# Security

## Report a problem

Please don't open a public issue for a security problem. Use **Report a vulnerability** on the repository's Security tab, which sends a private report to the maintainers. You should get an answer within a week.

Things worth reporting:

- a way for a web page or review text to make the agents run commands or write outside `scout/`,
- a way for the report page (`report.html`) to run script from fetched content,
- `install.sh` changing or deleting files that are not the kit's own.

## What the kit does with your data

- Your idea and search keywords are sent as web searches and page fetches through Claude Code, as with any Claude Code web search.
- `scout/team.md`, `scout/event.md` and the results in `scout/runs/` stay in your project folder. The agents read `team.md`, so don't put passwords or secrets in it.
- Two scripts go online, and only with search words or repository names: `fetch_signals.py` reads public APIs (Hacker News, GitHub search, Apple App Store, Reddit), and `check_repos.py` runs `git ls-remote` and a shallow clone against GitHub to check a repository. The other scripts work offline.
- Text from the web is treated as data, not instructions. Agents are told to ignore instructions found in pages, and the report page escapes all fetched text.
