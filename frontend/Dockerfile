FROM node:24-alpine AS builder

ARG REACT_APP_BACKEND_URL
ARG REACT_APP_AWS_S3_BASE_URL

WORKDIR /app

COPY package.json package-lock.json ./
RUN npm ci

COPY . .

RUN if [ -z "${REACT_APP_BACKEND_URL}" ]; then unset REACT_APP_BACKEND_URL; fi \
    && if [ -z "${REACT_APP_AWS_S3_BASE_URL}" ]; then unset REACT_APP_AWS_S3_BASE_URL; fi \
    && npm run build

FROM nginx:stable-alpine

COPY --from=builder /app/build /usr/share/nginx/html
COPY nginx.conf /etc/nginx/conf.d/default.conf

EXPOSE 80
