import time
import uuid
from collections import defaultdict, deque

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware

EMAIL = "23f2004770@ds.study.iitm.ac.in"

ALLOWED_ORIGIN = "https://app-lt65zl.example.com"

# Replace this with the ACTUAL origin of the exam page
EXAM_ORIGIN = "https://YOUR_EXAM_ORIGIN"

RATE_LIMIT = 15
WINDOW = 10

app = FastAPI()

# -----------------------------
# CORS
# -----------------------------
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        ALLOWED_ORIGIN,
        EXAM_ORIGIN,
    ],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

# -----------------------------
# Rate limit storage
# -----------------------------
buckets = defaultdict(deque)


class Middleware(BaseHTTPMiddleware):

    async def dispatch(self, request: Request, call_next):

        # ---------------------
        # Request Context
        # ---------------------

        request_id = request.headers.get(
            "X-Request-ID",
            str(uuid.uuid4())
        )

        request.state.request_id = request_id

        # ---------------------
        # Rate Limiting
        # ---------------------

        client = request.headers.get(
            "X-Client-Id",
            "anonymous"
        )

        now = time.time()

        q = buckets[client]

        while q and now - q[0] > WINDOW:
            q.popleft()

        if len(q) >= RATE_LIMIT:

            retry = max(
                1,
                int(WINDOW - (now - q[0]))
            )

            return JSONResponse(
                status_code=429,
                headers={
                    "Retry-After": str(retry)
                },
                content={
                    "detail": "Rate limit exceeded"
                }
            )

        q.append(now)

        response = await call_next(request)

        response.headers["X-Request-ID"] = request_id

        return response


app.add_middleware(Middleware)


@app.get("/")
def home():
    return {
        "status": "running"
    }


@app.get("/ping")
async def ping(request: Request):

    return {
        "email": EMAIL,
        "request_id": request.state.request_id,
    }
