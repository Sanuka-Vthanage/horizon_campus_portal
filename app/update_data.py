from dotenv import load_dotenv
load_dotenv()

from app.db import get_collection

new_rules = [
    {"_id": 17, "rule_id": "FEE-002", "category": "Fees", "title": "Repeat Examination Fee", "content": "The fee for sitting a repeat examination is LKR 5,000 per module. This fee must be paid before the repeat exam registration deadline. Payment can be made through the student portal or at the campus finance office. Late payment incurs an additional charge of LKR 1,000. Students with pending fee payments from previous repeat exams will not be allowed to register for new repeat examinations."},
    {"_id": 18, "rule_id": "FEE-003", "category": "Fees", "title": "Fee Payment Methods and Schedule", "content": "All fee payments can be made via bank transfer, online student portal, or in person at the campus finance office. Tuition fees are due at the start of each semester. Repeat exam fees, library fines, and other charges must be settled within 14 days of the invoice date. Receipts for all payments must be retained as proof. Students who lose their receipt may request a duplicate from the finance office for a fee of LKR 500."},
    {"_id": 19, "rule_id": "RPT-002", "category": "Repeat", "title": "Repeat Exam Registration Procedure", "content": "Students who fail a module must register for the repeat examination within 2 weeks of the results publication date. Registration is done through the student portal. The repeat exam fee of LKR 5,000 per module must be paid at the time of registration. Late registration is permitted up to 1 week after the deadline with an additional late fee of LKR 1,000. No registrations are accepted after the late registration period."}
]

new_chunks = [
    {"_id": 31, "source": "Academic Handbook - Fee Schedule", "text": "The following fees are applicable for the academic year: Tuition fee per semester LKR 150,000, Repeat Examination fee LKR 5,000 per module, Transcript fee LKR 2,000, Student ID Card Replacement LKR 1,500, Library Late Fine LKR 100 per day, Late Registration Penalty LKR 2,500, and Duplicate Receipt LKR 500. All fees are non-refundable unless specified otherwise in the fee refund policy. Fees are subject to annual revision by the university administration."},
    {"_id": 32, "source": "Academic Handbook - Repeat Examination Process", "text": "Students who fail a module with a grade below C are eligible to sit a repeat examination at the next available sitting. The repeat examination fee is LKR 5,000 per module. Students must register for the repeat exam through the student portal within 2 weeks of results publication. The higher of the original grade and the repeat grade is recorded on the transcript, but the repeat grade is capped at a maximum of C. Students may repeat a maximum of 2 modules per semester. If a student fails the same module twice, they must appear before the Academic Review Committee."}
]

rules_coll = get_collection("rules")
chunks_coll = get_collection("handbook_chunks")

for rule in new_rules:
    if not rules_coll.find_one({"_id": rule["_id"]}):
        rules_coll.insert_one(rule)
        print(f"Rule added: {rule['rule_id']}")
    else:
        print(f"Rule exists: {rule['rule_id']}")

for chunk in new_chunks:
    if not chunks_coll.find_one({"_id": chunk["_id"]}):
        chunks_coll.insert_one(chunk)
        print(f"Chunk added: {chunk['source']}")
    else:
        print(f"Chunk exists: {chunk['source']}")

print("\nYou also need to generate embeddings for the new entries.")
print("Run: python -m app.update_embeddings")
