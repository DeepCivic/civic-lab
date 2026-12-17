#   docker run -i --rm IMAGE                                  # stdio MCP server (default)
#   docker run --rm -p 8000:8000 IMAGE --http                 # streamable-HTTP on /mcp, stateless
#   docker run --rm -p 8000:8000 -e MCP_TRANSPORT=http IMAGE  # the same, set by environment
# Everything is offline: the dictionary, phrase data and pronouncing dictionary ship in the image.
# Multi-arch: `docker buildx build --platform linux/amd64,linux/arm64 .`
# A host that can only run the image as it starts, such as AWS Bedrock AgentCore Runtime (linux/arm64, HTTP), builds
# it with HTTP as the default: `docker buildx build --platform linux/arm64 --build-arg MCP_TRANSPORT=http .`
FROM python:3.15-slim

LABEL io.modelcontextprotocol.server.name="io.github.DeepCivic/writing-au" \
      org.opencontainers.image.source="https://github.com/DeepCivic/civic-lab" \
      org.opencontainers.image.description="Deterministic Australian English writing checks: spelling, grammar and reading level, offline." \
      org.opencontainers.image.licenses="Apache-2.0"

WORKDIR /app
COPY pyproject.toml README.md LICENSE NOTICE ./
COPY src ./src
RUN pip install --no-cache-dir . \
 && useradd --create-home --uid 10001 writer

# stdio unless built or run with MCP_TRANSPORT=http. HOST=0.0.0.0 only matters in HTTP mode, where the container
# port is the boundary; publish it deliberately.
ARG MCP_TRANSPORT=stdio
ENV MCP_TRANSPORT=${MCP_TRANSPORT} \
    HOST=0.0.0.0 \
    PORT=8000 \
    PYTHONUNBUFFERED=1
USER writer
EXPOSE 8000

ENTRYPOINT ["writing-au"]
