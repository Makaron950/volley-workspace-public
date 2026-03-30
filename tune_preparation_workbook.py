from __future__ import annotations

from copy import copy
import os
from pathlib import Path

from openpyxl import load_workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.worksheet.properties import PageSetupProperties
from openpyxl.utils.cell import coordinate_to_tuple


ROOT_DIR = Path(__file__).resolve().parent
GENERATED_DATA_DIR = ROOT_DIR / "data" / "generated"


def _optional_env_path(var_name: str) -> Path | None:
    raw_value = os.environ.get(var_name, "").strip()
    if not raw_value:
        return None
    return Path(raw_value).expanduser()


ENV_SOURCE_CANDIDATE = _optional_env_path("PREPARATION_WORKBOOK_PATH")

SOURCE_CANDIDATES = [
    *([ENV_SOURCE_CANDIDATE] if ENV_SOURCE_CANDIDATE else []),
    Path.home() / "Desktop" / "preparation.xlsx",
    Path.home() / "Desktop" / "Data_volley" / "preparation.xlsx",
    Path.home() / "Documents" / "preparation.xlsx",
    Path.home() / "Dokumenty" / "preparation.xlsx",
    GENERATED_DATA_DIR / "preparation_tuned_onepage.xlsx",
]
WORKING_TARGET = GENERATED_DATA_DIR / "preparation_tuned_onepage.xlsx"
PDF_TARGET = GENERATED_DATA_DIR / "preparation_tuned_onepage_pdf.xlsx"
LEGACY_TARGET = GENERATED_DATA_DIR / "preparation_tuned.xlsx"

STANDARD_SHEETS = {"service", "pass", "q_h", "1t", "pipe", "Spike_aP"}
WIDE_SHEETS = STANDARD_SHEETS | {"combinations", "so_bp", "distr"}

METRIC_TOKENS = {
    "EFF",
    "TOT",
    "=",
    "%",
    "-",
    "!",
    "+",
    "/",
    "#",
    "OP%",
    "%BP",
    "SK",
    "WON",
    "LOST",
    "SO",
    "K%",
    "W/L",
    "Rtot",
    "R ef%",
    "FBSO",
    "Stot",
    "S#",
    "S/",
    "A#",
    "M#",
    "TR#",
}

SECTION_FILL = "EEF4FA"
SUBSECTION_FILL = "F6F9FC"
HEADER_FILL = "E2EAF3"
ACCENT_FILL = "D9E7F5"
INK = "1F2937"
MUTED = "64748B"
ACCENT = "94A3B8"
SOFT_BORDER = Side(style="thin", color="CBD5E1")
STRONG_BORDER = Side(style="medium", color="94A3B8")


def used_bounds(ws) -> tuple[int, int, int, int]:
    min_row = 10**9
    min_col = 10**9
    max_row = 0
    max_col = 0
    for (row, col), cell in ws._cells.items():
        if cell.value is None:
            continue
        min_row = min(min_row, row)
        min_col = min(min_col, col)
        max_row = max(max_row, row)
        max_col = max(max_col, col)
    if max_row == 0:
        return 1, 1, 1, 1
    return min_row, min_col, max_row, max_col


def resolve_source() -> Path:
    for candidate in SOURCE_CANDIDATES:
        if candidate.exists():
            return candidate
    raise FileNotFoundError(
        "No preparation workbook found. Set PREPARATION_WORKBOOK_PATH or place preparation.xlsx in a standard local folder."
    )


def dimension_bounds(ws) -> tuple[int, int, int, int]:
    ref = ws.calculate_dimension()
    start, end = ref.split(":") if ":" in ref else (ref, ref)
    min_row, min_col = coordinate_to_tuple(start)
    max_row, max_col = coordinate_to_tuple(end)
    return min_row, min_col, max_row, max_col


def copy_font(cell, **updates) -> None:
    font = copy(cell.font)
    for key, value in updates.items():
        setattr(font, key, value)
    cell.font = font


def copy_alignment(cell, **updates) -> None:
    alignment = copy(cell.alignment)
    for key, value in updates.items():
        setattr(alignment, key, value)
    cell.alignment = alignment


