FROM node:22-alpine
WORKDIR /app
ENV NEXT_TELEMETRY_DISABLED=1
COPY . .
RUN --mount=type=secret,id=build-ca,required=false \
    --mount=type=tmpfs,target=/app/node_modules \
    --mount=type=tmpfs,target=/tmp/npm \
    if [ -f /run/secrets/build-ca ]; then export NODE_EXTRA_CA_CERTS=/run/secrets/build-ca; fi; \
    npm ci --cache /tmp/npm && npm run build && \
    cp -a .next/static .next/standalone/.next/ && \
    chmod -R a+rX .next/standalone
ENV HOSTNAME=0.0.0.0 PORT=3000 NODE_ENV=production
USER node
CMD ["node", ".next/standalone/server.js"]
