import httpx
import asyncio
import json

async def test_cases():
    async with httpx.AsyncClient(timeout=30) as client:
        r = await client.get('http://localhost:8000/api/v1/cases?page_size=10')
        data = r.json()
        print('Total cases:', data['total'])
        for item in data['items']:
            print(f"--- Case: {item['case_id']} ---")
            print(f"  Name: {item['name']}")
            print(f"  Region: {item['region']}")
            print(f"  Age: {item['age']}, AgeGroup: {item['age_group']}")
            print(f"  Education: {item['education']}, Level: {item['education_level']}")
            print(f"  Position: {item.get('position')}")
            print(f"  FirstLabels: {item['first_labels']}")
            print(f"  SecondLabels: {item['second_labels']}")
            print(f"  AmountInvolved: {item['amount_involved']}")
            print(f"  Punishment: {item['punishment']}")
            print(f"  ViolationFactsSummary: {item['violation_facts_summary']}")
            print(f"  ProblemSummary: {item['problem_summary']}")
            print(f"  ParseStatus: {item['parse_status']}")
            print(f"  FirstLabelSource: {item['first_label_source']}")
            print()

asyncio.run(test_cases())
