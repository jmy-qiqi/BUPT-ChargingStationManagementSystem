import uuid

# 每次后端进程启动时生成，用于前端检测服务重启
BOOT_ID = str(uuid.uuid4())
