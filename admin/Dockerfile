FROM node:20-alpine AS build
WORKDIR /workspace/app
COPY app/package*.json ./
RUN npm install --no-audit --no-fund
WORKDIR /workspace/admin
COPY admin/package*.json ./
RUN npm install --no-audit --no-fund
COPY admin/ ./
COPY app/src /workspace/app/src
ARG VITE_API_URL=http://localhost:8000
ENV VITE_API_URL=$VITE_API_URL
RUN npm run build
FROM nginx:1.27-alpine
COPY admin/nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=build /workspace/admin/dist /usr/share/nginx/html
EXPOSE 80
