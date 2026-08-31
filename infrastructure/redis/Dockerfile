FROM alpine:3.20

RUN apk add --no-cache redis

EXPOSE 6379

CMD ["redis-server", "--appendonly", "yes"]
