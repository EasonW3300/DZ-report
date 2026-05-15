import httpx
import asyncio
import time

BASE = "http://localhost:8000/api/v1"

async def main():
    async with httpx.AsyncClient(timeout=60) as client:

        r = await client.get(f"{BASE}/cases?page_size=100")
        existing = r.json()["items"]
        for case in existing:
            r2 = await client.delete(f"{BASE}/cases/{case['case_id']}")
            print(f"Deleted {case['case_id']}: {r2.status_code}")

        print("\n--- Uploading Excel ---")
        with open("E:/claude_project/report_JW/test_data/test_cases.xlsx", "rb") as f:
            files = {"file": ("test_cases.xlsx", f, "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")}
            r = await client.post(f"{BASE}/import/upload?enable_llm=false", files=files)
            print(f"Upload: {r.status_code}")
            data = r.json()
            task_id = data["task_id"]
            print(f"Task ID: {task_id}")
            print(f"Total rows: {data['total_rows']}")
            print(f"Columns: {data['columns_found']}")

        print("\n--- Waiting for parsing ---")
        for i in range(10):
            await asyncio.sleep(2)
            r = await client.get(f"{BASE}/import/progress/{task_id}")
            prog = r.json()
            print(f"  Status: {prog['status']}, Parsed: {prog['parsed']}, Failed: {prog['failed']}, Skipped: {prog['skipped']}, Progress: {prog['progress_percent']}%")
            if prog["status"] == "completed":
                break

        print("\n--- Verifying Cases ---")
        r = await client.get(f"{BASE}/cases?page_size=10")
        data = r.json()
        print(f"Total cases in DB: {data['total']}")
        for item in data["items"]:
            print(f"\n=== {item['name']} ({item['case_id']}) ===")
            print(f"  Region: {item['region']}")
            print(f"  Age: {item['age']}, AgeGroup: {item['age_group']}")
            print(f"  Education: {item['education']}, Level: {item['education_level']}")
            print(f"  Position: {item.get('position')}")
            print(f"  Rank: {item.get('rank')}")
            print(f"  FirstLabels: {item['first_labels']}")
            print(f"  SecondLabels: {item['second_labels']}")
            print(f"  AmountInvolved: {item['amount_involved']}")
            print(f"  Punishment: {item['punishment']}")
            print(f"  ParseStatus: {item['parse_status']}")
            print(f"  FirstLabelSource: {item['first_label_source']}")

        print("\n--- Testing Duplicate Detection ---")
        with open("E:/claude_project/report_JW/test_data/test_cases.xlsx", "rb") as f:
            files = {"file": ("test_cases.xlsx", f, "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")}
            r = await client.post(f"{BASE}/import/upload?enable_llm=false", files=files)
            task_id2 = r.json()["task_id"]
            print(f"Second upload task: {task_id2}")

        await asyncio.sleep(5)
        r = await client.get(f"{BASE}/import/progress/{task_id2}")
        prog = r.json()
        print(f"Second upload: Parsed={prog['parsed']}, Skipped={prog['skipped']}, Failed={prog['failed']}")

        r = await client.get(f"{BASE}/cases?page_size=10")
        print(f"Total cases after second upload: {r.json()['total']} (should still be 3)")

asyncio.run(main())
