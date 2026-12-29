# All-private 1.3.2-r1 部署指南

在运行 Linux amd64 容器的 Docker Engine 上部署。Windows 请先将 Docker Desktop 切换到 Linux 容器。新装默认只监听本机，完成后在本机浏览器打开 [初始化页面](http://localhost:18082/)。

本仓库存放安装器、Compose 文件和部署文档。业务模块、客户数据、企业参数和部署密钥由各自环境管理。正式下载请使用 [1.3.2-r1 发布页](https://github.com/xz900711/All-private-deploy/releases/tag/v1.3.2-r1) 并核对发行文件的 SHA-256。

| 组件 | 版本与用途 |
| --- | --- |
| main、preview-worker | 共享 `ghcr.io/xz900711/all-private/main:1.3.2-r1`，分别提供应用和附件预览服务 |
| db、redis、minio、nats、httpbatch、wxfinance | 保持 `1.2.0`，共六个基础镜像 |
| 一键安装器 | `ghcr.io/xz900711/all-private/main:installer-1.3.2-r1`，运行完成后退出 |

八个常驻服务共用七个运行镜像。Windows 客户端单独安装。预览服务使用共享的私有缓存卷，不开放宿主机端口。

## 一键安装

安装器挂载 Docker socket，可管理当前引擎。请仅在信任该安装器的主机运行。默认项目名为 `all-private-auto`，配置卷为 `all-private-auto-config`。

```bash
docker run --rm --pull always -v /var/run/docker.sock:/var/run/docker.sock -v all-private-auto-config:/state ghcr.io/xz900711/all-private/main:installer-1.3.2-r1
```

初次运行会生成随机凭据、拉取运行镜像、创建数据卷并等待八项健康检查。退出后业务服务继续运行。保留配置卷及项目的全部数据卷。安装器复用已有配置时保留原密码、端口和域名。

首次部署到域名时，请将示例域名替换为自己的 HTTPS 地址，另行配置证书与反向代理。不同安装实例使用独立的项目名、配置卷和宿主机端口。

```bash
docker run --rm --pull always -v /var/run/docker.sock:/var/run/docker.sock -v all-private-site-config:/state -e PROJECT_NAME=all-private-site -e HTTP_PORT=18083 -e PUBLIC_BASE_URL=https://app.example.com ghcr.io/xz900711/all-private/main:installer-1.3.2-r1
```

## 手动安装和镜像校验

下载并解压本版部署包，进入含 `install.py` 的目录。需要 Python 3.9 以上和 Docker Compose v2 或更新版本。Windows 可将下列命令中的 `python3` 换成 `python`。

```bash
python3 install.py init --public-url http://localhost:18082 --port 18082
python3 install.py pull
python3 install.py verify-images
python3 install.py up --no-pull
python3 install.py status
```

首次运行 `init` 生成本地 `.env`，默认项目名为 `all-private`。重复运行会保留文件。手动安装和一键安装各自管理配置，升级时请沿用原安装方式。

`images.lock.json` 记录运行镜像的标签、仓库摘要、Linux amd64 清单摘要和镜像配置摘要。手动运行 `verify-images` 会核对本机的七个镜像。核验失败时请先确认部署包版本并重新拉取匹配镜像。

已在目标主机准备好七个运行镜像时，手动安装可跳过 `pull`。一键安装还需准备安装器镜像，并将 `--pull always` 替换为 `--pull never -e NO_PULL=1`。部署包不含镜像层。

## 从 1.2.4 升级

1. 记录原项目名、域名、端口和镜像摘要，保存原部署包。一致性备份配置、数据库、对象存储和项目全部数据卷，确认备份可恢复。
2. 一键安装的实例沿用原项目名和配置卷，重复执行本版安装命令。手动安装的实例保留原 `.env`，更新同目录下的 `compose.yaml`、`install.py` 和 `images.lock.json`，再按上节执行 `pull`、`verify-images`、`up --no-pull` 和 `status`。旧配置可直接使用。
3. 确认八个容器均为 `healthy`，查看原数据、登录与预览功能。新装时初始化接口应返回 HTTP 200，已有部署不应再次执行企业初始化。
4. 回滚前暂停写入和后台任务，使用原配置及部署包恢复服务。如果数据库结构或模块数据发生变化，先从对应备份恢复并检查兼容性。保留所有原卷，避免使用 `down -v` 或 `volume prune`。

一键安装运行状态可用以下命令查看，自定义项目请替换名称。

```bash
docker ps --filter label=com.docker.compose.project=all-private-auto
```

## 可选的企业微信群控桥接

默认关闭。需要对接时，由企业管理员在受控环境中编辑安装目录的 `.env` 或一键安装配置卷内的 `/state/.env`，重建主应用使配置生效。仅主应用接收以下四项配置，基础服务和预览服务沿用原配置。

| 配置键 | 默认值 | 用途 |
| --- | --- | --- |
| `WECOM_MONITOR_ENABLED` | `0` | 对接服务就绪后设为 `1` |
| `WECOM_MONITOR_BRIDGE_SECRET` | 空 | 企业独立生成的桥接密钥，与上游约定一致，至少 32 字节 |
| `WECOM_MONITOR_UPSTREAM_URL` | 空 | 企业运维方指定的上游 HTTPS 服务地址 |
| `WECOM_MONITOR_SOURCE_ID` | 空 | 与上游登记一致的数据源标识 |

使用每行一个 `KEY=value` 的格式。请将凭据保存在本地配置或企业密钥管理设施中，向他人提供排查资料时移除配置值。上游服务、企业授权和员工端在线状态需由部署方验证。
