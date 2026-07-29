# Frontend Dockerfile - Multi-stage build
# Stage 1: Development
FROM node:20-alpine AS development

WORKDIR /app

# Copy package files
COPY ./frontend/package*.json ./frontend/.npmrc ./
RUN npm ci

# Copy source code
COPY ./frontend/ ./

EXPOSE 5173

CMD ["npm", "run", "dev", "--", "--host", "0.0.0.0"]

# Stage 2: Production build
FROM node:20-alpine AS builder

WORKDIR /app

COPY ./frontend/package*.json ./frontend/.npmrc ./
RUN npm ci

COPY ./frontend/ ./
RUN npm run build

# Stage 3: Production serve with nginx
FROM nginx:alpine AS production

COPY --from=builder /app/dist /usr/share/nginx/html
COPY ./frontend/nginx.conf /etc/nginx/conf.d/default.conf

EXPOSE 80

CMD ["nginx", "-g", "daemon off;"]
