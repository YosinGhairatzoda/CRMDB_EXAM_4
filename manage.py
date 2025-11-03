from fastapi import FastAPI
import uvicorn
from app.views import api


app = FastAPI()

app.include_router(api, prefix="/api/v1")
if __name__ == "__main__":
    uvicorn.run("manage:app", host="127.0.0.1", port=8000, reload=True)
