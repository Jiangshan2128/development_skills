"""Read or update one library row in library-core-matrix.xlsx.

show <library>
set <library> --column HEADER --value TEXT [--comment TEXT]
"""
import argparse
import sys
from pathlib import Path

from openpyxl import load_workbook
from openpyxl.comments import Comment

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _bk import LEGEND_SHEET, LONG_SHEET, MATRIX_PATH, MATRIX_SHEET


def find_row(sheet, library):
    for row in range(2, sheet.max_row + 1):
        if sheet.cell(row, 1).value == library:
            return row
    raise SystemExit(f"library not found in {MATRIX_SHEET}: {library}")


def find_column(sheet, header):
    for col in range(1, sheet.max_column + 1):
        if sheet.cell(1, col).value == header:
            return col
    headers = [sheet.cell(1, col).value for col in range(1, sheet.max_column + 1)]
    raise SystemExit(f"column not found: {header}. headers={headers}")


def show(library, matrix_path):
    book = load_workbook(matrix_path, data_only=False)
    sheet = book[MATRIX_SHEET]
    row = find_row(sheet, library)
    print(f"# {MATRIX_SHEET} row {row}")
    for col in range(1, sheet.max_column + 1):
        cell = sheet.cell(row, col)
        comment = None if cell.comment is None else cell.comment.text
        print(f"{sheet.cell(1, col).value}\t{cell.value}\tcomment={comment}")
    print(f"\n# {LEGEND_SHEET}")
    legend = book[LEGEND_SHEET]
    for legend_row in range(1, legend.max_row + 1):
        print(legend.cell(legend_row, 1).value, "|", legend.cell(legend_row, 2).value)


def update_long_table(book, library, column, value):
    if LONG_SHEET not in book.sheetnames:
        return 0
    sheet = book[LONG_SHEET]
    updated = 0
    for row in range(2, sheet.max_row + 1):
        if sheet.cell(row, 1).value == library and sheet.cell(row, 2).value == column:
            sheet.cell(row, 3).value = value
            updated += 1
    return updated


def set_cell(library, column, value, comment, matrix_path):
    book = load_workbook(matrix_path)
    sheet = book[MATRIX_SHEET]
    row = find_row(sheet, library)
    col = find_column(sheet, column)
    cell = sheet.cell(row, col)
    cell.value = value
    if comment:
        cell.comment = Comment(comment, "ad-migration")
        cell.comment.width = 360
        cell.comment.height = 80
    long_rows = update_long_table(book, library, column, value)
    try:
        book.save(matrix_path)
    except PermissionError:
        raise SystemExit(f"cannot write {matrix_path}; close the workbook and retry")
    print(f"saved {library} {column}={value} long_rows={long_rows}")


def main():
    parser = argparse.ArgumentParser(description="Show or update a library row in the migration matrix.")
    parser.add_argument("--matrix", default=str(MATRIX_PATH))
    sub = parser.add_subparsers(dest="command", required=True)

    show_parser = sub.add_parser("show")
    show_parser.add_argument("library")

    set_parser = sub.add_parser("set")
    set_parser.add_argument("library")
    set_parser.add_argument("--column", required=True, help="Header text, such as a tag name or 黄金源")
    set_parser.add_argument("--value", required=True)
    set_parser.add_argument("--comment")

    args = parser.parse_args()
    if args.command == "show":
        show(args.library, args.matrix)
    else:
        set_cell(args.library, args.column, args.value, args.comment, args.matrix)


if __name__ == "__main__":
    main()
