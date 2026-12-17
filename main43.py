import polars as pl
pl.Config.set_fmt_str_lengths(200)
from rich.console import Console
from rich.table import Table

console = Console()

df = pl.read_csv(
    "data3/screentime.csv",
    schema_overrides={"day_ID": pl.String},
    try_parse_dates=True,
)
unique_df = df.unique()

# Map each *_hrs column to its app name and category.
app_categories = pl.DataFrame({
    "hrs_col": [
        "insta_hrs",
        "tt_hrs",
        "yt_hrs",
        "safari_hrs",
        "misc_hrs",
    ],
    "app": ["Instagram", "TikTok", "YouTube", "Safari", "Other"],
    "category": ["Social", "Social", "Entertainment", "Browser", "Other"],
})

long_df = (
    unique_df.select(["day_ID", "date", "insta_hrs", "tt_hrs", "yt_hrs", "safari_hrs", "misc_hrs"])
    .unpivot(
        index=["day_ID", "date"],
        on=["insta_hrs", "tt_hrs", "yt_hrs", "safari_hrs", "misc_hrs"],
        variable_name="hrs_col",
        value_name="hours",
    )
    .join(app_categories, on="hrs_col", how="left")
    .drop("hrs_col")
    .with_columns(
        pl.col("app").str.strip_chars().str.to_lowercase().alias("app_norm"),
        pl.col("date").dt.truncate("1w").alias("week_start"),
    )
)

# Assignment 1: Table of categories (total hours, average daily hours per category, and share)
total_hrs = long_df["hours"].sum()
cat_summary = (
    long_df.group_by("category")
    .agg(
        pl.col("hours").sum().alias("total_hrs"),
        pl.col("hours").mean().alias("avg_entry_hrs"),
    )
    .with_columns((pl.col("total_hrs") / total_hrs * 100).alias("pct_share"))
    .sort("total_hrs", descending=True)
)

cat_table = Table(title="Screen Time by Category")
cat_table.add_column("Category", style="cyan")
cat_table.add_column("Total Hours", justify="right", style="green")
cat_table.add_column("Avg / Row", justify="right")
cat_table.add_column("Share %", justify="right")

for row in cat_summary.iter_rows(named=True):
  cat_table.add_row(
      row["category"],
      f"{row['total_hrs']:.2f}",
      f"{row['avg_entry_hrs']:.2f}",
      f"{row['pct_share']:.1f}%",
  )

console.print(cat_table)

# Assignment 2: Summary of total hours of screentime (plus daily totals)
console.print(f"\nTotal Screentime Hours: {total_hrs:.2f}", style="bold purple")
daily_totals = (
    long_df.group_by(["day_ID", "date"])
    .agg(pl.col("hours").sum().alias("daily_hrs"))
    .sort("date")
)
print(daily_totals)

# Assignment 3: Ranking for the top 3 apps most used per week
weekly_app_rank = (
    long_df.group_by(["week_start", "app"])
    .agg(pl.col("hours").sum().alias("weekly_hrs"))
    .with_columns(
        pl.col("weekly_hrs")
        .rank(method="dense", descending=True)
        .over("week_start")
        .alias("rank")
    )
    .filter(pl.col("rank") <= 3)
    .sort(["week_start", "rank", "app"])
)

rank_table = Table(title="Top 3 Apps Most Used Per Week")
rank_table.add_column("Week Starting", style="cyan")
rank_table.add_column("Rank", justify="center", style="yellow")
rank_table.add_column("App", style="bold")
rank_table.add_column("Weekly Hours", justify="right", style="green")

for row in weekly_app_rank.iter_rows(named=True):
  ws = row["week_start"]
  week_str = ws.strftime("%Y-%m-%d") if hasattr(ws, "strftime") else str(ws)[:10]
  rank_table.add_row(
      week_str,
      str(int(row["rank"])),
      row["app"],
      f"{row['weekly_hrs']:.2f}",
  )

console.print(rank_table)