from pathlib import Path
import pandas as pd
import plotly.express as px
import streamlit as st
from analytics import add_skill_columns, monthly_skill_demand, role_family_frequency, skill_cooccurrence, skill_frequency
from data_quality import validate_job_postings
from generate_data import generate
from skills_gap import build_skills_gap, skills_gap_summary

st.set_page_config(page_title="Kenya Labour Market Intelligence", page_icon="🇰🇪", layout="wide")
st.title("🇰🇪 Kenya Labour Market Intelligence")
st.caption("Job-market analytics | Sector demand | Skills intelligence")

DATA = Path(__file__).parent / "data" / "job_postings.csv"
st.sidebar.header("Data source")
uploaded = st.sidebar.file_uploader("Upload job adverts CSV", type="csv")
if uploaded:
    raw = pd.read_csv(uploaded)
    source_label = "Uploaded dataset"
elif DATA.exists():
    raw = pd.read_csv(DATA)
    if "is_synthetic" in raw.columns and not raw["is_synthetic"].astype(str).str.lower().isin(["true", "1"]).all():
        source_label = "Saved real job-posting dataset"
    else:
        source_label = "Bundled synthetic demonstration dataset"
else:
    # Generate the demo dataset automatically on first launch.
    raw = generate()
    source_label = "Auto-generated synthetic demonstration dataset"

required = {"job_id","posted_date","job_title","sector","location","experience_level","employment_type","education","description","source","is_synthetic"}
missing = required - set(raw.columns)
if missing:
    st.error(f"Missing required columns: {', '.join(sorted(missing))}")
    st.stop()
raw["posted_date"] = pd.to_datetime(raw["posted_date"], errors="coerce")
raw = raw.dropna(subset=["posted_date"])
df = add_skill_columns(raw)
quality = validate_job_postings(raw)

with st.expander("Data quality report", expanded=False):
    q1, q2, q3, q4 = st.columns(4)
    q1.metric("Rows loaded", f"{quality['rows']:,}")
    q2.metric("Duplicate job IDs", f"{quality['duplicate_job_ids']:,}")
    q3.metric("Invalid dates", f"{quality['invalid_posted_dates']:,}")
    q4.metric("Missing required values", f"{quality['missing_required_values']:,}")
    if quality["issues"]:
        for issue in quality["issues"]:
            st.warning(issue)
    else:
        st.success("No structural data-quality issues detected.")

st.sidebar.caption(f"Loaded: {source_label}")
if "is_active" in df.columns:
    include_closed = st.sidebar.checkbox("Include expired adverts", value=False)
    if not include_closed:
        df = df[df["is_active"].astype(str).str.lower().isin(["true", "1"])]
if df.empty:
    st.warning("No job adverts are available for the selected data source and active/expired setting.")
    st.stop()
sectors = st.sidebar.multiselect("Sector", sorted(df.sector.unique()), default=sorted(df.sector.unique()))
locations = st.sidebar.multiselect("Location", sorted(df.location.unique()), default=sorted(df.location.unique()))
levels = st.sidebar.multiselect("Experience level", sorted(df.experience_level.unique()), default=sorted(df.experience_level.unique()))
date_min, date_max = df.posted_date.min().date(), df.posted_date.max().date()
date_range = st.sidebar.date_input("Posting period", (date_min, date_max), min_value=date_min, max_value=date_max)
if isinstance(date_range, tuple) and len(date_range) == 2:
    start, end = pd.Timestamp(date_range[0]), pd.Timestamp(date_range[1])
else:
    start, end = pd.Timestamp(date_min), pd.Timestamp(date_max)
f = df[df.sector.isin(sectors) & df.location.isin(locations) & df.experience_level.isin(levels) & df.posted_date.between(start, end)]

if f.empty:
    st.warning("No job adverts match the selected filters. Adjust the filters in the sidebar.")
    st.stop()

total = len(f)
c1,c2,c3,c4 = st.columns(4)
c1.metric("Job adverts", f"{total:,}")
c2.metric("Sectors", f"{f.sector.nunique():,}")
c3.metric("Locations", f"{f.location.nunique():,}")
c4.metric("Avg. skills per advert", f"{f.skill_count.mean():.1f}" if total else "0")
if "is_active" in raw.columns:
    closed_count = raw["is_active"].astype(str).str.lower().isin(["false", "0"]).sum()
    st.caption(f"Historical expired adverts retained in database: {closed_count:,}")
if f["is_synthetic"].astype(str).str.lower().isin(["true","1"]).all():
    st.info("Demonstration only: all records in this view are synthetic and are not actual Kenyan vacancies.")
