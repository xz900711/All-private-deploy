FROM ghcr.io/xz900711/all-private/main:installer-1.2.4@sha256:eb9e598715f40132ed84818d5b577a84204f2422ca151a54ed1c7f74b0a39fde
COPY compose.yaml /opt/all-private/compose.yaml
COPY entrypoint.sh /usr/local/bin/all-private-install
RUN chmod 755 /usr/local/bin/all-private-install && sh -n /usr/local/bin/all-private-install && docker compose version
ENTRYPOINT ["all-private-install"]
