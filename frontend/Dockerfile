# Development image: runs the Vite dev server with hot reload.
# Production does NOT use this server: build static files with `npm run build`
# and serve frontend/dist from a CDN/static host (see README).
FROM node:24-alpine

WORKDIR /app

COPY package.json package-lock.json ./
RUN npm ci --no-fund --no-audit

COPY . .

EXPOSE 5173

CMD ["npm", "run", "dev"]
