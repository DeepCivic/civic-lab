#   docker run -i --rm IMAGE                                  # stdio MCP server (default)
#   docker run --rm -p 8000:8000 IMAGE serve --http           # streamable-HTTP /mcp
#   docker run --rm IMAGE find open tender minimum time       # look something up from the command line
# Everything is offline: the knowledge base ships in the image and no network access is needed.
# Multi-arch: `docker buildx build --platform linux/amd64,linux/arm64 .`
FROM python:3.15-slim

LABEL io.modelcontextprotocol.server.name="io.github.DeepCivic/procurement-grants-au" \
      org.opencontainers.image.source="https://github.com/DeepCivic/civic-lab" \
      org.opencontainers.image.description="The Commonwealth's procurement and grants rules, verbatim, for people outside government. Not legal advice." \
      org.opencontainers.image.licenses="Apache-2.0"

WORKDIR /app
COPY pyproject.toml README.md LICENSE NOTICE ./
COPY src ./src
RUN pip install --no-cache-dir . \
 && useradd --create-home --uid 10001 reader

# HOST=0.0.0.0 only matters with --http, where the container port is the boundary; publish it deliberately.
ENV HOST=0.0.0.0 \
    PORT=8000 \
    PYTHONUNBUFFERED=1
USER reader
EXPOSE 8000

ENTRYPOINT ["procurement-grants-au"]
CMD ["serve"]
