import time
import uuid
from collections import defaultdict, deque

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware
from fastapi.middleware.cors import CORSMiddleware

EMAIL = "YOUR_EMAIL@example.com"      # <-- Replace with your logged-in email

ALLOWED_ORIGIN = "https://app-lt65zl.example.com"

RATE_LIMIT = 15
WINDOW = 10  # seconds

app = FastAPI()

# -------------------------
# CORS
# -------------------------

# IMPORTANT:
# Add BOTH your assigned origin and the exam page origin.
# Replace the second origin with the actual exam origin if different.
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        ALLOWED_ORIGIN,
        "https://exam.sanand.workers.dev",
    ],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

# -------------------------
# Rate Limiter
# -------------------------

buckets = defaultdict(deque)

# -------------------------
# Middleware
# -------------------------

class RequestMiddleware(BaseHTTPMiddleware):

    async def dispatch(self, request: Request, call_next):

        # -------- Request ID --------

        request_id = request.headers.get(
            "X-Request-ID",
            str(uuid.uuid4())
        )

        request.state.request_id = request_id

        # -------- Rate Limit --------

        client = request.headers.get(
            "X-Client-Id",
            "anonymous"
        )

        now = time.time()

        q = buckets[client]

        while q and now - q[0] > WINDOW:
            q.popleft()

        if len(q) >= RATE_LIMIT:
            return JSONResponse(
                status_code=429,
                content={"detail": "Rate limit exceeded"}
            )

        q.append(now)

        response = await call_next(request)

        response.headers["X-Request-ID"] = request_id

        return response


app.add_middleware(RequestMiddleware)

# -------------------------
# Endpoint
# -------------------------

@app.get("/ping")
async def ping(request: Request):

    return {
        "email": EMAIL,
        "request_id": request.state.request_id,
    }
