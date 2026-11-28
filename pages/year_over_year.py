from datetime import date, datetime
from pathlib import Path

import openpyxl
import pandas as pd
import streamlit as st

st.set_page_config(
    page_title="5年分の比較一覧",
    page_icon="📊",
    layout="wide",
)

st.markdown(
    """
    <style>
        .stApp {
            background-color: #f5efe6;
        }
        [data-testid="stSidebar"] > div:first-child {
            background-color: #5f4936;
        }
        [data-testid="stSidebar"] * {
            color: #fff4e6 !important;
        }
        .st-key-year_over_year_title_row h1 {
            white-space: nowrap;
        }
    </style>
    """,
    unsafe_allow_html=True,
)

CALENDAR_PATH = Path(__file__).with_name("calendar.xlsx")
TREES_IMAGE_PATH = Path(__file__).resolve().parent.parent / "trees.jpg"
HEADERS = ("対象日", "対象（植物など）", "作業・予定", "メモ")
DISPLAY_COLUMNS = (
    "年",
    "対象日",
    "対象（植物など）",
    "作業・予定",
    "メモ",
)

with st.container(key="year_over_year_title_row"):
    title_column, _, image_column = st.columns(
        [3, 3.5, 1.5],
        gap="small",
        vertical_alignment="center",
    )
    with title_column:
        st.title("5年分の比較一覧")
    with image_column:
        st.image(TREES_IMAGE_PATH, width=170)

st.caption("選択した日付の月日について、選択した年までの過去5年間の記録を表示します。")
selected_date = st.date_input("比較する日付", value=date.today())
start_year = selected_date.year - 4
years = range(start_year, selected_date.year + 1)

records = []
invalid_date_count = 0

if CALENDAR_PATH.exists():
    try:
        workbook = openpyxl.load_workbook(CALENDAR_PATH, read_only=True, data_only=True)
        try:
            sheet = workbook.active
            existing_headers = tuple(
                sheet.cell(row=1, column=column).value
                for column in range(1, len(HEADERS) + 1)
            )
            if existing_headers != HEADERS:
                st.error("カレンダーの記録ファイルの項目が正しくありません。")
                st.stop()

            for row in sheet.iter_rows(min_row=2, values_only=True):
                if not row or row[0] is None:
                    continue

                record_date = row[0]
                if isinstance(record_date, datetime):
                    parsed_date = record_date.date()
                elif isinstance(record_date, date):
                    parsed_date = record_date
                else:
                    try:
                        parsed_date = datetime.fromisoformat(
                            str(record_date)
                        ).date()
                    except ValueError:
                        try:
                            parsed_date = date.fromisoformat(str(record_date))
                        except ValueError:
                            invalid_date_count += 1
                            continue

                records.append(
                    {
                        "日付": parsed_date,
                        "対象（植物など）": row[1] or "",
                        "作業・予定": row[2] or "",
                        "メモ": row[3] or "",
                    }
                )
        finally:
            workbook.close()
    except Exception as error:
        st.error(f"カレンダーの記録を読み込めませんでした: {error}")
        st.stop()

if invalid_date_count:
    st.warning(f"日付を読み取れないため、{invalid_date_count}件の記録を一覧から除外しました。")


def format_target_date(year: int, month: int, day: int) -> str:
    try:
        return date(year, month, day).isoformat()
    except ValueError:
        return f"{month}月{day}日（うるう年のみ）"


comparison_rows = []
for year in years:
    matches = [
        record
        for record in records
        if record["日付"].year == year
        and record["日付"].month == selected_date.month
        and record["日付"].day == selected_date.day
    ]

    if matches:
        for record in matches:
            comparison_rows.append(
                {
                    "年": year,
                    "対象日": record["日付"].isoformat(),
                    "対象（植物など）": record["対象（植物など）"],
                    "作業・予定": record["作業・予定"],
                    "メモ": record["メモ"],
                }
            )
    else:
        comparison_rows.append(
            {
                "年": year,
                "対象日": format_target_date(
                    year,
                    selected_date.month,
                    selected_date.day,
                ),
                "対象（植物など）": "該当データなし",
                "作業・予定": "",
                "メモ": "",
            }
        )

st.subheader(
    f"{selected_date.month}月{selected_date.day}日 "
    f"({start_year}〜{selected_date.year}年)"
)
display_df = pd.DataFrame(comparison_rows, columns=DISPLAY_COLUMNS)
st.dataframe(display_df, width="stretch", hide_index=True)
st.download_button(
    "比較結果をCSVでダウンロード",
    data=display_df.to_csv(index=False).encode("utf-8-sig"),
    file_name=(
        f"calendar_{selected_date.month:02d}{selected_date.day:02d}_"
        f"{selected_date.year}-5years.csv"
    ),
    mime="text/csv",
)
