# Canadian Retirement Simulator (Docker & Production Deployment Guide)

The project includes a production-ready `Dockerfile` and `docker-compose.yml` configured for zero-friction containerized deployment.

## Dependencies

Python dependencies are pinned in `requirements.txt` and installed automatically during the Docker build. The year-by-year table uses [ITables](https://itables.org/) (`itables==2.9.1`), which renders interactive DataTables with **no external CDN dependency** — the entire DataTables bundle is embedded in the component, so the container requires no outbound internet access at runtime for the table to function.

If `itables` is not installed, the app automatically falls back to the native `st.dataframe` rendering (reduced features: no per-column filters or search box).

## Prerequisites
- Docker & Docker Compose (or Podman)

## Build & Run via Docker Compose
1. Navigate to the project directory:
   ```bash
   cd ~/<path>/retirementsim
   ```
2. Build and start the container in the background:
   ```bash
   docker-compose up --build -d
   ```
3. Access the Streamlit app in your browser:
   ```
   http://localhost:8501
   ```