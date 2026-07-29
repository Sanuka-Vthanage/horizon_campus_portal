from pymongo import MongoClient, errors
from .config import MONGODB_ATLAS_URI, MONGODB_DB_NAME

_client = None
_db = None


def get_client():
    global _client
    if _client is None:
        _client = MongoClient(
            MONGODB_ATLAS_URI,
            serverSelectionTimeoutMS=5000,
            connectTimeoutMS=5000,
        )
    return _client


def ping():
    try:
        get_client().admin.command("ping")
        return True, None
    except errors.ServerSelectionTimeoutError as e:
        return False, "MongoDB Atlas connection timeout. Check IP whitelist in Atlas → Network Access → add 0.0.0.0/0"
    except errors.OperationFailure as e:
        return False, f"MongoDB authentication failed: check your connection string"
    except Exception as e:
        return False, f"MongoDB connection error: {e}"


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