elif f["is_synthetic"].astype(str).str.lower().isin(["true","1"]).any():
    st.warning("This filtered dataset mixes synthetic and non-synthetic records. Interpret results carefully.")

left,right = st.columns(2)
with left:
    st.subheader("Job demand by sector")
    sector_counts = f.groupby("sector").size().reset_index(name="job_adverts").sort_values("job_adverts", ascending=False)
    st.plotly_chart(px.bar(sector_counts, x="sector", y="job_adverts", color="sector"), use_container_width=True)
with right:
    st.subheader("Demand by location")
    loc_counts = f.groupby("location").size().reset_index(name="job_adverts").sort_values("job_adverts", ascending=False)
    st.plotly_chart(px.bar(loc_counts, x="location", y="job_adverts", color="location"), use_container_width=True)

left,right = st.columns(2)
with left:
    st.subheader("Most requested skills")
    skills = f[["job_id","skills"]].explode("skills").dropna().groupby("skills").job_id.nunique().reset_index(name="job_adverts").sort_values("job_adverts", ascending=False).head(15)
    st.plotly_chart(px.bar(skills.sort_values("job_adverts"), x="job_adverts", y="skills", orientation="h"), use_container_width=True)
with right:
    st.subheader("Experience level")
    exp = f.groupby("experience_level").size().reset_index(name="job_adverts")
    st.plotly_chart(px.pie(exp, names="experience_level", values="job_adverts", hole=.45), use_container_width=True)

left, right = st.columns(2)
with left:
    st.subheader("Occupation families")
    role_counts = role_family_frequency(f)
    st.plotly_chart(px.bar(role_counts, x="job_postings", y="role_family", orientation="h"), use_container_width=True)
with right:
    st.subheader("Skills most often requested together")
    pairs = skill_cooccurrence(f, min_pair_count=1).head(12)
    if pairs.empty:
        st.info("Not enough skill combinations in this filtered dataset yet.")
    else:
        pairs["pair"] = pairs["skill_a"] + " + " + pairs["skill_b"]
        st.plotly_chart(px.bar(pairs.sort_values("job_postings"), x="job_postings", y="pair", orientation="h"), use_container_width=True)

st.subheader("Candidate skills gap analyser")
st.caption("Select skills you already have. The tool compares them with skills requested in the currently filtered job adverts.")
market_skills = sorted({skill for skill_list in f["skills"] for skill in skill_list})
candidate_skills = st.multiselect(
    "Your current skills",
    market_skills,
    help="Select only skills you can genuinely demonstrate. This is a self-assessment, not an automated CV verification.",
    key="candidate_skills",
)
gap = build_skills_gap(f, candidate_skills, top_n=max(1, len(market_skills)))
summary = skills_gap_summary(gap)
g1, g2, g3 = st.columns(3)
g1.metric("Skills selected", f"{summary['skills_present']:,}")
g2.metric("Market skills not selected", f"{summary['skills_missing']:,}")
g3.metric("Coverage of tracked skills", f"{summary['coverage_pct']:.1f}%")
missing_skills = gap[~gap["candidate_has"]].copy()
if missing_skills.empty:
    st.success("You selected every skill tracked in this filtered dataset.")
else:
    st.markdown("**Priority skills to consider developing**")
    st.dataframe(
        missing_skills[["skill", "job_postings", "demand_pct"]].rename(
            columns={"skill": "Skill", "job_postings": "Job adverts", "demand_pct": "Share of filtered adverts (%)"}
        ),
        use_container_width=True,
        hide_index=True,
    )
    st.download_button(
        "Download my skills gap report (CSV)",
        missing_skills[["skill", "job_postings", "demand_pct"]].to_csv(index=False).encode("utf-8"),
        "kenya_skills_gap_report.csv",
        "text/csv",
    )
st.caption("Priority is based on the share of adverts requesting each missing skill. It is a learning-priority signal, not a guarantee of employability or a measure of your proficiency.")

st.subheader("Monthly skill demand")
monthly = monthly_skill_demand(f)
if not monthly.empty:
    chosen_skills = st.multiselect("Compare skills", sorted(monthly.skill.unique()),
                                   default=monthly.groupby("skill").job_postings.sum().nlargest(5).index.tolist())
    monthly_view = monthly[monthly.skill.isin(chosen_skills)]
    if not monthly_view.empty:
        st.plotly_chart(px.line(monthly_view, x="month", y="job_postings", color="skill", markers=True), use_container_width=True)
else:
    st.info("No dated skill records available for the current filters.")

