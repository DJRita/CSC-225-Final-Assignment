# This file's purpose is to test different commands before things are completed.
import polars as pl
pl.Config.set_fmt_str_lengths(200)
from rich.console import Console
from rich.table import Table

df = pl.read_csv("data/cafe_orders1.csv")
console = Console()
unique_df = df.unique()

# Assignment 1: Removes duplicate orders from csv file.
console.print("Duplicates Removed", style="bold red")
console.print(df.height - unique_df.height)


# Assignment 2: Calculate net revenue after removing duplictates.
console.print("Net Revenue", style="bold green")
net_revenue = unique_df.select((pl.col("price") * pl.col("quantity")).sum()).item()
console.print(f"${net_revenue:.2f}", style="bold green")


# Assignment 3: Count orders with positive quantities.
console.print("Total Orders", style="bold purple")
print(unique_df.filter(pl.col("quantity") > 0).select("order_id").unique().height)


# Assignment 4.1: Find the top-selling items.
revenue_df = unique_df.with_columns(pl.col("item").str.strip_chars().str.to_lowercase().alias("item"),
    (pl.col("price") * pl.col("quantity")).alias("revenue")
)


# Extra question 1: Group items to calulate total revenue.
item_totals = revenue_df.group_by("item").agg(pl.col("revenue").sum())


# Extra question 2: Sort items from higest to lowest revenue.
console.print("Campus Café Weekly Sales Report.", style="bold purple")
sorted_items = item_totals.sort("revenue", descending=True)


# Assignment 4.2: Sort the top 3 selling items by revenue.
top_three = sorted_items.head(3)

table = Table(title="Top 3 Café Items")
table.add_column("Item")
table.add_column("Revenue")
for row in top_three.iter_rows(named=True):
    table.add_row(row["item"].title(), f'${row["revenue"]:.2f}')

console.print(table)


# Assignment 5: Print out every refund with the added note that was attached to it.
refund_table = Table(title="Café Refunds")
refund_table.add_column("Order ID")
refund_table.add_column("Item")
refund_table.add_column("Quantity")
refund_table.add_column("Note")
refunds = unique_df.filter(pl.col("quantity") < 0)


for row in refunds.iter_rows(named=True):
    refund_table.add_row(str(row["order_id"]), row["item"], str(row["quantity"]), row["note"])

console.print(refund_table)