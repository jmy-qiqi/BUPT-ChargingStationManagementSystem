# 智能充电桩调度计费系统

北邮软件工程课程作业 — 等候区/充电区调度、峰平谷计费、故障重调度、管理报表。

| 目录 | 说明 |
|------|------|
| `fastapi/` | 后端（FastAPI + SQLite） |
| `vue-client/` | 用户端（端口 5173） |
| `vue-admin/` | 管理端（端口 5174，密码 `123`） |
| `streamlit/` | 旧版前端（可选） |

---

## 环境要求

- Python ≥ 3.9
- Node.js ≥ 18

---

## 依赖安装

**后端（必装）：**

```bash
pip install -r requirements.txt
```

仅 3 个包：`fastapi`、`uvicorn`、`PyJWT`。数据库用 Python 自带 SQLite，无需额外安装。

**旧版 Streamlit 前端（可选）：**

```bash
pip install -r requirements-streamlit.txt
```

**Vue 前端：** 在各目录下执行 `npm install`（见下方启动步骤）。

---

## 数据库说明

| 问题 | 答案 |
|------|------|
| 库文件在哪？ | `fastapi/SoftwareEngineering.db` |
| Git 里有吗？ | **没有**（`.gitignore` 忽略 `*.db`） |
| 启动后端会自动建库吗？ | **会**，自动创建文件和空表 |
| 会自动有 V1–V12 账号吗？ | **不会**，需执行一次 `seed_users` |

**队友 / 首次 clone 后，按下面 3 步做即可：**

```bash
cd fastapi
pip install -r ../requirements.txt

python app/start.py          # ① 自动建库建表，看到「数据库打开成功」后 Ctrl+C
python -m app.seed_users       # ② 写入测试账号（密码均为 1234）
python app/start.py          # ③ 正式启动后端（端口 8002）
```

也可跳过 ②，在前端自行注册新用户。

**想清空重来：**

```bash
cd fastapi
rm -f SoftwareEngineering.db
python app/start.py && python -m app.seed_users
```

---

## 快速启动

开 **3 个终端**，先启后端。

```bash
# 终端 1 — 后端
cd fastapi && python app/start.py

# 终端 2 — 用户端
cd vue-client && npm install && npm run dev
# → http://localhost:5173

# 终端 3 — 管理端
cd vue-admin && npm install && npm run dev
# → http://localhost:5174  密码 123
```

验收测试可将管理端「系统管理」时间倍率调到 **100×**。

---

## 测试账号

执行 `seed_users` 后可用：

| 端 | 账号 | 密码 |
|----|------|------|
| 用户端 | V1–V12（登录页快速按钮） | `1234` |
| 用户端 | 例：手机号 `19801313505` / 车牌 `京NK0001` | `1234` |
| 管理端 | 仅密码 | `123` |

完整列表：`fastapi/app/seed_users.py`、`vue-client/src/config/testAccounts.js`。

多用户测试：多个浏览器标签页各登一个账号。后端重启后需重新登录。

---

## 系统参数

见 `fastapi/app/utils/config.py`：快充 2 桩、慢充 3 桩，N=6，M=2，快充 30 度/h，慢充 10 度/h。

---

## 接口文档

[EasyDoc 接口说明](https://easydoc.net/s/94446793/VxAIxOuY/bhyIvWOQ)

---

课程作业项目，仅供学习交流。
