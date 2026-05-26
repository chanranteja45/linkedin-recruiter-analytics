import pandas as pd
from sqlalchemy import create_engine, text

# ── 1. LOAD RAW DATA ──────────────────────────────────────
df = pd.read_csv(r"C:\Users\Teja\OneDrive\Desktop\linkedin-project\data\Promgram Manager Data - 1.csv")
print(f"✅ Loaded {len(df)} rows and {len(df.columns)} columns")

# ── 2. CLEAN COLUMN NAMES ─────────────────────────────────
df.columns = (
    df.columns
    .str.strip()
    .str.lower()
    .str.replace(" ", "_")
)

# ── 3. DROP USELESS COLUMNS ───────────────────────────────
drop_cols = [
    "image_url", "email", "mobile_phone",
    "website", "linkedin_url", "page_number"
]
df.drop(columns=drop_cols, inplace=True, errors="ignore")

# ── 4. CLEAN TEXT COLUMNS ─────────────────────────────────
text_cols = ["name", "country", "state", "city",
             "industry", "current_employer",
             "latest_education", "degree"]
for col in text_cols:
    if col in df.columns:
        df[col] = df[col].astype(str).str.strip().str.title()
        df[col] = df[col].replace("Nan", None)

# ── 5. CLEAN CONNECTIONS ──────────────────────────────────
df["connections"] = (
    df["connections"]
    .astype(str)
    .str.replace("+", "", regex=False)
    .str.replace(",", "", regex=False)
    .str.strip()
)
df["connections"] = pd.to_numeric(df["connections"], errors="coerce")

# ── 6. CLEAN DATE ─────────────────────────────────────────
df["extracted_at"] = pd.to_datetime(df["extracted_at"], errors="coerce")

# ── 7. FILL MISSING COUNTS WITH 0 ────────────────────────
count_cols = [
    "experience_count", "education_count", "skills_count",
    "languages_count", "certificates_count", "interests_count",
    "projects_count", "recommendations_count"
]
for col in count_cols:
    if col in df.columns:
        df[col] = df[col].fillna(0).astype(int)

# ── 8. ADD USEFUL FEATURES ────────────────────────────────
def seniority(exp):
    if exp <= 2:   return "Junior"
    elif exp <= 5: return "Mid-Level"
    elif exp <= 9: return "Senior"
    else:          return "Executive"

df["seniority_level"] = df["experience_count"].apply(seniority)

df["has_certifications"] = df["certificates_count"].apply(
    lambda x: "Yes" if x > 0 else "No"
)

# ── 9. PREVIEW ────────────────────────────────────────────
print("\n📊 Preview:")
print(df[["name", "industry", "experience_count",
          "seniority_level", "connections"]].head(10))
print("\n📐 Shape:", df.shape)
print("\n❓ Missing values:")
print(df.isnull().sum()[df.isnull().sum() > 0])

# ── 10. LOAD INTO MYSQL ───────────────────────────────────
engine = create_engine(
    "mysql+pymysql://root:1234@localhost/linkedin_db"
)

# Create table manually with LONGTEXT for big columns
with engine.connect() as conn:
    conn.execute(text("DROP TABLE IF EXISTS recruiters"))
    conn.execute(text("""
        CREATE TABLE recruiters (
            name VARCHAR(255),
            about LONGTEXT,
            country VARCHAR(100),
            state VARCHAR(100),
            city VARCHAR(100),
            is_recruiter TINYINT(1),
            page_type VARCHAR(50),
            recruiter_full_name VARCHAR(255),
            recruiter_headline TEXT,
            current_employer VARCHAR(255),
            latest_education VARCHAR(255),
            industry VARCHAR(255),
            connections INT,
            degree VARCHAR(50),
            contact_country VARCHAR(100),
            contact_state VARCHAR(100),
            contact_city VARCHAR(100),
            experience_count INT,
            experience_details LONGTEXT,
            education_count INT,
            education_details LONGTEXT,
            skills_count INT,
            skills_list LONGTEXT,
            languages_count INT,
            languages_details LONGTEXT,
            certificates_count INT,
            certificates_details LONGTEXT,
            interests_count INT,
            interests_list LONGTEXT,
            projects_count INT,
            projects_details LONGTEXT,
            recommendations_count INT,
            recommendations_details LONGTEXT,
            extracted_at DATETIME,
            seniority_level VARCHAR(50),
            has_certifications VARCHAR(5)
        )
    """))
    conn.commit()
    print("\n✅ Table created successfully!")

# Insert data
df.to_sql(
    "recruiters",
    con=engine,
    if_exists="append",
    index=False
)

print("\n✅ Data successfully loaded into MySQL — table: recruiters")
print(f"✅ Total rows inserted: {len(df)}")