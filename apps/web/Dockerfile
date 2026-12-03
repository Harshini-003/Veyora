FROM node:24-bookworm-slim AS build
WORKDIR /app
COPY apps/web/package*.json ./
RUN npm ci
COPY apps/web/ .
ARG VEYORA_API_URL=http://api:8000
ENV VEYORA_API_URL=$VEYORA_API_URL NEXT_TELEMETRY_DISABLED=1
RUN npm run build
FROM build
ENV NODE_ENV=production
USER node
EXPOSE 3000
CMD ["npm", "run", "start", "--", "--hostname", "0.0.0.0"]
