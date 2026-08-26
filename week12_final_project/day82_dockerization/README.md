# Day 82：Docker 与 Docker Compose 可复现运行

## 学习目标

让项目的 Python 版本、依赖、数据和启动命令固化在容器镜像中。Docker 的价值不是“用了容器就更高级”，而是让面试官或同事无需猜本机环境，就能启动相同的 API。

## 核心理论

`Dockerfile` 描述单个镜像：Python 3.11、requirements、RCA 包和演示数据；`docker-compose.yml` 描述运行拓扑：端口映射、环境变量和健康检查。容器内部的 `127.0.0.1:8000` 是 API 进程自身，宿主机访问的是 `127.0.0.1:8012`，这是端口映射 `8012:8000` 的含义。

健康检查通过容器内 Python 访问 `/ready`。它不仅确认进程存活，还验证数据源和报告目录可用；连续失败时 Compose 会把容器标为 unhealthy。

## 文件流

```text
Dockerfile -> image(aiops_rca + data) -> container port 8000
docker-compose.yml -> host port 8012 -> /health /ready /metrics /api/v1/analyses
.dockerignore -> excludes local reports, tests, virtualenv and caches from build context
```

## 终端与浏览器操作

在 Docker Desktop 尚未启动时，可以先做静态交付契约检查，确认镜像入口、健康检查和配置挂载没有缺失：

```powershell
..\.venv\Scripts\python.exe .\day82_dockerization\validate_container.py
```

确保 Docker Desktop 已启动。以下在 **PowerShell 终端** 执行：

```powershell
Set-Location C:\path\to\aiops-practice\week12_final_project
docker compose up --build -d
docker compose ps
Invoke-RestMethod http://127.0.0.1:8012/health
docker compose logs aiops-rca-api
```

预期 `docker compose ps` 的状态最终为 `healthy`，PowerShell 返回健康 JSON。随后在 **浏览器** 打开 [http://127.0.0.1:8012/docs](http://127.0.0.1:8012/docs)，按 Day 81 的方法测试版本化分析接口。

结束时在 **终端** 执行：

```powershell
docker compose down
```

## 验收

- 镜像能构建，容器能监听 8000。
- 宿主机能经 8012 访问 `/health`、`/ready`、`/metrics` 和 `/docs`。
- 容器具备明确的 HTTP 健康检查。
- `.dockerignore` 不把本地虚拟环境、测试缓存和生成报告打进镜像。

## 面试复盘

Docker 将“在我电脑上能跑”变成版本化、可复现的部署单元。Compose 则把端口、环境变量、健康检查作为基础设施即代码保存下来。真实 AIOps 平台可由 Kubernetes Deployment、Service 和 Liveness/Readiness Probe 替代这一轻量 Compose 配置。

## 限制与升级

本 Demo 只有一个非 root API 容器，数据随镜像打包，报告写入 Compose volume。生产应挂载只读配置、把报告写到对象存储或数据库，并增加镜像扫描、资源限制和多副本部署。
