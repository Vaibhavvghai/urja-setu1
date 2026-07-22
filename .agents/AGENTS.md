# Development & Package Installation Rules

- **Global Package Installation**: All dependencies, packages, and tools required for development, testing, and future improvements must be installed directly globally (e.g., system-wide or user global environment using `npm install -g`, `uv tool install`, or `pip install --break-system-packages`) instead of using isolated virtual environments (`.venv`, `venv`, etc.).
