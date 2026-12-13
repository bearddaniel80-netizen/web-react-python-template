import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, File, Form, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from middleware.forward_fastapi import forward_fastapi
from utils.fastapi_client import MAX_UPLOAD_SIZE, close_client, upload_to_fastapi

logger = logging.getLogger("uvicorn.error")


@asynccontextmanager
async def lifespan(app: FastAPI):
    yield
    await close_client()


app = FastAPI(title="myapp-bff", version="1.0.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# ==================================================
# Dynamic Routes
#
# Path parameters are read from the request, e.g.:
# app.add_api_route(
#     "/api/data/{item_id}",
#     forward_fastapi(lambda req: f"/api/data/{req.path_params['item_id']}"),
#     methods=["GET"],
# )
# ==================================================

# ==================================================
# Static Routes
# ==================================================
app.add_api_route("/api/data", forward_fastapi("/api/data"), methods=["GET"])


@app.post("/api/uploads")
async def uploads(
    file: UploadFile | None = File(None),
    description: str | None = Form(None),
):
    try:
        if file is None:
            return JSONResponse({"error": "No file uploaded"}, status_code=400)

        if file.size > MAX_UPLOAD_SIZE:
            return JSONResponse({"error": "File too large"}, status_code=413)

        fields = {} if description is None else {"description": description}

        result = await upload_to_fastapi("/api/uploads", file, fields)

        return JSONResponse(result.data, status_code=result.status)

    except Exception:
        logger.exception("Upload failed")
        return JSONResponse({"error": "Upload failed"}, status_code=500)
