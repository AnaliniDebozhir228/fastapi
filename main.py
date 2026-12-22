from typing import Annotated

import redis
from fastapi import FastAPI, File, Request, UploadFile
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel

app = FastAPI()

class Item(BaseModel):
    name: str
    price: float

class User(BaseModel):
    name: str
    items: dict[int, Item]

items: dict[int, Item] = {}
user = User(name="Base", items=items)

app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")

redis_client = redis.Redis(
    host="localhost",
    port=6379,
    db=0,
    decode_responses=True,
    socket_timeout=5,
)

@app.get("/", response_class=HTMLResponse)
async def home_page(request: Request):
    if redis_client.ping():
        print("Connected")
    else:
        print("Disconnected")

    return templates.TemplateResponse(
        request,
        "index.html",
        {"message": user.items},
    )

@app.post("/uploads/")
async def save_uploads(
    files: Annotated[
        list[UploadFile],
        File(description="Upload multiple files"),
    ],
):
    uploaded_files = []

    for uploaded_file in files:
        file_data = await uploaded_file.read()

        with open(uploaded_file.filename, "wb") as saved_file:
            saved_file.write(file_data)

        uploaded_files.append(
            {
                "filename": uploaded_file.filename,
                "size": len(file_data),
            }
        )

    return {
        "message": "Files uploaded successfully",
        "files": uploaded_files,
    }

@app.post("/items/")
async def add_item(item: Item):
    new_id = len(items) + 1
    items[new_id] = item
    user.items[new_id] = item

    return {"id": new_id, "item": item}

@app.get("/items/{item_id}")
async def get_item(item_id: int):
    return items.get(item_id, {"error": "Item not found"})

@app.put("/items/{item_id}")
async def change_item(item_id: int, item: Item):
    if item_id not in items:
        return {"error": "Item not found"}

    items[item_id] = item
    return {"message": "Item updated", "item": item}

@app.delete("/items/{item_id}")
async def remove_item(item_id: int):
    if item_id not in items:
        return {"error": "Item not found"}

    removed_item = items.pop(item_id)
    return {"message": "Item deleted", "item": removed_item}
