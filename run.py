"""Launch UzhavanConnect FastAPI server."""
import os
import uvicorn

if __name__ == "__main__":
    is_prod = os.getenv("UZHAVAN_ENV", "development").strip().lower() == "production"
    host = os.getenv("HOST", "0.0.0.0" if is_prod else "127.0.0.1") or ("0.0.0.0" if is_prod else "127.0.0.1")
    port = int(os.getenv("PORT") or ("8080" if is_prod else "8000"))
    uvicorn.run(
        "backend.main:app",
        host=host,
        port=port,
        reload=False,
        proxy_headers=True,
        forwarded_allow_ips="*",
    )