def copy_border(cell, **updates) -> None:
    border = copy(cell.border)
    for key, value in updates.items():
        setattr(border, key, value)
    cell.border = border


def set_fill(cell, color: str) -> None:
    cell.fill = PatternFill(fill_type="solid", fgColor=color)


def style_full_row(ws, row: int, start_col: int, end_col: int, fill: str | None = None) -> None:
    for col in range(start_col, end_col + 1):
        cell = ws.cell(row, col)
        if fill:
            set_fill(cell, fill)
        copy_alignment(cell, vertical="center")
        copy_border(cell, top=SOFT_BORDER, bottom=SOFT_BORDER)


def configure_print(
    ws,
    min_row: int,
    min_col: int,
    max_row: int,
    max_col: int,
    *,
    fit_height: int = 1,
) -> None:
    ws.sheet_view.showGridLines = False
    ws.page_margins.left = 0.18
    ws.page_margins.right = 0.18
    ws.page_margins.top = 0.3
    ws.page_margins.bottom = 0.3
    ws.page_margins.header = 0.15
    ws.page_margins.footer = 0.15
    ws.page_setup.paperSize = ws.PAPERSIZE_A4
    ws.page_setup.orientation = ws.ORIENTATION_LANDSCAPE if ws.title in WIDE_SHEETS else ws.ORIENTATION_PORTRAIT
    ws.page_setup.fitToWidth = 1
    ws.page_setup.fitToHeight = fit_height
    ws.page_setup.horizontalDpi = 300
    ws.page_setup.verticalDpi = 300
    ws.print_options.horizontalCentered = True
    ws.print_options.verticalCentered = False
    ws.sheet_properties.pageSetUpPr = PageSetupProperties(fitToPage=True)
    ws.print_area = f"{ws.cell(min_row, min_col).coordinate}:{ws.cell(max_row, max_col).coordinate}"


def merged_ranges_by_row(ws) -> dict[int, list[tuple[int, int]]]:
    ranges: dict[int, list[tuple[int, int]]] = {}
    for merged in ws.merged_cells.ranges:
        min_col, min_row, max_col, max_row = merged.bounds
        if min_row != max_row:
            continue
        ranges.setdefault(min_row, []).append((min_col, max_col))
    return ranges


def style_merged_title(ws, row: int, start_col: int, end_col: int, fill: str, size: float) -> None:
    cell = ws.cell(row, start_col)
    set_fill(cell, fill)
    copy_font(cell, name="Avenir Next Regular", sz=size, bold=True, color=INK)
    copy_alignment(cell, horizontal="center", vertical="center")
    copy_border(cell, bottom=STRONG_BORDER)
    ws.row_dimensions[row].height = max(ws.row_dimensions[row].height or 0, 28)


def looks_like_header(values: list[object]) -> bool:
    text_values = [str(value).strip() for value in values if isinstance(value, str) and str(value).strip()]
    if not text_values:
        return False
    token_hits = sum(1 for value in text_values if value in METRIC_TOKENS)
    repeated_metrics = sum(1 for value in text_values if value in {"TOT", "EFF", "%"})
    return token_hits >= 4 or repeated_metrics >= 3


def style_header_row(ws, row: int, start_col: int, end_col: int) -> None:
    style_full_row(ws, row, start_col, end_col, fill=HEADER_FILL)
    for col in range(start_col, end_col + 1):
        cell = ws.cell(row, col)
        copy_font(cell, name="Avenir Next Regular", sz=7.5, bold=True, color=INK)
        copy_alignment(cell, horizontal="center", vertical="center")
    ws.row_dimensions[row].height = max(ws.row_dimensions[row].height or 0, 14)


def is_zeroish(value) -> bool:
    if value is None:
        return True
    if isinstance(value, bool):
        return not value
    if isinstance(value, (int, float)):
        return abs(float(value)) < 1e-9
    if isinstance(value, str):
        text = value.strip()
        if not text:
            return True
        if text in {"-", "0", "0%", "0.0%", "0,0%", "0,00%"}:
            return True
    return False


