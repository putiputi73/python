-- SQLite/PostgreSQL-compatible starter schema
CREATE TABLE IF NOT EXISTS job_postings (
    job_id TEXT PRIMARY KEY,
    posted_date DATE NOT NULL,
    job_title TEXT NOT NULL,
    sector TEXT NOT NULL,
    location TEXT NOT NULL,
    county TEXT,
    experience_level TEXT,
    employment_type TEXT,
    education TEXT,
    description TEXT NOT NULL,
    source TEXT NOT NULL,
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE
);

CREATE TABLE IF NOT EXISTS job_skills (
    job_id TEXT NOT NULL REFERENCES job_postings(job_id),
    skill TEXT NOT NULL,
    PRIMARY KEY (job_id, skill)
);

CREATE INDEX IF NOT EXISTS idx_jobs_posted_date ON job_postings(posted_date);
CREATE INDEX IF NOT EXISTS idx_jobs_sector_location ON job_postings(sector, location);
CREATE INDEX IF NOT EXISTS idx_skills_skill ON job_skills(skill);
