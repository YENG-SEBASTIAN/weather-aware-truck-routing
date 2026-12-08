FROM node:24-alpine AS deps

WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci --no-fund --no-audit


FROM deps AS development

COPY . .
EXPOSE 5173
CMD ["npm", "run", "dev"]


FROM deps AS build

# Vite inlines VITE_* values at build time.
ARG VITE_API_BASE_URL
ARG VITE_MAPBOX_ACCESS_TOKEN=""
ENV VITE_API_BASE_URL=$VITE_API_BASE_URL \
    VITE_MAPBOX_ACCESS_TOKEN=$VITE_MAPBOX_ACCESS_TOKEN
COPY . .
RUN npm run build


FROM nginx:1.27-alpine AS production

COPY nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=build /app/dist /usr/share/nginx/html
EXPOSE 80
