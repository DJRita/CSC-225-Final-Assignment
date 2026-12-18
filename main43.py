import polars as pl
pl.Config.set_fmt_str_lengths(200)
from rich.console import Console
from rich.table import Table

console = Console()

# (AI was used here.)
df = pl.read_csv(
    "data3/screentime.csv",
    schema_overrides={"day_ID": pl.String},
    try_parse_dates=True,
)
unique_df = df.unique()

# Categorize each *_hrs column to its app name and category. (AI was used here.)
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

# The class below is used to categorize the screen time's genre/app and calculate the screen time and rank. 
class ScreenTimeAssignments:

  def __init__(self, df: pl.DataFrame):
    self.df = df
    self.total_hrs = df["hours"].sum()

# Assignment 1: Table of categories (total hours, average daily hours per category, and percentage (share).)
  def category_table(self) -> pl.DataFrame:
    return (
        self.df.group_by("category")
        .agg(
            pl.col("hours").sum().alias("total_hrs"),
            pl.col("hours").mean().alias("avg_entry_hrs"),
        )
        .with_columns((pl.col("total_hrs") / self.total_hrs * 100).alias("pct_share"))
        .sort("total_hrs", descending=True)
    )

# Assignment 2: Summary of total hours of screentime.
  def daily_totals(self) -> pl.DataFrame:
    return (
        self.df.group_by(["day_ID", "date"])
        .agg(pl.col("hours").sum().alias("daily_hrs"))
        .sort("date")
    )
  
# Assignment 3: Ranking for the top 3 apps most used per day.
  def daily_app_rank(self, top_n: int = 3) -> pl.DataFrame:
    return (
        self.df.group_by(["day_ID", "date", "app"])
        .agg(pl.col("hours").sum().alias("daily_hrs"))
        .with_columns(
            pl.col("daily_hrs")
            .rank(method="dense", descending=True)
            .over(["day_ID", "date"])
            .alias("rank")
        )
        .filter(pl.col("rank") <= top_n)
        .sort(["date", "rank", "app"])
    )

# The class below is used to display the assignments 1-3.
class ScreenTimeDisplay:

  def __init__(self, out_console: Console):
    self.console = out_console

  def show_category_table(self, cat_summary: pl.DataFrame) -> None:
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

    self.console.print(cat_table)

  def show_total_and_daily(self, total_hrs: float, daily_totals: pl.DataFrame) -> None:
    self.console.print(f"\nTotal Screentime Hours: {total_hrs:.2f}", style="bold purple")
    print(daily_totals)

  def show_daily_rank_table(self, daily_app_rank: pl.DataFrame) -> None:
    rank_table = Table(title="Top 3 Apps Most Used Per Day")
    rank_table.add_column("Date", style="cyan")
    rank_table.add_column("Day ID", style="dim")
    rank_table.add_column("Rank", justify="center", style="yellow")
    rank_table.add_column("App", style="bold")
    rank_table.add_column("Daily Hours", justify="right", style="green")

    for row in daily_app_rank.iter_rows(named=True):
      d = row["date"]
      date_str = d.strftime("%Y-%m-%d") if hasattr(d, "strftime") else str(d)[:10]
      rank_table.add_row(
          date_str,
          str(row["day_ID"]),
          str(int(row["rank"])),
          row["app"],
          f"{row['daily_hrs']:.2f}",
      )

    self.console.print(rank_table)

  def run_menu(self, assignments: "ScreenTimeAssignments") -> None:
    while True:
      self.console.print("\nWhat would you like to view?", style="bold cyan")
      self.console.print("  1. Table of categories (total, average, share)")
      self.console.print("  2. Total hours & daily screentime summary")
      self.console.print("  3. Top 3 most-used apps per day")
      self.console.print("  4. Show all")
      self.console.print("  5. Quit")

      choice = input("Enter choice (1/2/3/4/5): ").strip().lower()

      if choice == "1":
        self.show_category_table(assignments.category_table())
      elif choice == "2":
        self.show_total_and_daily(
            assignments.total_hrs, assignments.daily_totals()
        )
      elif choice == "3":
        self.show_daily_rank_table(assignments.daily_app_rank())
      elif choice == "4":
        self.show_category_table(assignments.category_table())
        self.show_total_and_daily(
            assignments.total_hrs, assignments.daily_totals()
        )
        self.show_daily_rank_table(assignments.daily_app_rank())
      elif choice == "5":
        self.console.print("Goodbye!")
        break
      else:
        self.console.print(
            "\nInvalid choice. Please enter 1, 2, 3, 4, or 5.", style="red"
        )


assignments = ScreenTimeAssignments(long_df)
display = ScreenTimeDisplay(console)

display.run_menu(assignments)
