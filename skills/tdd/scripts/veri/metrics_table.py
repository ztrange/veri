"""The report's markdown table rows and headings."""
UNKNOWN = "unknown"

RIGHT = "---:"

def row(cells):
    print("| " + " | ".join(cells) + " |")

def heading_block(heading):
    print()
    print(heading)
    print()

def table_head(heading, key_column, columns, aligns):
    heading_block(heading)
    row([key_column] + columns)
    row(["---"] + aligns)
