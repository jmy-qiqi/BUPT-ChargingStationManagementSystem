# 智能充电桩调度计费系统

北京邮电大学软件工程课程作业 — 充电桩等候区/充电区调度、峰平谷计费、故障重调度与管理报表。

---

## 项目结构

| 目录 | 说明 | 技术栈 |
|------|------|--------|
| `fastapi/` | **后端**（调度、计费、数据库） | FastAPI + SQLite |
| `vue-client/` | **用户端**（充电服务、详单、车辆信息） | Vue 3 + Element Plus |
| `vue-admin/` | **管理端**（总览、桩管理、报表） | Vue 3 + Element Plus |
| `streamlit/`、`streamlit_admin/` | 旧版前端（可选，已被 Vue 替代） | Streamlit |

**推荐验收/演示使用：`fastapi` + `vue-client` + `vue-admin` 三端。**

---

## 为什么仓库里不上传本地数据库？

本仓库 `.gitignore` 已忽略 `*.db`（含 `fastapi/SoftwareEngineering.db`），**不会把开发者本机的数据库文件提交到 GitHub**。原因如下：

1. **数据库是运行产生的数据，不是源代码**  
   表结构由后端启动时自动创建；账单、排队、报表记录会随测试不断变化，不适合用 Git 版本管理。

2. **避免多人协作冲突**  
   SQLite 为二进制文件，合并困难；每人应使用自己的本地库。

3. **减少隐私与作业风险**  
   库中可能有手机号、车牌、充电记录等；公开仓库不宜附带真实运行数据。

4. **克隆后应能独立跑通**  
   正确流程是：clone → 安装依赖 → 启动后端（自动建库）→ 初始化测试用户 → 开始测试。

### 克隆后如何得到可用数据库？

**方式一（推荐）：自动建库 + 种子用户**

```bash
cd fastapi

# 1. 首次启动后端会自动在 fastapi/ 下创建 SoftwareEngineering.db 及空表
python app/start.py
# Ctrl+C 停止后执行：

# 2. 写入验收用测试账号（V1–V12 等，默认密码 1234）
python -m app.seed_users
```

**方式二：从零删除后重建**

```bash
cd fastapi
rm -f SoftwareEngineering.db      # 删除旧库（可选）
python app/start.py               # 重新建表
# 另开终端：
python -m app.seed_users
```

**方式三：需要与作者完全一致的测试数据时**

不要依赖 Git 传库。可单独打包 `SoftwareEngineering.db` 通过网盘/邮件交给老师，**不要**提交到公开仓库。

> 说明：未执行 `seed_users` 时，`user` 表可能为空，需在前端自行注册，或使用登录页「快速登录」前确认库里已有对应账号。

---

## 环境要求

- **Python** ≥ 3.9（建议 3.10+）
- **Node.js** ≥ 18（用于 Vue 前端）
- **npm** 或 **pnpm**

---

## 快速启动（Vue 三端）

需打开 **3 个终端**，且**先启后端**。

### 1. 后端（端口 8002）

```bash
cd fastapi
pip install -r ../requirements.txt
python app/start.py
```

或：

```bash
cd fastapi
uvicorn app.main:app --host 0.0.0.0 --port 8002
```

数据库文件路径：`fastapi/SoftwareEngineering.db`（首次运行自动创建）。

### 2. 用户端（端口 5173）

```bash
cd vue-client
npm install
npm run dev
```

浏览器访问：<http://localhost:5173>

### 3. 管理端（端口 5174）

```bash
cd vue-admin
npm install
npm run dev
```

浏览器访问：<http://localhost:5174>  
管理员密码：**`123`**

### 4. 初始化测试账号（首次 clone 后执行一次）

```bash
cd fastapi
python -m app.seed_users
```

---

## 测试账号

| 用途 | 账号示例 | 密码 |
|------|----------|------|
| 用户端快速登录 | V1–V12（见登录页按钮） | `1234` |
| 用户端 | 手机号 `19801313505`，车牌 `京NK0001`（V1） | `1234` |
| 管理端 | 无需用户名，仅密码 | `123` |

完整列表见 `vue-client/src/config/testAccounts.js` 与 `fastapi/app/seed_users.py`。

**多用户同时测试**：每个浏览器标签页登录一个账号（`sessionStorage` 隔离）；管理端单独打开即可。

**后端重启后**：用户端需重新登录（JWT 与进程 `boot_id` 绑定）；总电量/剩余电量从数据库恢复，**内存中的排队/充电进度会清空**。

---

## 系统参数（可在管理端「系统管理」查看）

当前默认配置见 `fastapi/app/utils/config.py`：

| 参数 | 默认值 |
|------|--------|
| 快充桩数量 | 2（A、B） |
| 慢充桩数量 | 3（C、D、E） |
| 等候区容量 N | 6 |
| 每桩队列长度 M | 2 |
| 快充功率 | 30 度/小时 |
| 慢充功率 | 10 度/小时 |
| 故障调度模式 | `priority`（可选 `time_order`） |

管理端可将虚拟时间倍率调至 **50×～100×**，便于缩短充电等待。

---

## 上传到 GitHub

```bash
cd /path/to/本仓库根目录
git init
git add .
git commit -m "Initial commit"
git branch -M main
git remote add origin https://github.com/你的用户名/仓库名.git
git push -u origin main
```

`node_modules/`、`*.db`、`__pycache__/` 等已由 `.gitignore` 排除，无需手动删除。

---

## 旧版 Streamlit 前端（可选）

```bash
# 用户端
cd streamlit && streamlit run 用户充电.py

# 管理端
cd streamlit_admin && streamlit run 登录和退出.py
```

需先启动 `fastapi` 后端。

---

## 接口文档

[EasyDoc 接口说明](https://easydoc.net/s/94446793/VxAIxOuY/bhyIvWOQ)

---

## 许可证与说明

课程作业项目，仅供学习与交流使用。
