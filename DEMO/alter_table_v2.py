import pymysql

conn = pymysql.connect(
    host="192.168.230.127",
    port=3306,
    user="spring-bucket",
    password="spring-bucket",
    database="demo_v3"
)
cursor = conn.cursor()

alter_sqls = [
    "ALTER TABLE cases ADD COLUMN personnel_level VARCHAR(20) NULL",
    "ALTER TABLE cases ADD COLUMN position_category VARCHAR(30) NULL",
    "ALTER TABLE cases ADD COLUMN has_discipline_violation SMALLINT NOT NULL DEFAULT 0",
    "ALTER TABLE cases ADD COLUMN has_duty_crime SMALLINT NOT NULL DEFAULT 0",
    "ALTER TABLE cases ADD COLUMN has_other_crime SMALLINT NOT NULL DEFAULT 0",
    "ALTER TABLE cases ADD COLUMN violation_count_type VARCHAR(10) NULL",
    "ALTER TABLE cases ADD COLUMN discipline_violations_l1 TEXT NULL",
    "ALTER TABLE cases ADD COLUMN discipline_violations_l2 TEXT NULL",
    "ALTER TABLE cases ADD COLUMN duty_crimes_l1 TEXT NULL",
    "ALTER TABLE cases ADD COLUMN duty_crimes_l2 TEXT NULL",
    "ALTER TABLE cases ADD COLUMN other_crimes_l1 TEXT NULL",
    "ALTER TABLE cases ADD COLUMN other_crimes_l2 TEXT NULL",
    "ALTER TABLE cases ADD COLUMN eight_regulations_violated SMALLINT NOT NULL DEFAULT 0",
    "ALTER TABLE cases ADD COLUMN eight_regulations_subtype VARCHAR(50) NULL",
    "ALTER TABLE cases ADD COLUMN case_summary TEXT NULL",
    "ALTER TABLE cases ADD COLUMN incident_year VARCHAR(10) NULL",
    "ALTER TABLE cases ADD COLUMN incident_age INT NULL",
    "ALTER TABLE cases ADD COLUMN incident_age_group VARCHAR(20) NULL",
    "ALTER TABLE cases ADD COLUMN behavior_start_year INT NULL",
    "ALTER TABLE cases ADD COLUMN behavior_end_year INT NULL",
    "ALTER TABLE cases ADD COLUMN behavior_duration_years INT NULL",
    "ALTER TABLE cases ADD COLUMN violation_fields TEXT NULL",
    "ALTER TABLE cases ADD COLUMN amount_tier VARCHAR(30) NULL",
]

for sql in alter_sqls:
    try:
        cursor.execute(sql)
        print(f"OK: {sql}")
    except Exception as e:
        print(f"ERROR: {sql} -> {e}")

conn.commit()
cursor.close()
conn.close()
print("Done")
