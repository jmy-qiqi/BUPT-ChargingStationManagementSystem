from fastapi import FastAPI, Request
from app.routers import user, admin, system
from app.utils.my_time import virtual_time
from app.utils.boot import BOOT_ID
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI()
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["X-Server-Boot-Id"],
)


@app.middleware("http")
async def attach_boot_id(request: Request, call_next):
    response = await call_next(request)
    response.headers["X-Server-Boot-Id"] = BOOT_ID
    return response
virtual_time.start()
app.include_router(user.router)
app.include_router(admin.router)
app.include_router(system.router)


@app.get("/")
async def root():
    return {"message": "hello world"}


@app.post("/getTime")
async def get_time():
    return {'code': 1, 'message': '获取成功', 'data': {'time': virtual_time.get_current_datetime()}}