def tune_data_rows(
    ws,
    values_ws,
    start_row: int,
    end_row: int,
    end_col: int,
    skip_rows: set[int] | None = None,
    *,
    hide_zero_rows: bool = False,
) -> None:
    skip_rows = skip_rows or set()
    for row in range(start_row, end_row + 1):
        if row in skip_rows:
            continue
        if not hide_zero_rows:
            ws.row_dimensions[row].hidden = False
        if ws.row_dimensions[row].hidden and hide_zero_rows:
            continue
        display_values = [values_ws.cell(row, col).value for col in range(1, end_col + 1)]
        if not any(value is not None for value in display_values):
            continue
        if any(isinstance(value, str) and value.strip() in METRIC_TOKENS for value in display_values):
            continue
        label_value = display_values[0]
        if hide_zero_rows and isinstance(label_value, str) and label_value.strip():
            stat_values = display_values[1:]
            if stat_values and all(is_zeroish(value) for value in stat_values):
                ws.row_dimensions[row].hidden = True
                continue
        ws.row_dimensions[row].height = max(ws.row_dimensions[row].height or 0, 12.5)
        label = ws.cell(row, 1).value
        for col in range(1, end_col + 1):
            cell = ws.cell(row, col)
            if cell.value is None:
                continue
            copy_alignment(cell, vertical="center")
            if (cell.font.sz or 0) < 7:
                copy_font(cell, name="Avenir Next Regular", sz=7)
        if isinstance(label, str) and label.strip():
            copy_font(ws.cell(row, 1), name="Avenir Next Regular", sz=7, color=INK)
            copy_alignment(ws.cell(row, 1), horizontal="left", vertical="center")


def style_summary_rows(ws, header_rows: list[int], end_col: int) -> None:
    for header_row in header_rows:
        summary_row = header_row + 1
        if ws.row_dimensions[summary_row].hidden:
            continue
        if ws.cell(summary_row, 1).value is None:
            continue
        for col in range(1, end_col + 1):
            cell = ws.cell(summary_row, col)
            if cell.value is None:
                continue
            set_fill(cell, SUBSECTION_FILL)
            copy_font(cell, name="Avenir Next Regular", sz=7.5, bold=True, color=INK)
            copy_alignment(cell, vertical="center")
            copy_border(cell, top=SOFT_BORDER, bottom=SOFT_BORDER)
        ws.row_dimensions[summary_row].height = max(ws.row_dimensions[summary_row].height or 0, 13)


def tune_standard_sheet(ws, values_ws, *, hide_zero_rows: bool) -> None:
    min_row, min_col, max_row, max_col = used_bounds(ws)
    print_min_row, print_min_col, print_max_row, print_max_col = dimension_bounds(ws)
    configure_print(ws, print_min_row, print_min_col, print_max_row, print_max_col, fit_height=1)
    merged_by_row = merged_ranges_by_row(ws)
    title_rows: set[int] = set()
    header_rows: list[int] = []

    for row, ranges in merged_by_row.items():
        for start_col, end_col in ranges:
            width = end_col - start_col + 1
            if width >= max_col - 1:
                style_merged_title(ws, row, start_col, end_col, SECTION_FILL, 13.5)
                title_rows.add(row)

    for row in range(min_row, max_row + 1):
        values = [ws.cell(row, col).value for col in range(min_col, max_col + 1)]
        if looks_like_header(values):
            style_header_row(ws, row, min_col, max_col)
            header_rows.append(row)

    style_summary_rows(ws, header_rows, max_col)
    skip_rows = set(title_rows) | set(header_rows) | {row + 1 for row in header_rows}
    tune_data_rows(ws, values_ws, min_row, max_row, max_col, skip_rows=skip_rows, hide_zero_rows=hide_zero_rows)


