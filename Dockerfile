FROM node:24-slim AS ui
WORKDIR /ui
RUN npm install -g pnpm@11
COPY package.json pnpm-lock.yaml pnpm-workspace.yaml ./
RUN pnpm install --frozen-lockfile
COPY index.html src.jsx style.css vite.config.js ./
RUN pnpm run build

FROM python:3.14-slim
WORKDIR /app
RUN apt-get update && apt-get install -y --no-install-recommends libgomp1 && rm -rf /var/lib/apt/lists/*
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY main.py rag.py benchmark.py ./
COPY --from=ui /ui/dist dist
USER 1000
EXPOSE 7860
CMD ["uvicorn","main:app","--host","0.0.0.0","--port","7860"]

