# docker/Dockerfile

FROM node:22-alpine

WORKDIR /app

# Create a non-root user
RUN addgroup -S appgroup && \
    adduser -S appuser -G appgroup

USER appuser

CMD ["sh"]