def tune_combinations(ws, values_ws, *, hide_zero_rows: bool) -> None:
    min_row, min_col, max_row, max_col = used_bounds(ws)
    print_min_row, print_min_col, print_max_row, print_max_col = dimension_bounds(ws)
    configure_print(ws, print_min_row, print_min_col, print_max_row, print_max_col, fit_height=1)
    merged_by_row = merged_ranges_by_row(ws)
    header_rows: list[int] = []
    title_rows: set[int] = set()

    for row, ranges in merged_by_row.items():
        for start_col, end_col in ranges:
            width = end_col - start_col + 1
            if width >= max_col - 4:
                style_merged_title(ws, row, start_col, end_col, SECTION_FILL, 13.5)
                title_rows.add(row)
            elif width >= 3:
                cell = ws.cell(row, start_col)
                set_fill(cell, SUBSECTION_FILL)
                copy_font(cell, name="Avenir Next Regular", sz=8.5, bold=True, color=INK)
                copy_alignment(cell, horizontal="center", vertical="center")
                copy_border(cell, bottom=SOFT_BORDER)
                ws.row_dimensions[row].height = max(ws.row_dimensions[row].height or 0, 16)

    for row in range(min_row, max_row + 1):
        values = [ws.cell(row, col).value for col in range(min_col, max_col + 1)]
        if looks_like_header(values):
            style_header_row(ws, row, min_col, max_col)
            header_rows.append(row)

    style_summary_rows(ws, header_rows, max_col)
    skip_rows = set(title_rows) | set(header_rows) | {row + 1 for row in header_rows}
    tune_data_rows(ws, values_ws, min_row, max_row, max_col, skip_rows=skip_rows, hide_zero_rows=hide_zero_rows)


def tune_so_bp(ws, values_ws) -> None:
    if (1048576, 2) in ws._cells and ws._cells[(1048576, 2)].value is None:
        del ws._cells[(1048576, 2)]
    if 1048576 in ws.row_dimensions:
        del ws.row_dimensions[1048576]

    # openpyxl rewrites these merged-cell range formulas as broken array formulas.
    # Preserve the already calculated values from the source workbook instead.
    for (row, col), cell in list(ws._cells.items()):
        if not isinstance(cell.value, str) or not cell.value.startswith("=") or ":" not in cell.value:
            continue
        cached_value = values_ws.cell(row, col).value
        cell.value = cached_value

    min_row, min_col, max_row, max_col = used_bounds(ws)
    print_min_row, print_min_col, print_max_row, print_max_col = dimension_bounds(ws)
    configure_print(ws, print_min_row, print_min_col, print_max_row, print_max_col, fit_height=1)

    section_rows = [2, 7, 12, 17, 27]
    band_rows = [5, 8, 14, 18, 28]
    label_rows = [21, 22, 23, 24, 29, 30, 31, 32, 33, 34]

    for row in section_rows:
        style_full_row(ws, row, min_col, max_col, fill=ACCENT_FILL)
        for col in range(min_col, max_col + 1):
            cell = ws.cell(row, col)
            copy_font(cell, name="Avenir Next Regular", sz=8.5, bold=True, color=INK)
            copy_alignment(cell, horizontal="center", vertical="center")
        ws.row_dimensions[row].height = max(ws.row_dimensions[row].height or 0, 24)

    for row in band_rows:
        style_full_row(ws, row, min_col, max_col, fill=SUBSECTION_FILL)
        for col in range(min_col, max_col + 1):
            cell = ws.cell(row, col)
            if cell.value is None:
                continue
            copy_font(cell, name="Avenir Next Regular", sz=8.5, bold=True, color=INK)
        ws.row_dimensions[row].height = max(ws.row_dimensions[row].height or 0, 23)

    for row in label_rows:
        for col in range(min_col, max_col + 1):
            cell = ws.cell(row, col)
            if cell.value is None:
                continue
            if isinstance(cell.value, str):
                copy_font(cell, name="Avenir Next Regular", sz=7.5, color=INK)
                if col in {1, 12}:
                    copy_alignment(cell, horizontal="left", vertical="center")
            else:
                copy_font(cell, name="Avenir Next Regular", sz=7.5, color=INK)
                copy_alignment(cell, horizontal="center", vertical="center")

    if ws["A24"].value == "LOST RALIES":
        ws["A24"] = "LOST RALLIES"


