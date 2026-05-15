import httpx
import asyncio
import json
import sys

BASE = "http://localhost:8000/api/v1"

async def main():
    async with httpx.AsyncClient(timeout=120) as client:

        print("=" * 60)
        print("Step 1: 清除旧数据")
        print("=" * 60)
        r = await client.get(f"{BASE}/cases?page_size=100")
        existing = r.json()["items"]
        for case in existing:
            r2 = await client.delete(f"{BASE}/cases/{case['case_id']}")
            print(f"  Deleted {case['case_id']}: {r2.status_code}")
        print(f"  清除 {len(existing)} 条旧数据\n")

        print("=" * 60)
        print("Step 2: 上传Excel (enable_llm=true)")
        print("=" * 60)
        with open("E:/claude_project/report_JW/test_data/test_cases.xlsx", "rb") as f:
            files = {"file": ("test_cases.xlsx", f, "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")}
            r = await client.post(f"{BASE}/import/upload?enable_llm=true", files=files)
            print(f"  Upload: {r.status_code}")
            data = r.json()
            task_id = data["task_id"]
            print(f"  Task ID: {task_id}")
            print(f"  Total rows: {data['total_rows']}\n")

        print("=" * 60)
        print("Step 3: 等待LLM增强解析完成")
        print("=" * 60)
        for i in range(60):
            await asyncio.sleep(3)
            r = await client.get(f"{BASE}/import/progress/{task_id}")
            prog = r.json()
            status = prog['status']
            parsed = prog['parsed']
            failed = prog['failed']
            skipped = prog['skipped']
            pct = prog['progress_percent']
            print(f"  [{i*3}s] Status: {status}, Parsed: {parsed}, Failed: {failed}, Skipped: {skipped}, Progress: {pct}%")
            if prog.get('errors'):
                for err in prog['errors'][:3]:
                    print(f"    Error: {err}")
            if status == "completed":
                break

        print("\n" + "=" * 60)
        print("Step 4: 验证LLM增强提取结果")
        print("=" * 60)
        r = await client.get(f"{BASE}/cases?page_size=10")
        data = r.json()
        print(f"  Total cases in DB: {data['total']}\n")

        for item in data["items"]:
            print(f"{'='*50}")
            print(f"  姓名: {item['name']} (case_id: {item['case_id']})")
            print(f"  区域: {item['region']}")
            print(f"  年龄: {item['age']}, 年龄段: {item['age_group']}")
            print(f"  学历: {item['education']}, 等级: {item['education_level']}")
            print(f"  职务: {item.get('position')}")
            print(f"  职级: {item.get('rank')}")
            print(f"  一级标签: {item['first_labels']}")
            print(f"  标签来源: {item['first_label_source']}")
            print(f"  二级标签: {item['second_labels']}")
            print(f"  涉案金额: {item['amount_involved']}")
            print(f"  处分结果: {item['punishment']}")
            print(f"  解析状态: {item['parse_status']}")

            if item.get('violation_facts_summary'):
                print(f"  违纪事实摘要(LLM): {item['violation_facts_summary'][:200]}...")
            else:
                print(f"  违纪事实摘要(LLM): None")

            if item.get('problem_summary'):
                print(f"  问题归纳(LLM): {item['problem_summary']}")
            else:
                print(f"  问题归纳(LLM): None")

            print()

        print("=" * 60)
        print("Step 5: LLM增强效果对比总结")
        print("=" * 60)
        for item in data["items"]:
            has_llm_labels = any(v == "llm" for v in (item.get('first_label_source') or {}).values())
            has_summary = item.get('violation_facts_summary') is not None
            has_problems = item.get('problem_summary') is not None and len(item.get('problem_summary', [])) > 0
            print(f"  {item['name']}:")
            print(f"    LLM标签增强: {'✅' if has_llm_labels else '❌ (仅规则匹配)'}")
            print(f"    违纪事实摘要: {'✅' if has_summary else '❌'}")
            print(f"    问题归纳: {'✅' if has_problems else '❌'}")
            print()

asyncio.run(main())
