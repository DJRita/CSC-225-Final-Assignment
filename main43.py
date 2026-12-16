import polars as pl
pl.Config.set_fmt_str_lengths(200)
from rich.console import Console
from rich.table import Table

df = pl.read_csv("data2/screentime.csv")
console = Console()
unique_df = df.unique()

# Assignment 1: Place a table of categories.
console.print("Table of categories", style="bold green")
net_revenue = unique_df.select((pl.col("price") * pl.col("quantity")).sum()).item()
console.print(f"${net_revenue:.2f}", style="bold green")


# Assignment 2: Summary of the total hours of screentime.
console.print("Total Orders", style="bold purple")
print(unique_df.filter(pl.col("quantity") > 0).select("order_id").unique().height)


# Assignment 3: Place a ranking for the top 3 apps most used per week.
revenue_df = unique_df.with_columns(pl.col("item").str.strip_chars().str.to_lowercase().alias("item"),
    (pl.col("price") * pl.col("quantity")).alias("revenue")
)


