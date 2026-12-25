如有技术问题或功能建议，请联系Imranjan Mamtimin：[![点击联系](https://img.shields.io/badge/点击联系-8A2BE2)](https://www.imranjan.cn/about)。

# **yigui-server**

这是 Yigui 的后端源码，供项目演示和开发参考。仓库不含部署凭据、用户数据或运行日志。项目包含用户认证、3D 模型处理和服装设计三大核心模块。

## **🚀 项目结构**

本项目由三个独立的 FastAPI 服务组成，分别位于各自的目录中：

1. **user-server(端口8001)**:

   * **功能**: 负责用户注册、登录、身份验证 (JWT)、信息管理和头像上传。
   * **核心文件**: auth\_api.py, db.py, email\_utils.py
   * **数据库**: MySQL

2. **model-server(端口8000)**:

   * **功能**: 处理和生成用户的 3D 数字人模型。
   * **核心文件**: main.py, model\_utils.py
   * **管理脚本**: manage\_model\_server.sh

3. **design-server(端口8002)**:

   * **功能**: 负责服装设计、模型渲染等后台异步任务。
   * **核心文件**: design\_api.py, task\_processor.py (Dramatiq 后台任务)
   * **管理脚本**: manage\_design\_server.sh

4. **configs**:

   * **功能**: 存放核心服务的配置文件。
   * **nginx.conf**: Nginx 的站点配置文件，用于反向代理和路由流量到各个 FastAPI 服务。

## 环境配置

三个 FastAPI 服务使用 MySQL。启动前准备好本机的 `yigui` 数据库和表，给 `yigui_user` 设置独立的新密码。模型与设计流程还依赖 Blender，设计任务通过 Redis 和 Dramatiq 运行。部署前检查脚本中的 Linux 路径。

由服务管理器注入以下环境变量。请勿将真实值写进源码、启动脚本或 Git。程序不会自动加载 `.env` 文件。

| 变量 | 使用范围 | 用途 |
| --- | --- | --- |
| `YIGUI_MYSQL_PASSWORD` | 三个服务及设计任务进程 | MySQL 密码 |
| `YIGUI_JWT_SECRET` | 三个 API 服务 | 同一个随机签名密钥，至少 32 字节。更换后旧登录令牌失效 |
| `YIGUI_EMAIL_FROM` | 用户服务 | 可选，QQ 邮箱发件地址 |
| `YIGUI_EMAIL_AUTH_CODE` | 用户服务 | 可选，独立的 SMTP 授权码 |

不需要注册时可留空两项邮件配置。缺少其中任一项时，服务不会连接邮箱，也不会创建新账号。已验证账号仍可登录。

## 启动示例

以下命令从仓库根目录执行，假定三个服务的 Python 环境和依赖已就绪。用户服务使用 FastAPI、Uvicorn、SQLAlchemy、PyMySQL 和 PyJWT。模型和设计服务各自使用目录下的 `requirements.txt` 和 `env/`。

```bash
(cd user-server && nohup uvicorn auth_api:app --host 127.0.0.1 --port 8001 --no-access-log > log.txt 2>&1 &)
(cd model-server && ./manage_model_server.sh start)
(cd design-server && ./manage_design_server.sh start)
```

`configs/nginx.conf` 是原站点的路由示例。请替换域名和证书路径，使用 Certbot 为自己的站点签发和续期。旧客户端会把登录令牌放在查询参数里，请避免记录完整请求地址。

此版本仅适用于隔离的演示环境。原有账号逻辑仍以明文存储用户密码，接入真实用户前需要迁移到密码哈希并更新客户端的令牌传递方式。
