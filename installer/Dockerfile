FROM docker:27-cli
COPY compose.yaml /opt/all-private/compose.yaml
COPY entrypoint.sh /usr/local/bin/all-private-install
RUN chmod 755 /usr/local/bin/all-private-install && docker compose version
ENTRYPOINT ["all-private-install"]
