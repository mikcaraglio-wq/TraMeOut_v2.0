# ---- Frontend image, built in TWO STAGES ("multi-stage build") ----
#
# Stage 1 "build": a big image with Node.js, used only to turn our React
#                  source code into plain HTML/CSS/JS files.
# Stage 2 (final): a tiny nginx web server that only receives those files.
# Node, npm and node_modules never reach the final image: it is ~50 MB
# instead of ~1 GB, and has less that could be attacked.

# ----- Stage 1: build -----
# Vite 8 needs Node 20.19+ or 22.12+ (see package-lock.json), so Node 22.
FROM node:22-slim AS build
WORKDIR /app

# Same caching trick as in the backend: dependencies first.
# `npm ci` installs EXACTLY what package-lock.json says (reproducible).
COPY package.json package-lock.json ./
RUN npm ci

COPY . .

# The backend address is written INTO the JavaScript at build time
# (see src/api/client.js). We receive it as a build argument.
ARG VITE_API_URL=http://localhost:8000
ENV VITE_API_URL=$VITE_API_URL

RUN npm run build        # produces the folder /app/dist

# ----- Stage 2: serve -----
FROM nginx:alpine
COPY nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=build /app/dist /usr/share/nginx/html
EXPOSE 80
