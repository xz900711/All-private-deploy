# All-private Docker 在线安装

公开部署仓库，仅提供安装入口、Compose和文档。业务源码在私有仓库维护；应用运行镜像公开，可匿名拉取。固定版本：`1.2.0`，平台：Linux amd64。

## 一条 Docker 命令自动部署（推荐）

先启动Docker Engine；Windows使用Docker Desktop的Linux容器。无需下载本仓库、无需Python、无需docker login。

```bash
docker run --rm --pull always -v /var/run/docker.sock:/var/run/docker.sock -v all-private-auto-config:/state ghcr.io/xz900711/all-private/main:installer-1.2.4
```

命令会：拉取安装器→生成随机配置→拉取七个服务镜像→创建容器及数据卷→启动并等待健康。完成后打开 **http://localhost:18082/**，填写自己的企业参数完成初始化。安装器退出后业务容器继续运行。

**权限说明：**安装器挂载Docker socket，具有管理此Docker引擎容器的权限；仅运行你信任的安装器版本。命令不挂载客户主机源码或根目录，不读取旧客户卷。`all-private-auto-config`保存本次随机密码，请保留并备份。公开镜像不含真实企业Secret、客户数据库或原服务器令牌。

### 自定义域名/端口/项目

服务器HTTPS需自行配置域名证书及反向代理。单条命令示例（替换域名）：

```bash
docker run --rm --pull always -v /var/run/docker.sock:/var/run/docker.sock -v all-private-customer1-config:/state -e PROJECT_NAME=all-private-customer1 -e HTTP_PORT=18082 -e PUBLIC_BASE_URL=https://app.example.com ghcr.io/xz900711/all-private/main:installer-1.2.4
```

默认HTTP只绑定127.0.0.1，由反向代理访问。如果要直接HTTP对外，可额外设`-e HTTP_BIND=0.0.0.0`，PUBLIC_BASE_URL填实际服务器IP和端口，并在云安全组/防火墙放行；生产企业扫码建议使用HTTPS域名。

同一配置卷再次运行会保留原配置，不通过环境变量偷偷更换密码。并行新客户需不同PROJECT_NAME、配置卷和端口；如已有项目数据但找不到配置卷，安装器停止，避免用新密码连接旧数据库。不要删除配置卷或业务数据卷来解决启动问题。

## 手动分步部署

```bash
git clone https://github.com/xz900711/All-private-deploy.git
cd All-private-deploy
python3 install.py init --public-url http://localhost:18082 --port 18082
python3 install.py up
python3 install.py status
```

Windows用python替代python3。也可在生成.env后直接使用：

```bash
docker compose --env-file .env -f compose.yaml up -d --pull always --wait --wait-timeout 300
```

## 检查及日常管理

```bash
docker ps --filter label=com.docker.compose.project=all-private-auto
```

七个服务main/db/redis/minio/nats/httpbatch/wxfinance应healthy。`pull`只下载不会启动；安装器和Compose up才负责启动。

数据位于项目named volumes，停止容器不删除数据。升级前备份全部卷及配置；不要`down -v`或`docker volume prune`。官方AI服务授权和企业参数属于每个客户独立配置，不封进公开镜像。

## 验证记录

本地已用空Docker登录配置运行安装器，在隔离项目和28084端口自动创建全部七服务，全部healthy；初始化接口HTTP200、init=false。已有18082项目未受影响。客户网络、域名HTTPS、企业审批及外部服务授权仍需本环境验证。

## 仓库布局

- `installer/`：安装器入口源码及Compose。
- `compose.yaml`、`install.py`：可选手动部署文件。
- `images.lock.json`：运行版本镜像ID/摘要记录。

本仓库不包含私有业务源码、数据库或密钥。GitHub分支无法独立设置可见性，因此公开安装仓库与私有源码仓库分开维护。


## 1.2.1 修复发行

服务端主应用1.2.1，基础服务仍1.2.0。修复匹配素材字段、上下文双向及媒体pending保护。

- 服务端配套包：https://github.com/xz900711/All-private-deploy/releases/tag/v1.2.1
- 客户端预发布：https://github.com/xz900711/All-private-deploy/releases/tag/client-v1.2.1

客户端UIA/图片预览尚待实机验证，预发布不等于稳定发送验收。服务端新装和已有客户主容器更新已验证；升级前仍须备份配置和全部卷。当前主机约3秒操作节奏不含控件探测和归档延迟。


## 1.2.2 企业归档媒体

主应用1.2.2，基础服务1.2.0。附件增加可信size/mime_type/filename。客户端预览32MiB，原件流式下载256MiB；超大附件不要反复重试预览，应使用下载原文件。

下载及教程：https://github.com/xz900711/All-private-deploy/releases/tag/v1.2.2
客户端预发布：https://github.com/xz900711/All-private-deploy/releases/tag/client-v1.2.2

128MiB分块fixture通过，真实客户附件及系统保存对话框仍需验证，客户端暂为预发布。旧企业发送UIA/图片预览实机限制仍保留。


## 1.2.4 大图预览

新增独立preview-worker，共八服务，主应用和worker1.2.4、基础服务1.2.0。原图只通过手动下载，预览是经过会话授权的缩略图与分片。为worker额外预留2GiB内存/CPU1和私有预览卷空间。

- 服务端和配套ZIP/教程：https://github.com/xz900711/All-private-deploy/releases/tag/v1.2.4
- 客户端预发布：https://github.com/xz900711/All-private-deploy/releases/tag/client-v1.2.4

真实125MiB长图在隔离与生产worker处理成功，源文件不变。真实登录客户端显示/滚动/保存全流程仍待验证。升级前备份配置和全部卷，不down -v。
