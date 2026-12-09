# All-private 1.2.4 发行说明（待发布合并稿）

> 仅为本次发布准备的新文件，不替换现有 README，不代表镜像、ZIP 或客户端已上传；真实验收以正式 Release 为准。

## 版本与范围

1.2.4 面向主应用与预览 worker，以及配套客户端。服务数量和 worker 是否独立容器以最终 Compose / release.json 为准；不要沿用“七服务全部健康”的旧口径。未变基础镜像可继续使用原固定版本。

超大样本是实际 PNG：131,030,168 字节（124.96 MiB），4501 × 31600 像素，解码 RGBA 像素内存约 542.57 MiB。1.2.4 使用预览服务生成缩略图 / 分片，客户端读取预览资源，而非自动取完整原图后解码。

原图保持不变。完整原图仅在用户点击“下载原图 / 下载原文件”按钮时进入现有下载保存流程，上限 256 MiB；进入聊天、预览或滚动分片均不等于触发原图下载。

## 一条 Docker 命令（待 installer 发布后使用）

```bash
docker run --rm --pull always -v /var/run/docker.sock:/var/run/docker.sock -v all-private-auto-config:/state ghcr.io/xz900711/all-private/main:installer-1.2.4
```

安装器有当前 Docker 引擎管理权限，仅运行信任的固定版本。保留配置卷和原业务卷。生产配置实际 HTTPS 域名及反向代理；默认本机地址 http://localhost:18082/。

## 手动部署配套下载（固定待发布 URL）

- 服务端 Release：https://github.com/xz900711/All-private-deploy/releases/tag/v1.2.4
- ZIP：https://github.com/xz900711/All-private-deploy/releases/download/v1.2.4/All-private-public-online-1.2.4.zip
- 客户端 Release：https://github.com/xz900711/All-private-deploy/releases/tag/client-v1.2.4

下载后核对 SHA-256，解压到独立目录。首次安装：

```bash
cd All-private-public-online-1.2.4
python3 install.py init --public-url http://localhost:18082 --port 18082
python3 install.py up
python3 install.py status
```

Windows 使用 python。已有配置升级不重新生成密码；空目录不等于空业务卷，并行新装必须不同项目 / 配置卷 / 端口。

初始化教程：https://feishu.doubao.com/docx/ZvmhdboH7o16NrxsH39cWvMmnpc#doxcnZejtmfrcX0YEfWjlztYQOb

## 上线和回滚

升级前记录原镜像摘要、项目和卷；一致性备份数据库、原始附件、运行配置、模块与证书，并单独确认新增预览缓存卷。先测试再重建主应用与预览 worker，不无故重启未变基础服务。禁止 down -v / volume prune 清业务数据。

异常时暂停预览任务，恢复原主应用 / 客户端和相应配置。预览缓存不得覆盖原图；若有数据迁移，应执行已验证恢复方案，不假定旧程序读取新结构。

worker 并发、超时、CPU、内存、临时磁盘、像素上限和输出量以最终构建说明为准。需要验证任务失败清理、权限隔离、预览缓存访问授权及防止无限重试。具体数值尚未确认，不在此稿虚构。

## 发布前必须补齐的证据

- 主应用和预览 worker 的最终镜像摘要、容器 / 卷清单。
- 空卷启动、原数据升级、权限与跨账号回归。
- 真正的 124.96 MiB、4501 × 31600 样本缩略图与分片生成结果。
- 客户端不主动下载原图，按钮下载 / 保存取消 / 超限 / 账号切换测试。
- 安装包版本与哈希、匿名拉取、ZIP 下载校验、Word 链接。
- 上述真实链路完成前保留待验收或预发布，不宣称已实机验收。

Word 新副本：All-private_Docker及客户端1.2.4_大图预览安装说明.docx。旧教程保留为历史基线，不把旧版配图作为预览 worker 已运行的证据。
