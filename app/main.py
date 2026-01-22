from fastapi import FastAPI
from pydantic import BaseModel
from app.database import get_connection
from app.llm import extract_contact
from app.schemas import ParseResponse

app = FastAPI()

class ParseRequest(BaseModel):
    text: str
    llm: str

@app.get("/health")
def health():
    try:
        conn = get_connection()
        conn.close()
        return {"status": "ok", "database": "connected"}
    except:
        return {"status": "error", "database": "disconnected"}

@app.post("/parse", response_model=ParseResponse)
def parse(req: ParseRequest):
    data = extract_contact(req.text, req.llm)

    name = data.get("name")
    email = data.get("email")
    phone = data.get("phone")

    found = False
    company = None

    if name:
        conn = get_connection()
        cur = conn.cursor()
        # Match schema in data/init.sql
        parts = name.split(" ", 1)
        first_name = parts[0]
        last_name = parts[1] if len(parts) > 1 else ""

        cur.execute(
            """
            SELECT co.name
            FROM contacts c
            JOIN companies co ON c.company_id = co.company_id
            WHERE c.first_name = %s AND c.last_name = %s
            """,
            (first_name, last_name),
        )
        row = cur.fetchone()
        conn.close()

        if row:
            found = True
            company = row[0]

    return {
        "name": name,
        "email": email,
        "phone": phone,
        "found_in_database": found,
        "company": company,
    }
