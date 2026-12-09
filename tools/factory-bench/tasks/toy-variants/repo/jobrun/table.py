"""Aligned plain-text tables for the command line."""


def render(headers, rows) -> str:
    """Left-align every column to its widest cell; a rule separates the header from the body.

    Each row must have one cell per header. Trailing spaces are removed from each line.
    """
    cells = [[str(h) for h in headers]]
    for row in rows:
        if len(row) != len(headers):
            raise ValueError(f"row has {len(row)} cells, want {len(headers)}")
        cells.append([str(c) for c in row])
    widths = [max(len(row[i]) for row in cells) for i in range(len(headers))]
    out = []
    for n, row in enumerate(cells):
        out.append("  ".join(cell.ljust(w) for cell, w in zip(row, widths)).rstrip())
        if n == 0:
            out.append("  ".join("-" * w for w in widths))
    return "\n".join(out)
