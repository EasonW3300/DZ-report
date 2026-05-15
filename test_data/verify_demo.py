import httpx
import asyncio

async def main():
    async with httpx.AsyncClient(timeout=300) as client:

        print("=" * 60)
        print("Test 1: 健康检查")
        print("=" * 60)
        r = await client.get("http://localhost:8001/api/demo/health")
        print(f"  Status: {r.status_code}, Body: {r.text}\n")

        print("=" * 60)
        print("Test 2: 镇名识别失败场景")
        print("=" * 60)
        r = await client.post("http://localhost:8001/api/demo/summary", json={
            "excel_url": "http://localhost:8888/test_cases.xlsx",
            "user_query": "帮我分析一下整体情况"
        })
        data = r.json()
        print(f"  success: {data.get('success')}")
        print(f"  error: {data.get('error')}\n")

        print("=" * 60)
        print("Test 3: 成功生成那大镇总结报告")
        print("=" * 60)
        r = await client.post("http://localhost:8001/api/demo/summary", json={
            "excel_url": "http://localhost:8888/test_cases.xlsx",
            "user_query": "帮我对那大镇进行总结案例的输出"
        })
        data = r.json()
        print(f"  success: {data.get('success')}")
        print(f"  region: {data.get('region')}")
        print(f"  total_cases: {data.get('total_cases')}")
        if data.get('report'):
            print(f"\n  --- 报告内容 ---")
            print(data['report'])
        else:
            print(f"  error: {data.get('error')}")
        print()

        print("=" * 60)
        print("Test 4: 成功生成白马井镇总结报告")
        print("=" * 60)
        r = await client.post("http://localhost:8001/api/demo/summary", json={
            "excel_url": "http://localhost:8888/test_cases.xlsx",
            "user_query": "白马井镇的案件总结"
        })
        data = r.json()
        print(f"  success: {data.get('success')}")
        print(f"  region: {data.get('region')}")
        print(f"  total_cases: {data.get('total_cases')}")
        if data.get('report'):
            print(f"\n  --- 报告内容 ---")
            print(data['report'])
        else:
            print(f"  error: {data.get('error')}")
        print()

        print("=" * 60)
        print("Test 5: 无案件数据的镇")
        print("=" * 60)
        r = await client.post("http://localhost:8001/api/demo/summary", json={
            "excel_url": "http://localhost:8888/test_cases.xlsx",
            "user_query": "帮我对雅星镇进行总结案例的输出"
        })
        data = r.json()
        print(f"  success: {data.get('success')}")
        print(f"  region: {data.get('region')}")
        print(f"  total_cases: {data.get('total_cases')}")
        if data.get('report'):
            print(f"  report: {data['report'][:200]}")
        print()

asyncio.run(main())
