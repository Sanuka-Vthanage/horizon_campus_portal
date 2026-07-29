import socket
import time
from urllib.parse import urlparse
from pymongo import MongoClient, errors
from .config import (
    MONGODB_ATLAS_URI, MONGODB_DB_NAME,
    GROQ_API_KEY, OPENROUTER_API_KEY
)

_client = None
_db = None


def get_client():
    global _client
    if _client is None:
        _client = MongoClient(
            MONGODB_ATLAS_URI,
            serverSelectionTimeoutMS=15000,
            connectTimeoutMS=15000,
            retryWrites=True,
        )
    return _client


def ping():
    try:
        get_client().admin.command("ping")
        return True, None
    except errors.ServerSelectionTimeoutError:
        return False, "MongoDB Atlas connection timeout. Check IP whitelist in Atlas → Network Access → add 0.0.0.0/0"
    except errors.OperationFailure:
        return False, "MongoDB authentication failed: check your connection string"
    except Exception as e:
        return False, f"MongoDB connection error: {e}"


def test_connection():
    results = []

    pass_uri = MONGODB_ATLAS_URI
    if not pass_uri:
        results.append({"label": "MONGODB_ATLAS_URI", "status": "error", "detail": "Not set in env or Streamlit secrets"})
        return results
    masked = pass_uri[:25] + "..." + pass_uri[-10:] if len(pass_uri) > 40 else "set"
    results.append({"label": "MONGODB_ATLAS_URI", "status": "ok", "detail": masked})

    results.append({"label": "MONGODB_DB_NAME", "status": "ok", "detail": MONGODB_DB_NAME})

    if GROQ_API_KEY:
        masked_g = GROQ_API_KEY[:8] + "..." + GROQ_API_KEY[-4:]
        results.append({"label": "GROQ_API_KEY", "status": "ok", "detail": masked_g})
    else:
        results.append({"label": "GROQ_API_KEY", "status": "error", "detail": "Not set"})

    if OPENROUTER_API_KEY:
        masked_o = OPENROUTER_API_KEY[:10] + "..." + OPENROUTER_API_KEY[-4:]
        results.append({"label": "OPENROUTER_API_KEY", "status": "ok", "detail": masked_o})
    else:
        results.append({"label": "OPENROUTER_API_KEY", "status": "error", "detail": "Not set"})

    try:
        parsed = urlparse(pass_uri.replace("mongodb+srv://", "mongodb://"))
        host = parsed.hostname
        if host:
            addr = socket.getaddrinfo(host, parsed.port or 27017)
            results.append({"label": f"DNS ({host})", "status": "ok", "detail": f"Resolved to {addr[0][4][0]}"})
    except Exception as e:
        results.append({"label": "DNS resolution", "status": "error", "detail": str(e)})
        return results

    ok, err = ping()
    if ok:
        results.append({"label": "MongoDB ping", "status": "ok", "detail": "Connected successfully"})
    else:
        results.append({"label": "MongoDB ping", "status": "error", "detail": err})

    return results


def quick_api_check():
    results = []
    from .config import get_fast_groq_llm, get_openrouter_llm

    if GROQ_API_KEY and GROQ_API_KEY != "gsk_...":
        try:
            llm = get_fast_groq_llm()
            resp = llm.invoke("Say OK")
            if resp and "OK" in resp.content:
                results.append({"label": "Groq API", "status": "ok", "detail": "Key works"})
            else:
                results.append({"label": "Groq API", "status": "error", "detail": "Unexpected response"})
        except Exception as e:
            results.append({"label": "Groq API", "status": "error", "detail": str(e)[:80]})
    else:
        results.append({"label": "Groq API", "status": "error", "detail": "Key not set or placeholder"})

    if OPENROUTER_API_KEY and OPENROUTER_API_KEY != "sk-or-...":
        try:
            llm = get_openrouter_llm()
            resp = llm.invoke("Say OK")
            if resp and "OK" in resp.content:
                results.append({"label": "OpenRouter API", "status": "ok", "detail": "Key works"})
            else:
                results.append({"label": "OpenRouter API", "status": "error", "detail": "Unexpected response"})
        except Exception as e:
            results.append({"label": "OpenRouter API", "status": "error", "detail": str(e)[:80]})
    else:
        results.append({"label": "OpenRouter API", "status": "error", "detail": "Key not set or placeholder"})

    return results


def get_db():
    global _db
    if _db is None:
        ok, err = ping()
        if not ok:
            raise ConnectionError(err)
        _db = get_client()[MONGODB_DB_NAME]
    return _db


def get_collection(name):
    return get_db()[name]


def get_faculties():
    return list(get_collection("faculties").find({}))


def get_programs():
    return list(get_collection("programs").find({}))


def get_courses(filter_query=None):
    if filter_query:
        return list(get_collection("courses").find(filter_query))
    return list(get_collection("courses").find({}))


def get_students(filter_query=None):
    if filter_query:
        return list(get_collection("students").find(filter_query))
    return list(get_collection("students").find({}))


def get_student_by_reg_no(reg_no):
    return get_collection("students").find_one({"reg_no": reg_no})


def get_student_by_name(name):
    return get_collection("students").find_one(
        {"name": {"$regex": name, "$options": "i"}}
    )


def get_attendance(student_id=None):
    query = {}
    if student_id:
        query["student_id"] = student_id
    return list(get_collection("attendance").find(query))


def get_fees(student_id=None):
    query = {}
    if student_id:
        query["student_id"] = student_id
    return list(get_collection("fees").find(query))


def get_societies():
    return list(get_collection("societies").find({}))


def get_student_societies(student_id):
    societies = get_collection("societies").find(
        {"members.student_id": student_id}
    )
    return list(societies)


def get_disciplinary_records(student_id=None):
    query = {}
    if student_id:
        query["student_id"] = student_id
    return list(get_collection("disciplinary_records").find(query))


def get_rules(category=None):
    query = {}
    if category:
        query["category"] = category
    return list(get_collection("rules").find(query))
