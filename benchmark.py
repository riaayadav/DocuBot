"""Synthetic regression cases. Each row defines question, expected substring and PDF page."""
import json
import statistics
import time
import pymupdf
from rag import Library, extract, UNKNOWN

CASES = [
    ("How many vacation days are provided?", "24", 1),
    ("What is the equipment allowance?", "$750", 2),
    ("When are team meetings held?", "Tuesdays", 3),
    ("How long is parental leave?", "16 weeks", 1),
    ("How many volunteer days?", "two", 1),
    ("When is the benefits deadline?", "May 10", 1),
    ("What is the travel budget?", "$900", 2),
    ("What is the meal limit?", "$45", 2),
    ("When are receipts due?", "Friday", 2),
    ("What are core hours?", "10 to 3", 3),
    ("Where is the planning retreat?", "Berlin", 3),
    ("When is the product demo?", "Thursday", 3),
    ("Who handles payroll?", "Mira", 4),
    ("Who manages onboarding?", "Kai", 4),
    ("Where is the help desk?", "Room 12", 4),
    ("Where is the main office?", "Oslo", 5),
    ("How many bicycle racks?", "eight", 5),
    ("What is the cafeteria schedule?", "noon", 5),
    ("Who owns the design review?", "Ada", 6),
    ("What is the release date?", "June 8", 6),
]

FACTS = [
    "Employees are provided 24 vacation days. Parental leave is 16 weeks long. We offer two volunteer days. The benefits deadline is May 10.",
    "The equipment allowance is $750. The travel budget is $900. The meal limit is $45. Receipts are due Friday.",
    "Team meetings are held on Tuesdays. Core hours are 10 to 3. The planning retreat is in Berlin. The product demo is Thursday.",
    "Mira handles payroll. Kai manages onboarding. The help desk is in Room 12.",
    "The main office is in Oslo. There are eight bicycle racks. The cafeteria schedule starts at noon.",
    "Ada owns the design review. The release date is June 8.",
]


def sample(long=False):
    with pymupdf.open() as doc:
        for i, fact in enumerate(FACTS, 1):
            page = doc.new_page()
            page.insert_text((40, 55), f"Team guide / {i}", fontsize=20)
            filler = " ".join(f"Record {i}-{j} is archived." for j in range(120)) if long else ""
            assert page.insert_textbox((40, 90, 550, 820), filler+" "+fact, fontsize=9) >= 0
        return doc.tobytes()


def evaluate(size, pages):
    lib = Library(pages, size)
    hits = correct = faithful = 0
    times = []
    for q, expected, page in CASES:
        start = time.perf_counter()
        result = lib.answer(q)
        times.append((time.perf_counter()-start)*1000)
        hits += any(h["page"] == page and expected in h["text"] for h in result["chunks"])
        correct += expected in result["answer"]
        faithful += any(result["answer"] in result["chunks"][n-1]["text"] for n in result["citations"])
    return dict(size=size, hit_at_4=hits/len(CASES), expected_answer=correct/len(CASES),
                supported_extracts=faithful/len(CASES), mean_ms=round(statistics.mean(times), 3),
                estimated_usd=0)


if __name__ == "__main__":
    pages = extract("guide.pdf", sample(True))
    rows = [evaluate(size, pages) for size in (300, 500, 800)]
    best = max(rows, key=lambda x: (x["hit_at_4"], x["expected_answer"], -x["size"]))
    print(json.dumps(dict(results=rows, recommended=best["size"]), indent=2))

