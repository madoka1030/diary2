from pathlib import Path

import openpyxl
import pandas as pd
import streamlit as st

st.set_page_config(
    page_title="MyGarden",
    page_icon="🌱",
    layout="wide",
)

st.markdown(
    """
    <style>
        .stApp {
            background-color: #edf4e8;
            background-image:
                radial-gradient(ellipse at 18% 20%, rgba(255, 255, 255, 0.55), transparent 60%),
                radial-gradient(ellipse at 82% 78%, rgba(194, 215, 178, 0.2), transparent 55%),
                repeating-linear-gradient(
                    45deg,
                    rgba(89, 105, 66, 0.018) 0,
                    rgba(89, 105, 66, 0.018) 1px,
                    transparent 1px,
                    transparent 4px
                );
        }
        [data-testid="stSidebar"] > div:first-child {
            background-color: #5f4936;
        }
        [data-testid="stSidebar"] * {
            color: #fff4e6 !important;
        }
        .st-key-history_title_row h1 {
            white-space: nowrap;
        }
        .stApp h1 {
            color: #245c2a !important;
        }
    </style>
    """,
    unsafe_allow_html=True,
)

garden_image_path = Path(__file__).resolve().parent.parent / "Garden.jpg"
with st.container(key="history_title_row"):
    title_column, _, image_column = st.columns(
        [3, 3.5, 1.5],
        gap="small",
        vertical_alignment="center",
    )
    with title_column:
        st.title("MyGarden")
    with image_column:
        st.image(garden_image_path, width=170)

st.caption("登録されている植物データ")

excel_path = Path(__file__).with_name("data.xlsx")

if not excel_path.exists():
    st.error(f"Excelファイルが見つかりません: {excel_path}")
    st.stop()

try:
    workbook = openpyxl.load_workbook(excel_path)
    sheet = workbook.worksheets[0]
except Exception as error:
    st.error(f"Excelファイルを読み込めませんでした: {error}")
    st.stop()

header_values = [cell.value for cell in sheet[2]]
if not any(
    value is not None and str(value).strip()
    for value in header_values
):
    st.error("Excelの2行目に項目名がありません。")
    st.stop()

headers = [
    str(value).strip() if value is not None else f"項目{index}"
    for index, value in enumerate(header_values, start=1)
]

records = []
for excel_row in range(3, sheet.max_row + 1):
    values = [
        sheet.cell(row=excel_row, column=column).value
        for column in range(1, sheet.max_column + 1)
    ]
    if any(value is not None and str(value).strip() for value in values):
        record = {"Excel行": excel_row}
        record.update(dict(zip(headers, values)))
        records.append(record)

display_df = pd.DataFrame(records)
st.metric("登録件数", f"{len(records)} 件")

if not records:
    st.info("表示できるデータがありません。")
else:
    styled_df = (
        display_df.fillna("")
        .style
        .format(escape="html")
        .set_properties(
            **{
                "color": "#4a2c1a",
                "border-color": "#e8d7c2",
                "white-space": "normal",
                "overflow-wrap": "anywhere",
                "word-break": "break-word",
                "vertical-align": "top",
            }
        )
        .set_table_styles(
            [
                {
                    "selector": "table",
                    "props": [
                        ("width", "100%"),
                        ("table-layout", "fixed"),
                        ("border-collapse", "collapse"),
                    ],
                },
                {
                    "selector": "th",
                    "props": [
                        ("background-color", "#e8d7c2"),
                        ("color", "#4a2c1a"),
                        ("text-align", "left"),
                        ("white-space", "normal"),
                        ("overflow-wrap", "anywhere"),
                    ],
                },
                {
                    "selector": "th.col0, td.col0",
                    "props": [
                        ("width", "4rem"),
                    ],
                },
            ]
        )
    )
    st.markdown(styled_df.to_html(), unsafe_allow_html=True)

    row_options = {}
    for record in records:
        details = [
            str(record[header]).strip()
            for header in headers
            if record.get(header) is not None
            and str(record[header]).strip()
        ][:3]
        label = f"Excel行 {record['Excel行']}: {' / '.join(details)}"
        row_options[label] = record["Excel行"]

    with st.expander("行データを削除"):
        with st.form("delete_excel_rows_form"):
            selected_rows = st.multiselect(
                "削除する行を選択",
                options=list(row_options),
            )
            confirmed = st.checkbox("選択した行を削除することを確認しました")
            submitted = st.form_submit_button("選択した行を削除")

    if submitted:
        if not selected_rows:
            st.warning("削除する行を選択してください。")
        elif not confirmed:
            st.warning("削除を実行するには確認チェックを入れてください。")
        else:
            try:
                excel_rows = sorted(
                    (row_options[label] for label in selected_rows),
                    reverse=True,
                )
                for excel_row in excel_rows:
                    sheet.delete_rows(excel_row, 1)
                workbook.save(excel_path)
            except PermissionError:
                st.error(
                    "Excelファイルが開かれているため削除できません。"
                    "ファイルを閉じてから再実行してください。"
                )
            except Exception as error:
                st.error(f"行データを削除できませんでした: {error}")
            else:
                st.session_state["row_delete_message"] = (
                    f"{len(excel_rows)}件のデータを削除しました。"
                )
                st.rerun()

if "row_delete_message" in st.session_state:
    st.success(st.session_state.pop("row_delete_message"))

    
