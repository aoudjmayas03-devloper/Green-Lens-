FROM node:20-alpine AS build
WORKDIR /workspace
COPY admin/package*.json ./admin/
WORKDIR /workspace/admin
RUN npm install --no-audit --no-fund
COPY admin/ ./
COPY app/src /workspace/app/src
RUN npm run build
FROM nginx:1.27-alpine
COPY admin/nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=build /workspace/admin/dist /usr/share/nginx/html
EXPOSE 80