st.subheader("Published salary transparency")
pay_fields = {"pay_min", "pay_max", "pay_currency", "pay_interval"}
if pay_fields.issubset(f.columns):
    salary = f.copy()
    salary["pay_min_num"] = pd.to_numeric(salary["pay_min"], errors="coerce")
    salary["pay_max_num"] = pd.to_numeric(salary["pay_max"], errors="coerce")
    salary = salary[
        salary["pay_currency"].fillna("").astype(str).str.strip().ne("")
        & salary["pay_interval"].fillna("").astype(str).str.strip().ne("")
        & (salary["pay_min_num"].notna() | salary["pay_max_num"].notna())
    ].copy()
    if "pay_range_count" in f.columns:
        multi_range_count = pd.to_numeric(f["pay_range_count"], errors="coerce").gt(1).sum()
        if multi_range_count:
            st.caption(f"{int(multi_range_count):,} adverts contain multiple distinct published pay bands. These are retained in the CSV and are not collapsed into one figure.")
    if salary.empty:
        st.info("No single published salary range is available in the selected adverts. The dashboard does not estimate or invent pay.")
    else:
        salary["pay_midpoint"] = (salary["pay_min_num"] + salary["pay_max_num"]) / 2
        salary_summary = (salary.groupby(["pay_currency", "pay_interval"])
                          .agg(adverts_with_pay=("job_id", "nunique"),
                               median_published_midpoint=("pay_midpoint", "median"))
                          .reset_index()
                          .sort_values("adverts_with_pay", ascending=False))
        st.dataframe(salary_summary, use_container_width=True, hide_index=True)
        currency_options = sorted(salary["pay_currency"].unique().tolist())
        selected_currency = st.selectbox("Salary currency", currency_options)
        interval_options = sorted(salary.loc[salary["pay_currency"] == selected_currency, "pay_interval"].unique().tolist())
        selected_interval = st.selectbox("Pay interval", interval_options)
        salary_view = salary[(salary["pay_currency"] == selected_currency) &
                             (salary["pay_interval"] == selected_interval)]
        if len(salary_view) >= 2:
            by_sector = (salary_view.groupby("sector")["pay_midpoint"].median()
                         .sort_values(ascending=False).reset_index())
            st.plotly_chart(px.bar(by_sector, x="sector", y="pay_midpoint",
                                   title=f"Median published pay midpoint ({selected_currency} / {selected_interval})"),
                            use_container_width=True)
        salary["published_pay_range"] = salary.apply(
            lambda row: (
                (f'{row["pay_min_num"]:,.0f}' if pd.notna(row["pay_min_num"]) else "—")
                + " – "
                + (f'{row["pay_max_num"]:,.0f}' if pd.notna(row["pay_max_num"]) else "—")
                + f' {row["pay_currency"]}/{row["pay_interval"]}'
            ), axis=1
        )
        st.caption("Pay is shown exactly in the source-published currency and interval. Different currencies and intervals are never combined or converted.")
        salary_display_cols = ["job_title", "employer", "sector", "location", "published_pay_range", "source", "source_url"]
        salary_display_cols = [col for col in salary_display_cols if col in salary.columns]
        st.dataframe(salary[salary_display_cols], use_container_width=True, hide_index=True)
else:
    st.info("Salary analysis is available when the uploaded dataset contains published pay fields.")

st.subheader("Posting trend")
trend = f.set_index("posted_date").resample("MS").size().reset_index(name="job_adverts")
st.plotly_chart(px.line(trend, x="posted_date", y="job_adverts", markers=True), use_container_width=True)
st.subheader("Job advert explorer")
display_cols = ["posted_date", "job_title", "employer", "sector", "location", "experience_level", "employment_type", "education", "skills", "pay_min", "pay_max", "pay_currency", "pay_interval", "source"]
display_cols = [col for col in display_cols if col in f.columns]
st.dataframe(f[display_cols].sort_values("posted_date", ascending=False), use_container_width=True, hide_index=True)
if "attribution_required" in f.columns and f["attribution_required"].astype(str).str.lower().isin(["true", "1"]).any():
    st.warning("Some records require source attribution. Review attribution_text and attribution_link before redistributing or presenting individual records.")
if "source_url" in f.columns:
    st.caption("Source URLs are retained in the downloaded CSV for traceability.")
st.download_button("Download filtered job adverts (CSV)", f.to_csv(index=False).encode("utf-8"), "filtered_kenya_job_adverts.csv", "text/csv")
st.caption("Skill extraction uses transparent keyword patterns, not a trained NLP model. Job-posting counts measure adverts in the selected dataset, not the entire Kenyan labour market.")
