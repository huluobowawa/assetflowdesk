# AssetFlow Desk

> 🌐 README Language: [中文](#中文说明) | [English](#english-guide)
>
> Current version: `0.5.0`

AssetFlow Desk 是一个基于 `FastAPI + SQLAlchemy + SQLite + Streamlit` 的 IT 资产与库存管理系统。

## 中文说明

### 项目简介

AssetFlow Desk 适合内部团队使用，已经覆盖：

- 首页总览：固定资产总值、库存价值、状态统计、分类分布
- 库存管理：采购记录、未报销列表、导入导出、搜索筛选分页
- 固定资产管理：固定资产列表、扩展字段、导入导出、搜索筛选分页
- 固定资产登记管理：领取、归还、维修、报废、离职归还/交接、流转记录
- 账号权限：管理员 / 普通用户、登录、修改密码、记住登录状态、账号管理
- Ubuntu 部署准备：Linux 启动脚本、`systemd` 示例、`nginx` 反向代理示例

### 目录结构

```text
backend/                         后端 API
frontend/                        Streamlit 前端
tests/                           冒烟测试
deploy/ubuntu/                   Ubuntu 部署示例
manage.py                        统一开发/启动管理脚本
Makefile                         常用开发命令入口
scripts/compat/                  兼容包装脚本（非主入口）
system_config.example.json       示例配置
system_config.json               本地真实配置（已忽略）
```

### Python 版本要求

- 需要 `Python 3.10+`
- 当前已验证环境：`Python 3.10.4`
- `Python 3.9` 及以下不支持

### 快速启动

#### Windows

```powershell
python manage.py install
Copy-Item system_config.example.json system_config.json
python manage.py start
```

#### Ubuntu / Linux

```bash
python3 manage.py install
cp system_config.example.json system_config.json
python3 manage.py start
```

### 配置说明

项目支持本地 `system_config.json` 配置：

- `backend.host` / `backend.port`
- `frontend.host` / `frontend.port`
- `auth.default_admin_username`
- `auth.default_admin_password`
- `auth.secret_key`
- `database.url`

说明：

- 没有 `system_config.json` 也不会报错，会自动使用默认值
- `system_config.json` 已加入 `.gitignore`
- 推荐把 `system_config.example.json` 复制为本地配置文件再修改

### Ubuntu 部署

仓库已经附带：

- `deploy/ubuntu/install_ubuntu.sh`
- `deploy/ubuntu/it-asset-backend.service.example`
- `deploy/ubuntu/it-asset-frontend.service.example`
- `deploy/ubuntu/nginx.streamlit.example.conf`

常用流程：

```bash
sudo bash deploy/ubuntu/install_ubuntu.sh
sudo cp deploy/ubuntu/it-asset-backend.service.example /etc/systemd/system/it-asset-backend.service
sudo cp deploy/ubuntu/it-asset-frontend.service.example /etc/systemd/system/it-asset-frontend.service
sudo systemctl daemon-reload
sudo systemctl enable it-asset-backend it-asset-frontend
sudo systemctl start it-asset-backend it-asset-frontend
```

### 默认登录信息

如果直接使用代码内置默认配置（未提供 `system_config.json`）：

- 用户名：`admin`
- 密码：`admin`

如果按照上面的快速启动步骤复制了 `system_config.example.json`：

- 用户名：`admin`
- 密码：`admin`

建议仅在本地试用时保留默认值；正式使用前请修改管理员密码和 `auth.secret_key`。

首次启动后请立即：

- 修改管理员密码
- 修改 `auth.secret_key`
- 如有需要新增备用管理员账号

### GitHub 上传前说明

以下内容不会提交：

- `data/`
- `logs/`
- `system_config.json`
- Excel 原始数据文件
- `.venv/`
- Python 缓存文件

建议上传前检查：

```bash
git status --ignored
```

### 验证命令

```bash
python manage.py compile
python manage.py lint
python manage.py test
python manage.py check
```

### 常用命令

```bash
python manage.py install
python manage.py start
python manage.py status
python manage.py stop
python manage.py run-backend
python manage.py run-frontend
```

如果使用 `make`：

```bash
make install
make start
make status
make stop
make check
```

兼容脚本已移动到 `scripts/compat/`，默认不需要直接操作。

---

## English Guide

### Overview

AssetFlow Desk is an internal IT asset and inventory management system built with `FastAPI + SQLAlchemy + SQLite + Streamlit`.

It currently includes:

- Home dashboard with asset and stock summaries
- Purchase stock management with unreimbursed tracking
- Fixed asset management with extended fields and import/export
- Asset registry workflow for checkout, return, repair, scrap, and offboarding
- Admin and viewer roles with authentication and password change
- Ubuntu deployment preparation with shell scripts, `systemd`, and `nginx` examples

### Quick Start

```powershell
python manage.py install
Copy-Item system_config.example.json system_config.json
python manage.py start
```

```bash
python3 manage.py install
cp system_config.example.json system_config.json
python3 manage.py start
```

### Configuration

Python requirement: `3.10+` (validated on `3.10.4`).

Use local `system_config.json` to configure:

- backend host and port
- frontend host and port
- default admin username and password
- secret key
- database URL

If `system_config.json` does not exist, the project falls back to safe defaults.

### Ubuntu Deployment Files

- `deploy/ubuntu/install_ubuntu.sh`
- `deploy/ubuntu/it-asset-backend.service.example`
- `deploy/ubuntu/it-asset-frontend.service.example`
- `deploy/ubuntu/nginx.streamlit.example.conf`

### Security Notes

Do not upload:

- real database files
- local logs
- `system_config.json`
- real secret keys
- local session files
- raw Excel business data

### Verification

```bash
python manage.py compile
python manage.py lint
python manage.py test
python manage.py check
```