def tune_distr(ws) -> None:
    min_row, min_col, max_row, max_col = used_bounds(ws)
    print_min_row, print_min_col, print_max_row, print_max_col = dimension_bounds(ws)
    configure_print(ws, print_min_row, print_min_col, print_max_row, print_max_col, fit_height=2)

    title_rows = [2, 16, 30, 44, 58, 72]
    block_rows = [4, 10, 18, 24, 32, 38, 46, 52, 60, 66, 74, 80]

    copy_font(ws["A1"], name="Avenir Next Regular", sz=13.5, bold=True, color=INK)
    copy_alignment(ws["A1"], horizontal="left", vertical="center")
    ws.row_dimensions[1].height = max(ws.row_dimensions[1].height or 0, 22)

    for row in title_rows:
        style_full_row(ws, row, min_col, max_col, fill=SECTION_FILL)
        title_cell = ws.cell(row, 1)
        if isinstance(title_cell.value, str) and title_cell.value.startswith("Distrubution"):
            title_cell.value = title_cell.value.replace("Distrubution", "Distribution")
        copy_font(title_cell, name="Avenir Next Regular", sz=10.5, bold=True, color=INK)
        copy_alignment(title_cell, horizontal="left", vertical="center")
        ws.row_dimensions[row].height = max(ws.row_dimensions[row].height or 0, 21)

    for row in block_rows:
        for col in range(min_col, max_col + 1):
            cell = ws.cell(row, col)
            if cell.value is None:
                continue
            if isinstance(cell.value, str) and cell.value.startswith("P"):
                copy_font(cell, name="Avenir Next Regular", sz=8.5, bold=True, color=INK)
                copy_alignment(cell, horizontal="center", vertical="center")

    for row in range(min_row, max_row + 1):
        if ws.row_dimensions[row].hidden:
            continue
        values = [ws.cell(row, col).value for col in range(min_col, max_col + 1)]
        if not any(value is not None for value in values):
            continue
        ws.row_dimensions[row].height = max(ws.row_dimensions[row].height or 0, 20)
        for col in range(min_col, max_col + 1):
            cell = ws.cell(row, col)
            if cell.value is None:
                continue
            if (cell.font.sz or 0) < 7:
                copy_font(cell, name="Avenir Next Regular", sz=7)
            copy_alignment(cell, vertical="center")

    # Small percentage cells in setter distribution overflow on exact 100%/-100%.
    # Give them a touch more room and allow Excel to shrink text during PDF export.
    narrow_percent_cols: set[str] = set()
    for row in ws.iter_rows(min_row=min_row, max_row=max_row, min_col=min_col, max_col=max_col):
        for cell in row:
            if cell.value is None or "%" not in cell.number_format:
                continue
            width = ws.column_dimensions[cell.column_letter].width or 0
            if width <= 5:
                narrow_percent_cols.add(cell.column_letter)
                copy_alignment(cell, horizontal="center", vertical="center", shrink_to_fit=True)
                if width <= 3.4:
                    copy_font(cell, name="Avenir Next Regular", sz=5.5)
                elif width <= 4.1:
                    copy_font(cell, name="Avenir Next Regular", sz=6)
                else:
                    copy_font(cell, name="Avenir Next Regular", sz=6.5)

    for col in narrow_percent_cols:
        dim = ws.column_dimensions[col]
        width = dim.width or 0
        if width <= 3.4:
            dim.width = 3.8
        elif width <= 4.1:
            dim.width = 4.6


def build_workbook(target: Path, *, hide_zero_rows: bool) -> None:
    source = resolve_source()
    wb = load_workbook(source, keep_links=True)
    wb_values = load_workbook(source, data_only=True, keep_links=True)

    if wb.calculation:
        wb.calculation.calcMode = "auto"
        wb.calculation.fullCalcOnLoad = True
        wb.calculation.forceFullCalc = True

    for name in STANDARD_SHEETS:
        tune_standard_sheet(wb[name], wb_values[name], hide_zero_rows=hide_zero_rows)

    tune_combinations(wb["combinations"], wb_values["combinations"], hide_zero_rows=hide_zero_rows)
    tune_so_bp(wb["so_bp"], wb_values["so_bp"])
    tune_distr(wb["distr"])

    wb.save(target)
    print(f"Saved tuned workbook to {target} (source: {source})")


def main() -> None:
    build_workbook(WORKING_TARGET, hide_zero_rows=False)
    build_workbook(PDF_TARGET, hide_zero_rows=True)
    build_workbook(LEGACY_TARGET, hide_zero_rows=False)


if __name__ == "__main__":
    main()
