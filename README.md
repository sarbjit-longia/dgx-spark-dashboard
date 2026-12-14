# DGX Spark Dashboard

See what happens to GPU load, shared memory and response time when an inference workload gets busy. This is a native Grafana dashboard for one NVIDIA DGX Spark (GB10) with a Prometheus configuration and six alert rules. Everything runs locally. Edit panels in Grafana or version their JSON in Git.

The first screen pairs six live readings with gauges and synchronized trends. Expand the rows to inspect process allocations, thermal limits, CPU stalls, swap, NVMe, traffic and collector health. Optional LiteLLM and cAdvisor rows are collapsed on a fresh install.

![Grafana overview with synthetic GPU, CPU, load and shared memory data](docs/overview.png)

*Preview rendered with synthetic telemetry.*

## Run on a Spark

Requires Linux, Docker Compose v2 or newer, the NVIDIA Container Toolkit and a working `nvidia-smi`. The stack uses host networking. Check that loopback ports 3000, 9090, 9100 and 9835 are free. Exporters use the host PID namespace and Node Exporter reads the host filesystem through a read-only mount.

```sh
git clone https://github.com/sarbjit-longia/dgx-spark-dashboard.git
cd dgx-spark-dashboard
umask 077
test -e .env || openssl rand -hex 24 | sed 's/^/GRAFANA_ADMIN_PASSWORD=/' > .env
docker compose up -d
docker compose ps
```

From another computer forward Grafana over SSH. With NVIDIA Sync you can also add a custom app with port 3000 and the same URL.

```sh
ssh -N -L 3000:127.0.0.1:3000 user@spark-host
```

Open [the dashboard](http://localhost:3000/d/dgx-spark) and sign in as `admin` with the password in the Spark's `.env`. The password initializes the Grafana volume only once. To allow read-only access without a login for anyone with local port access, set `GRAFANA_LOCAL_VIEWER=true` in `.env` and recreate Grafana. This includes access to the Prometheus data source. Keep the listeners private.

The scrape interval is 15 seconds. Rate charts need at least two samples. Inspect [targets](http://127.0.0.1:9090/targets) and [alerts](http://127.0.0.1:9090/alerts) on the host. Prometheus evaluates missing targets, failed GPU collection, low memory, OOM kills, root disk capacity and thermal slowdown. Notification delivery requires your own Alertmanager configuration. Retention is capped at 30 days or 10 GB, whichever is reached first.

## Optional sources

**LiteLLM** — Enable the [Prometheus callback](https://docs.litellm.ai/docs/proxy/prometheus) on the gateway. Copy `prometheus/optional/litellm.yml.example` to `prometheus/optional/litellm.yml`. Set the HTTPS target and supply its CA and bearer token as the indicated files. Give the Prometheus container user (typically UID 65534) read access. Keep these local files out of Git. Inspect labels before enabling this on a shared machine, since gateway metrics can include client identifiers. Restart Prometheus after changing scrape configuration. Verify `up{job="spark-litellm"}` and send a normal streaming request through the gateway. Direct Ollama traffic bypasses this source. Output throughput is tokens per elapsed second across requests. TTFT requires a streaming timing histogram.

**Containers** — The optional overlay uses privileged cAdvisor with access to the Docker and containerd sockets, the host cgroup namespace and host files. To enable it on a trusted host, run the following. Include both Compose files in subsequent management commands.

```sh
cp prometheus/optional/containers.yml.example prometheus/optional/containers.yml
docker compose -f compose.yaml -f compose.containers.yaml up -d
docker compose restart prometheus
```

## Reading and customizing the dashboard

- Shared memory use is `1 - MemAvailable / MemTotal`. GPU process allocations draw from that same pool. GB10 has no separate framebuffer to add to RAM.
- GPU energy estimates use mean sampled draw times the selected duration. Use a fully sampled interval. This measures the GPU power domain, excluding other system components.
- Missing driver fields, unavailable sensors and unused integrations can leave gaps. A missing series is never substituted with a zero. Network panels exclude common virtual interfaces. NVMe charts use whole devices.
- With an existing Grafana instance, import [spark.json](dashboards/spark.json), set the Prometheus data source UID to `spark-prometheus` and use the job names in [prometheus.yml](prometheus/prometheus.yml). The queries assume one Spark per job.
- Use **Save as copy** in Grafana to keep edits across provisioning updates. Export the classic dashboard JSON to share changes. Named volumes persist across `docker compose down`. Avoid removing volumes if you want to keep history.

## Development

Run `python3 tests/check.py` with Prometheus 3.x `promtool` on PATH. This checks panel positions, parses PromQL after expanding Grafana time variables, validates the scrape configuration and exercises alert behavior. Run `GRAFANA_ADMIN_PASSWORD=validation docker compose config -q` to check Compose.

## Credits and license

Independent community project. [MIT](LICENSE) applies to this repository. Upstream tools retain their own licenses.

The design draws inspiration from [RodriMora](https://github.com/RodriMora/dgx-spark-grafana-dashboard) for chart density, [shahizat](https://github.com/shahizat/dgx-spark-dashboard) for shared-memory accounting, [sparkDash](https://github.com/MiaAI-Lab/sparkDash) and [Spark Dashboard](https://github.com/niklasfrick/spark-dashboard) for inference monitoring, and [DGX Spark Observability](https://github.com/cadaverine/dgx-spark-observability) for hardware health. The panels and queries here were authored independently. Metrics come from [Node Exporter](https://github.com/prometheus/node_exporter), [NVIDIA GPU Exporter](https://github.com/utkuozdemir/nvidia_gpu_exporter), and optionally [cAdvisor](https://github.com/google/cadvisor) and [LiteLLM](https://github.com/BerriAI/litellm).
