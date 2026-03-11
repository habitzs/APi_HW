
import uvicorn
from app import app  # noqa: F401  re-exported for uvicorn string import

if __name__ == "__main__":
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
