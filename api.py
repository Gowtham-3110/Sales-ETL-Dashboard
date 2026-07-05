import os
import io
import pandas as pd
import pdfplumber

from dotenv import load_dotenv
from fastapi import FastAPI, UploadFile, File, Request
from fastapi.responses import RedirectResponse, JSONResponse
from authlib.integrations.starlette_client import OAuth
from starlette.middleware.sessions import SessionMiddleware
from sqlalchemy import create_engine

# ----------------------------
# Load Environment Variables
# ----------------------------
load_dotenv()

# ----------------------------
# Environment Variables
# ----------------------------
DATABASE_URL = os.getenv("DATABASE_URL")
GOOGLE_CLIENT_ID = os.getenv("GOOGLE_CLIENT_ID")
GOOGLE_CLIENT_SECRET = os.getenv("GOOGLE_CLIENT_SECRET")
SESSION_SECRET = os.getenv("SESSION_SECRET", "secret123")

# ----------------------------
# Validate Environment Variables
# ----------------------------
if not DATABASE_URL:
    raise ValueError("DATABASE_URL is missing. Check your .env file.")

if not GOOGLE_CLIENT_ID:
    raise ValueError("GOOGLE_CLIENT_ID is missing. Check your .env file.")

if not GOOGLE_CLIENT_SECRET:
    raise ValueError("GOOGLE_CLIENT_SECRET is missing. Check your .env file.")

# ----------------------------
# FastAPI App
# ----------------------------
app = FastAPI(title="Sales ETL API")

# ----------------------------
# Session Middleware
# ----------------------------
app.add_middleware(
    SessionMiddleware,
    secret_key=SESSION_SECRET
)

# ----------------------------
# Database
# ----------------------------
engine = create_engine(DATABASE_URL)

# ----------------------------
# Google OAuth
# ----------------------------
oauth = OAuth()

oauth.register(
    name="google",
    client_id=GOOGLE_CLIENT_ID,
    client_secret=GOOGLE_CLIENT_SECRET,
    server_metadata_url="https://accounts.google.com/.well-known/openid-configuration",
    client_kwargs={
        "scope": "openid email profile"
    },
)

# ----------------------------
# Home
# ----------------------------
@app.get("/")
def home():
    return {
        "message": "FastAPI Server Running Successfully"
    }

# ----------------------------
# Google Login
# ----------------------------
@app.get("/login")
async def login(request: Request):
    redirect_uri = request.url_for("auth")
    return await oauth.google.authorize_redirect(
        request,
        redirect_uri
    )

# ----------------------------
# Google Callback
# ----------------------------
@app.get("/auth")
async def auth(request: Request):

    token = await oauth.google.authorize_access_token(request)

    user = token.get("userinfo")

    if not user:
        return JSONResponse(
            {"error": "Unable to fetch user information"},
            status_code=400
        )

    email = user.get("email")

    return RedirectResponse(
        url=f"http://localhost:8501/?user={email}"
    )

# ----------------------------
# Upload & Process File
# ----------------------------
@app.post("/process-file/")
async def process_file(file: UploadFile = File(...)):

    try:

        contents = await file.read()

        if file.filename.lower().endswith(".csv"):

            df = pd.read_csv(io.BytesIO(contents))

        elif file.filename.lower().endswith(".xlsx"):

            df = pd.read_excel(io.BytesIO(contents))

        elif file.filename.lower().endswith(".pdf"):

            rows = []

            with pdfplumber.open(io.BytesIO(contents)) as pdf:

                for page in pdf.pages:

                    text = page.extract_text()

                    if text:

                        for line in text.split("\n"):
                            rows.append(line.split())

            df = pd.DataFrame(rows)

        else:

            return JSONResponse(
                {"error": "Unsupported File"},
                status_code=400
            )

        # ----------------------------
        # Data Cleaning
        # ----------------------------
        df.drop_duplicates(inplace=True)
        df.dropna(inplace=True)

        if "sales" in df.columns:

            df["sales"] = pd.to_numeric(
                df["sales"],
                errors="coerce"
            )

            df = df[df["sales"] > 0]

        if "price" in df.columns:

            df["price"] = pd.to_numeric(
                df["price"],
                errors="coerce"
            )

            df = df[df["price"] > 0]

        df.dropna(inplace=True)

        if df.empty:

            return JSONResponse(
                {"error": "No valid data after cleaning"},
                status_code=400
            )

        # ----------------------------
        # Save Database
        # ----------------------------
        df.to_sql(
            "sales_data",
            engine,
            if_exists="replace",
            index=False
        )

        return {
            "message": "File processed successfully",
            "rows": len(df),
            "data": df.to_dict(orient="records")
        }

    except Exception as e:

        return JSONResponse(
            {"error": str(e)},
            status_code=500
        )

# ----------------------------
# Get Database Data
# ----------------------------
@app.get("/get-data/")
def get_data():

    try:

        df = pd.read_sql(
            "SELECT * FROM sales_data",
            engine
        )

        return df.to_dict(
            orient="records"
        )

    except Exception as e:

        return JSONResponse(
            {"error": str(e)},
            status_code=500
        )