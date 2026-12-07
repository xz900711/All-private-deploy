FROM all-private/main:0.2.9-nine-items
USER root
COPY docker /usr/local/bin/docker
COPY docker-compose /usr/local/lib/docker/cli-plugins/docker-compose
COPY compose.yaml /opt/all-private/compose.yaml
COPY entrypoint.sh /usr/local/bin/all-private-install
RUN chmod 755 /usr/local/bin/docker /usr/local/lib/docker/cli-plugins/docker-compose /usr/local/bin/all-private-install && docker compose version
ENTRYPOINT ["all-private-install"]
